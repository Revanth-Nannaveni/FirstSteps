"""Seed master data taken from the five AW-26 legacy sample costings.

Run once: python -m app.seed   (no-op if customers already exist)

Process names marked (?) are inferred from template short codes and need the
client's confirmation. Process rates vary per fabric in the samples; the seeded
value is a typical one and costings can override it per fabric.
"""
from datetime import date

from sqlalchemy import select

from . import models
from .auth import give_sample_users_a_login
from .db import Base, SessionLocal, engine

SEEDED = date(2026, 1, 1)

CUSTOMERS = [
    # code, name, basis, overhead, profit, freight, trade disc, retro disc, admin, source costing
    ("HM", "H&M", "markup", 3.95, 26.97, 0.66, 0, 0, 0, "CID/26/623"),
    ("NXT", "Next", "markup", 4.34, 38.0, 0.5, 0, 0, 1.0, "CID/26/896"),
    ("GEO", "George", "markup", 3.65, 16.18, 0.61, 1.0, 0, 0, "CID/26/996"),
    ("PMK", "Primark", "margin", 3.0, 13.06, 0.5, 0, 0, 0, "CID/26/682"),
    ("TGT", "Target", "margin", 3.0, 22.0, 0.5, 0, 3.5, 0, "CID/26/1435"),
]

PROCESSES = [
    # legacy id, short code, name, typical rate/kg, range seen in samples
    ("PPC-12-4", "KT", "Knitting", 28, "11-30"),
    ("PPC-12-11", "HS", "Heat setting", 16, "16"),
    ("PPC-12-6", "DY", "Dyeing", 90, "75-250"),
    ("PPC-12-7", "PC", "Pre-compacting (?)", 8, "8"),
    ("PPC-12-8", "RP", "Rotary print (AOP)", 80, "80-215"),
    ("PPC-12-9", "WS", "Washing", 35, "35"),
    ("PPC-12-10", "PS", "Compacting / final finish (?)", 8, "8-10"),
    ("PPC-14-1", "PAD", "Padding", 16, "16"),
    ("PPC-15-5", "BW", "Bio wash", 14, "14"),
    ("PPC-17-2", "GUC", "Gum cut", 6, "6"),
    ("PPC-18-5", "SIF", "Silicon finish", 23, "23"),
    ("PPC-24-1", "SFW", "Soft finish wash", 8, "8"),
    ("PPC-26-1", "DBG", "Double brushing", 13, "13"),
]

KT, HS, DY, PC, RP, WS, PS, PAD, BW, GUC, SIF, SFW, DBG = (p[0] for p in PROCESSES)
TEMPLATES = [
    # name, colour type, base type, [(process, loss %, charged on)]
    ("SOLID_MEDIUM", "Solid", "Medium", [(KT, 0.7, "input"), (DY, 8, "input"), (PS, 0.5, "output")]),
    ("SOLID MEDIUM-HEAT SET", "Solid", "Medium", [(KT, 0.7, "input"), (HS, 3, "input"), (DY, 8, "input"), (PS, 0.5, "input")]),
    ("SOLID LIGHT - SS-18", "Solid", "Light", [(KT, 0.7, "input"), (DY, 8, "input"), (PS, 0.5, "input")]),
    ("SOLID-DARK", "Solid", "Dark", [(KT, 0.7, "input"), (DY, 8, "input"), (PS, 0.5, "input")]),
    ("SOLID-DARK-HEATSET", "Solid", "Dark", [(KT, 0.7, "input"), (HS, 4, "input"), (DY, 8, "input"), (PS, 0.9, "input")]),
    ("SOLID-EDARK-2-SOFT FINISH", "Solid", "EDARK-2", [(KT, 0.7, "input"), (DY, 8, "input"), (SFW, 0, "input"), (PS, 0.5, "input")]),
    ("SOLID-LIGHT-BIOWASH", "Solid", "Light", [(KT, 0.7, "input"), (BW, 4, "input"), (DY, 9, "input"), (PS, 0.5, "input")]),
    ("SOLID-LIGHT-SOFT FINISH", "Solid", "Light", [(KT, 0.7, "input"), (DY, 9, "input"), (SFW, 0, "input"), (PS, 0.5, "input")]),
    ("SOLID-LIGHT-HEATSET-SILICON FINISH", "Solid", "Light",
     [(KT, 0.7, "input"), (HS, 4, "input"), (DY, 8, "input"), (SIF, 1, "input"), (PS, 0.5, "input")]),
    ("SOLID-LIGHT-DOUBLE-BRUSH-SILICONFINISH", "Solid", "Light",
     [(KT, 0.7, "input"), (DY, 9, "input"), (DBG, 5, "input"), (PAD, 2, "input"), (SIF, 2, "input"), (PS, 0.5, "input")]),
    ("YARN DYED", "Stripe", "White", [(KT, 7.5, "input"), (WS, 5, "input"), (PS, 0.5, "input")]),
    ("YARN DYED-HEAT", "Stripe", "White", [(KT, 7.5, "input"), (HS, 4.5, "input"), (WS, 5, "input"), (PS, 0.5, "output")]),
    ("AOP-LIGHT-BIOWASH", "AOP", "Light",
     [(KT, 0.7, "input"), (BW, 4, "input"), (DY, 9, "input"), (PC, 0.5, "input"), (RP, 4, "input"), (PS, 0.5, "input")]),
    ("AOP-LIGHT-DYE-HEATSET", "AOP", "Light",
     [(KT, 0.7, "input"), (HS, 3, "input"), (DY, 8, "input"), (PC, 0.5, "input"), (RP, 5, "input"), (PS, 0.5, "input")]),
    ("AOP-MEDIUM-HEATSET", "AOP", "Medium",
     [(KT, 0.7, "input"), (HS, 3, "input"), (DY, 8, "input"), (PC, 0.5, "input"), (RP, 7, "input"), (PS, 0.5, "input")]),
    ("AOP-LIGHT-DOUBLE-BRUSH-GUMCUT-SILICONFINISH", "AOP", "Light",
     [(KT, 0.7, "input"), (DY, 8, "input"), (DBG, 5, "input"), (PAD, 2, "input"), (GUC, 2, "input"),
      (PC, 0.5, "input"), (RP, 4, "input"), (SIF, 2, "input"), (PS, 0.5, "input")]),
]

USERS = [
    # username, name, role, customer codes (admins see every customer)
    ("admin", "Admin", "admin", []),
    ("maker1", "Maker 1", "maker", ["HM", "NXT", "GEO"]),
    ("checker1", "Checker 1", "checker", ["HM", "NXT", "GEO"]),
    ("maker2", "Maker 2", "maker", ["PMK", "TGT"]),
    ("checker2", "Checker 2", "checker", ["PMK", "TGT"]),
]

PENDING = "Placeholder until First Steps sends its rate table"
SHADES = [
    # code, treatment, shade, rate per kg (INR), note
    ("WHITE", "bleaching", "white", 45, "Bleaching about 45/kg per the proposal; to confirm"),
    ("LIGHT", "dyeing", "light", 90, "Light shade about 90/kg per the proposal; to confirm"),
    ("MEDIUM", "dyeing", "medium", 120, PENDING),
    ("DARK", "dyeing", "dark", 160, PENDING),
    ("EXTRA_DARK", "dyeing", "extra dark", 220, PENDING),
]

CURRENCIES = [
    # code, season, INR per unit, note
    ("USD", "AW-26", 88, "As used in the AW-26 legacy costings"),
    ("EUR", "AW-26", 95, "Placeholder until First Steps sets the season rate"),
    ("GBP", "AW-26", 110, "Placeholder until First Steps sets the season rate"),
]

SAMPLE = "Sample block for development; replaced by the ERP extract"
BLOCKS = [
    # block no, description, category, collar, sleeve, placket, construction, embellishment,
    # [(component, fabric, grams)], [(operation, minutes)]
    ("SMP-SS-001", "Sleepsuit, front snap placket, long sleeve, footed", "SLEEPSUIT", "envelope", "long", "front snap",
     "footed all-in-one", "print",
     [("Body", "Interlock 100% cotton 180 gsm", 96), ("Sleeve", "Interlock 100% cotton 180 gsm", 28),
      ("Neck wrap", "1x1 rib 95/5 210 gsm", 4), ("Placket", "Interlock 100% cotton 180 gsm", 7), ("Snap", "Snap tape", 3)],
     [("Cut panels", 1.2), ("Join shoulders", 0.6), ("Attach neck wrap", 0.9), ("Attach sleeves", 1.1), ("Side seams", 1.3),
      ("Attach placket", 1.4), ("Attach feet", 1.6), ("Hem cuffs", 0.8), ("Attach snaps", 1.5), ("Label", 0.4),
      ("Trim and check", 0.9), ("Fold and pack", 0.7)]),
    ("SMP-BS-002", "Bodysuit, envelope neck, short sleeve", "BODYSUIT", "envelope", "short", "none",
     "bodysuit with crotch snaps", "none",
     [("Body", "Interlock 100% cotton 160 gsm", 48), ("Sleeve", "Interlock 100% cotton 160 gsm", 9),
      ("Neck wrap", "1x1 rib 95/5 210 gsm", 3), ("Snap", "Snap tape", 2)],
     [("Cut panels", 0.8), ("Join shoulders overlap", 0.7), ("Attach neck wrap", 0.8), ("Attach sleeves", 0.9),
      ("Side seams", 1.0), ("Bind leg openings", 1.1), ("Attach crotch snaps", 0.9), ("Label", 0.3),
      ("Trim and check", 0.6), ("Fold and pack", 0.5)]),
    ("SMP-PJ-003", "Pyjama set, crew neck top and trouser", "PJ SET", "crew", "long", "none",
     "two-piece top and trouser", "embroidery",
     [("Body", "Single jersey 100% cotton 150 gsm", 70), ("Sleeve", "Single jersey 100% cotton 150 gsm", 24),
      ("Neck wrap", "1x1 rib 95/5 210 gsm", 4), ("Patch", "Single jersey 100% cotton 150 gsm", 2),
      ("Other", "Trouser: single jersey 100% cotton 150 gsm", 62)],
     [("Cut panels", 1.6), ("Top: shoulders", 0.6), ("Top: neck rib", 0.9), ("Top: sleeves", 1.1), ("Top: side seams", 1.2),
      ("Top: hems", 0.9), ("Attach patch", 0.8), ("Trouser: inside leg", 1.0), ("Trouser: crotch", 0.9),
      ("Trouser: waistband elastic", 1.4), ("Trouser: hems", 0.8), ("Label", 0.4), ("Trim and check", 1.0),
      ("Fold and pack", 0.8)]),
]

CPM = [
    # product category, CPM (INR/min) implied by CMT / total SAM in the sample costing
    ("GIFT SET", 4.20, "CID/26/623"),
    ("SLEEPSUIT", 4.47, "CID/26/896"),
    ("SLEEPSUIT + HAT", 5.19, "CID/26/996"),
    ("BODYSUIT", 3.35, "CID/26/682"),
    ("PJ SET", 4.16, "CID/26/1435"),
]


def seed_users(db) -> None:
    """Sample users for development, until First Steps supplies the real list."""
    if db.scalar(select(models.User).limit(1)):
        return
    by_code = {c.code: c for c in db.scalars(select(models.Customer))}
    for username, name, role, codes in USERS:
        db.add(models.User(username=username, name=name, role=role, customers=[by_code[c] for c in codes]))
    db.commit()
    give_sample_users_a_login(db)
    print("seeded users")


def seed_sow_masters(db) -> None:
    """Shade rates, currency rates and sample blocks (signed SOW, Nov 2026), if not loaded yet."""
    if not db.scalar(select(models.ShadeRate).limit(1)):
        for code, treatment, shade, rate, note in SHADES:
            db.add(models.ShadeRate(code=code, treatment=treatment, shade=shade, rate_per_kg=rate,
                                    effective_from=SEEDED, note=note))
    if not db.scalar(select(models.CurrencyRate).limit(1)):
        for code, season, inr, note in CURRENCIES:
            db.add(models.CurrencyRate(code=code, season=season, inr_per_unit=inr, effective_from=SEEDED, note=note))
    if not db.scalar(select(models.Block).limit(1)):
        for no, desc, cat, collar, sleeve, placket, construction, emb, comps, ops in BLOCKS:
            db.add(models.Block(
                block_no=no, description=desc, product_category=cat, collar=collar, sleeve=sleeve, placket=placket,
                construction=construction, embellishment=emb, note=SAMPLE,
                components=[models.BlockComponent(sequence=i, component=c, fabric=f, consumption_g=g)
                            for i, (c, f, g) in enumerate(comps, start=1)],
                operations=[models.BlockOperation(sequence=i, operation=o, standard_minutes=m)
                            for i, (o, m) in enumerate(ops, start=1)]))
    db.commit()


def seed() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(models.Customer).limit(1)):
            seed_users(db)
            seed_sow_masters(db)
            print("master data already seeded")
            return
        for code, name, basis, oh, profit, freight, trade, retro, admin, source in CUSTOMERS:
            customer = models.Customer(code=code, name=name)
            db.add(customer)
            db.flush()
            db.add(models.CommercialTerms(
                customer_id=customer.id, basis=basis, fx_rate=88, overhead_pct=oh, profit_pct=profit,
                freight_pct=freight, trade_discount_pct=trade, retro_discount_pct=retro, admin_pct=admin,
                effective_from=SEEDED, note=f"From legacy costing {source}"))
        for legacy_id, short, name, rate, seen in PROCESSES:
            db.add(models.FabricProcess(code=legacy_id, short_code=short, name=name, rate_per_kg=rate,
                                        effective_from=SEEDED, note=f"Rates seen in samples: {seen}/kg"))
        for name, colour, base, steps in TEMPLATES:
            db.add(models.ProcessTemplate(name=name, color_type=colour, base_type=base, steps=[
                models.ProcessTemplateStep(sequence=i, process_code=p, loss_pct=loss, charged_on=on)
                for i, (p, loss, on) in enumerate(steps, start=1)]))
        for category, cpm, source in CPM:
            db.add(models.CpmRate(product_category=category, efficiency_pct=0, cpm=cpm, effective_from=SEEDED,
                                  note=f"Implied by CMT / SAM in {source}; efficiency to be confirmed"))
        db.commit()
        print("seeded master data")
        seed_users(db)
        seed_sow_masters(db)


if __name__ == "__main__":
    seed()
