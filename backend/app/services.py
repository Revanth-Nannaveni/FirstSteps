"""Glue between stored master data and the pure costing engine."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models, schemas
from .engine import costing as engine


class CostingError(ValueError):
    pass


def latest(db: Session, model, **key):
    return db.scalar(select(model).filter_by(**key).order_by(model.version.desc()).limit(1))


def next_fsb_ref(db: Session, season: str) -> str:
    tag = season.replace("-", "").upper()
    count = db.scalar(select(func.count()).select_from(models.Style).where(models.Style.season == season))
    return f"FSB-{tag}-{count + 1:04d}"


def fabric_rate(db: Session, req: schemas.FabricRateRequest) -> schemas.FabricRateOut:
    template = db.get(models.ProcessTemplate, req.template_id)
    if template is None:
        raise CostingError(f"process template {req.template_id} not found")
    names, steps = {}, []
    for s in template.steps:
        process = latest(db, models.FabricProcess, code=s.process_code)
        if process is None and s.process_code not in req.rate_overrides:
            raise CostingError(f"no rate for process {s.process_code}")
        names[s.process_code] = process.name if process else s.process_code
        rate = req.rate_overrides.get(s.process_code, process.rate_per_kg if process else 0)
        steps.append(engine.ProcessStep(s.process_code, rate, s.loss_pct, s.charged_on))
    result = engine.fabric_rate(req.yarn_price, steps)
    return schemas.FabricRateOut(
        yarn_qty=result.yarn_qty,
        yarn_amount=result.yarn_amount,
        process_amount=result.process_amount,
        rate=result.rate,
        steps=[
            schemas.FabricRateStep(process_code=st.code, name=names[st.code], loss_pct=st.loss_pct,
                                   rate=st.rate, input_qty=pc.input_qty, amount=pc.amount)
            for st, pc in zip(steps, result.processes)
        ],
    )


def currency_rate(db: Session, code: str, season: str):
    """The latest rate for the style's season, else the latest rate for any season."""
    row = latest(db, models.CurrencyRate, code=code, season=season)
    if row is None:
        row = db.scalar(select(models.CurrencyRate).filter_by(code=code)
                        .order_by(models.CurrencyRate.created_at.desc(), models.CurrencyRate.id.desc()).limit(1))
    return row


def similar_products(db: Session, style: models.Style, user: models.User, limit: int = 3) -> list[schemas.SimilarProduct]:
    """Existing costed products closest to this style's product data, with their latest cost."""
    from .product_data import ProductData, similarity
    mine = ProductData.model_validate(style.product_data or {})
    query = select(models.Style).where(models.Style.id != style.id, models.Style.product_data.is_not(None))
    if user.role != "admin":
        query = query.where(models.Style.customer_id.in_(user.customer_ids))
    found = []
    for other in db.scalars(query):
        latest_costing = db.scalar(select(models.Costing).filter_by(style_id=other.id)
                                   .order_by(models.Costing.revision.desc()).limit(1))
        if latest_costing is None:
            continue
        score, differences = similarity(mine, ProductData.model_validate(other.product_data))
        production = next((line["amount"] for line in latest_costing.result["lines"] if line["key"] == "production_cost"), None)
        found.append(schemas.SimilarProduct(
            style=schemas.StyleOut.model_validate(other), score=score, differences=differences,
            revision=latest_costing.revision, landed_fc=latest_costing.landed_fc, production_cost=production))
    found.sort(key=lambda f: -f.score)
    return found[:limit]


def reprice(db: Session, style: models.Style, inp: schemas.CostingInput) -> schemas.RepriceOut:
    """Bring a costing taken from an older product up to today's master prices.

    Trims and packing linked to the trims master take its latest version, CPM its category's latest rate,
    and commercial terms the customer's latest version. Shade rates are always read live."""
    data = inp.model_copy(deep=True)
    changes = []
    for section, title in (("trims", "Trim"), ("packing", "Packing")):
        for line in getattr(data, section):
            if not line.trim_id:
                continue
            old = db.get(models.Trim, line.trim_id)
            new = old and latest(db, models.Trim, code=old.code)
            if new and (new.id != line.trim_id or new.rate != line.rate):
                changes.append(f"{title} {new.code}: {line.rate} → {new.rate}")
                line.rate, line.wastage_pct, line.trim_id = new.rate, new.wastage_pct, new.id
    if data.cpm_rate_id:
        old = db.get(models.CpmRate, data.cpm_rate_id)
        new = old and latest(db, models.CpmRate, product_category=old.product_category)
        if new and (new.id != data.cpm_rate_id or new.cpm != data.cpm):
            changes.append(f"CPM {new.product_category}: {data.cpm} → {new.cpm}")
            data.cpm, data.cpm_rate_id = new.cpm, new.id
    current_terms = latest(db, models.CommercialTerms, customer_id=style.customer_id)
    if data.terms is None and current_terms and data.terms_id != current_terms.id:
        changes.append(f"Commercial terms: {style.customer.code} v{current_terms.version}")
        data.terms_id = current_terms.id
    if any(f.shade_code for f in data.fabrics):
        changes.append("Shade rates: always the current master rates")
    if any(not f.shade_code for f in data.fabrics):
        changes.append("Fabric rates without a shade are kept as entered; use Calculate to reprice them")
    return schemas.RepriceOut(inputs=data, changes=changes)


def suggest_blocks(db: Session, req: schemas.BlockSuggestRequest, limit: int = 5) -> list[schemas.BlockMatch]:
    """Rank blocks by how many of the given garment attributes they share.

    Confidence = matching attributes / attributes given, compared case-insensitively.
    The AI step (reading attributes from a design) feeds this; until then they are entered by hand."""
    given = {k: v.strip().lower() for k, v in req.model_dump().items() if v.strip()}
    if not given:
        return []
    matches = []
    for block in db.scalars(select(models.Block).order_by(models.Block.block_no)):
        matched = [k for k, v in given.items() if getattr(block, k).strip().lower() == v]
        if matched:
            matches.append(schemas.BlockMatch(
                block=schemas.BlockOut.model_validate(block), confidence=round(len(matched) / len(given), 4),
                matched=matched, mismatched=[k for k in given if k not in matched]))
    matches.sort(key=lambda m: -m.confidence)
    return matches[:limit]


def _resolve_terms(db: Session, style: models.Style, inp: schemas.CostingInput):
    if inp.terms is not None:
        return inp.terms, None
    row = (db.get(models.CommercialTerms, inp.terms_id) if inp.terms_id
           else latest(db, models.CommercialTerms, customer_id=style.customer_id))
    if row is None:
        raise CostingError(f"no commercial terms set up for customer {style.customer.code}")
    return schemas.TermsIn.model_validate(row, from_attributes=True), row.id


def run_costing(db: Session, style: models.Style, inp: schemas.CostingInput) -> schemas.CostingResult:
    terms, terms_id = _resolve_terms(db, style, inp)

    cpm = inp.cpm
    if not cpm and inp.cpm_rate_id:
        cpm_row = db.get(models.CpmRate, inp.cpm_rate_id)
        if cpm_row is None:
            raise CostingError(f"CPM rate {inp.cpm_rate_id} not found")
        cpm = cpm_row.cpm
    if inp.operations:
        total_sam = sum(op.standard_minutes for op in inp.operations)
        cmt = sum(op.cost if op.cost is not None else engine.cmt_amount(op.standard_minutes, cpm)
                  for op in inp.operations)
    else:
        total_sam = sum(s.sam for s in inp.sam)
        cmt = engine.cmt_amount(total_sam, cpm)

    fabric_rates = []
    for f in inp.fabrics:
        shade_rate = 0.0
        rate = f.rate_per_kg
        if f.shade_code:
            shade = latest(db, models.ShadeRate, code=f.shade_code)
            if shade is None:
                raise CostingError(f"no shade rate {f.shade_code}")
            shade_rate = shade.rate_per_kg
            rate = (f.base_rate_per_kg if f.base_rate_per_kg is not None else f.rate_per_kg) + shade_rate
        fabric_rates.append(schemas.FabricRateUsed(description=f.description, rate_per_kg=rate, shade_rate=shade_rate))

    components = engine.CostComponents(
        fabric=sum(f.consumption_kg * r.rate_per_kg for f, r in zip(inp.fabrics, fabric_rates)),
        fabric_wastage_pct=inp.fabric_wastage_pct,
        trims=sum(engine.material_amount(t.consumption, t.rate, t.wastage_pct) for t in inp.trims),
        packing=sum(engine.material_amount(p.consumption, p.rate, p.wastage_pct) for p in inp.packing),
        cmt=cmt,
        applique_emb=inp.applique_emb,
        print=inp.print,
        testing=inp.testing,
        cmt_special=inp.cmt_special,
        misc=inp.misc,
    )
    pct_fields = {k: v for k, v in terms.model_dump().items() if k.endswith("_pct")}
    sheet = engine.build_cost_sheet(
        components,
        engine.CommercialTerms(basis=engine.PriceBasis(terms.basis), **pct_fields),
        fx_rate=terms.fx_rate,
        quoted_price_fc=inp.quoted_price_fc,
    )
    fob, landed = sheet["fob"], sheet["landed"]
    return schemas.CostingResult(
        lines=[schemas.CostLineOut(**vars(line)) for line in sheet.lines],
        fabric_rates=fabric_rates,
        fx_rate=terms.fx_rate,
        terms_id=terms_id,
        basis=terms.basis,
        total_sam=total_sam,
        fob=fob.amount,
        fob_fc=fob.amount_fc,
        landed=landed.amount,
        landed_fc=landed.amount_fc,
    )
