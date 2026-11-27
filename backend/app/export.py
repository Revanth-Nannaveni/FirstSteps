"""Customer-ready cost sheet as an Excel workbook.

A neutral layout until First Steps shares its agreed customer formats (SOW use case 8);
those become per-customer templates here.
"""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import models

BOLD = Font(bold=True)
HEAD_FILL = PatternFill("solid", fgColor="E3F1F0")
INR = '#,##0.00'


def cost_sheet_xlsx(style: models.Style, costing: models.Costing, currency: str = "", inr_per_unit: float = 0) -> bytes:
    """One sheet: style header, inputs, then the cost sheet in INR, the customer's currency and,
    when given, a display currency at `inr_per_unit`."""
    result, inputs = costing.result, costing.inputs
    fc = style.customer.currency
    wb = Workbook()
    ws = wb.active
    ws.title = style.fsb_ref

    ws.append([f"Cost sheet {style.fsb_ref} – revision {costing.revision}"])
    ws["A1"].font = Font(bold=True, size=14)
    for label, value in [
        ("Customer", style.customer.name), ("Pack description", style.pack_description),
        ("Season / phase", f"{style.season} {style.phase}".strip()), ("Department", style.department),
        ("Customer reference", style.reference_no), ("Block", style.block.block_no if style.block else ""),
        ("Status", costing.status), ("Made by", costing.created_by.name if costing.created_by else ""),
        ("Checked by", costing.reviewed_by.name if costing.reviewed_by else ""),
        ("Date", costing.created_at.strftime("%d %b %Y") if costing.created_at else ""),
    ]:
        ws.append([label, value])
        ws.cell(ws.max_row, 1).font = BOLD

    def section(title: str, headers: list[str], rows: list[list] | None) -> None:
        """A titled table; `rows=None` writes the heading only, for rows the caller appends."""
        if rows == []:
            return
        ws.append([])
        ws.append([title])
        ws.cell(ws.max_row, 1).font = Font(bold=True, size=12)
        ws.append(headers)
        for cell in ws[ws.max_row]:
            cell.font, cell.fill = BOLD, HEAD_FILL
        for row in rows or []:
            ws.append(row)

    rates = result.get("fabric_rates") or []
    section("Fabric", ["Fabric", "Consumption (kg)", "Rate / kg (INR)", "Amount (INR)"], [
        [f["description"], f["consumption_kg"], r, f["consumption_kg"] * r]
        for f, r in zip(inputs["fabrics"], [x["rate_per_kg"] for x in rates] or [f["rate_per_kg"] for f in inputs["fabrics"]])
    ])
    for key, title in (("trims", "Sewing trims"), ("packing", "Packing")):
        section(title, ["Item", "Consumption", "Rate (INR)", "Wastage %", "Amount (INR)"], [
            [m["description"], m["consumption"], m["rate"], m["wastage_pct"],
             m["consumption"] / (1 - m["wastage_pct"] / 100) * m["rate"]] for m in inputs[key]
        ])
    if inputs.get("operations"):
        cpm = inputs.get("cpm") or 0
        section("Operations (CMT)", ["Operation", "Standard minutes", "Cost (INR)"], [
            [op["operation"], op["standard_minutes"], op["cost"] if op.get("cost") is not None else op["standard_minutes"] * cpm]
            for op in inputs["operations"]
        ])

    headers = ["Cost line", "%", "Amount (INR)", f"Amount ({fc})"]
    if currency and inr_per_unit:
        headers.append(f"Amount ({currency})")
    section("Cost sheet", headers, None)
    for line in result["lines"]:
        row = [line["label"], line["pct"], line["amount"], line["amount_fc"]]
        if currency and inr_per_unit:
            row.append(line["amount"] / inr_per_unit)
        ws.append(row)
        if line["is_total"]:
            for cell in ws[ws.max_row]:
                cell.font = BOLD

    for row in ws.iter_rows(min_row=2):
        for cell in row[1:]:
            if isinstance(cell.value, float):
                cell.number_format = INR
                cell.alignment = Alignment(horizontal="right")
    for i, width in enumerate([34, 16, 16, 16, 16], start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    out = BytesIO()
    wb.save(out)
    return out.getvalue()
