from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BRAND_BLUE = colors.HexColor("#1E40AF")
BRAND_BLUE_LIGHT = colors.HexColor("#EFF6FF")
BRAND_GREEN = colors.HexColor("#059669")
BRAND_GREEN_LIGHT = colors.HexColor("#ECFDF5")
SLATE_DARK = colors.HexColor("#0F172A")
SLATE_MUTED = colors.HexColor("#475569")
BORDER_COLOR = colors.HexColor("#CBD5E1")
ROW_ALT = colors.HexColor("#F8FAFC")


def _fmt_rs(value: float | int | None) -> str:
    if value is None:
        return "Rs. 0"
    n = int(round(float(value)))
    s = str(abs(n))
    if len(s) > 3:
        last3 = s[-3:]
        rest = s[:-3]
        parts = []
        while len(rest) > 2:
            parts.append(rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.append(rest)
        formatted = ",".join(reversed(parts)) + "," + last3
    else:
        formatted = s
    return f"-Rs. {formatted}" if n < 0 else f"Rs. {formatted}"


def _build_regime_chart(old_tax: float, new_tax: float, old_ti: float, new_ti: float) -> Drawing:
    drawing = Drawing(480, 175)
    drawing.add(
        String(10, 158, "Old vs New Regime Comparison (in Rs.)", fontName="Helvetica-Bold", fontSize=10, fillColor=SLATE_DARK)
    )
    chart = VerticalBarChart()
    chart.x = 65
    chart.y = 28
    chart.height = 115
    chart.width = 380
    chart.data = [
        [old_ti, old_tax],
        [new_ti, new_tax],
    ]
    chart.categoryAxis.categoryNames = ["Taxable Income", "Total Tax Payable"]
    chart.categoryAxis.labels.fontSize = 8.5
    chart.categoryAxis.labels.fillColor = SLATE_MUTED
    chart.valueAxis.valueMin = 0
    chart.valueAxis.labels.fontSize = 7.5
    chart.valueAxis.labels.fillColor = SLATE_MUTED
    chart.bars[0].fillColor = BRAND_BLUE
    chart.bars[1].fillColor = BRAND_GREEN
    chart.barSpacing = 6
    chart.groupSpacing = 28
    chart.barLabelFormat = lambda v: _fmt_rs(v)
    chart.barLabels.nudge = 6
    chart.barLabels.fontSize = 7
    chart.barLabels.fillColor = SLATE_DARK
    drawing.add(chart)

    # Legend
    drawing.add(String(320, 158, "■ Old Regime", fontName="Helvetica-Bold", fontSize=8, fillColor=BRAND_BLUE))
    drawing.add(String(395, 158, "■ New Regime", fontName="Helvetica-Bold", fontSize=8, fillColor=BRAND_GREEN))
    return drawing


def generate_tax_pdf(
    *,
    output_path: Path,
    title: str,
    user_name: str,
    user_email: str,
    profile: dict[str, Any],
    result: dict[str, Any],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=title,
        author="AI Smart Tax Planner & Optimizer",
    )

    styles = getSampleStyleSheet()
    s_title = ParagraphStyle("TitleCustom", parent=styles["Heading1"], fontSize=18, textColor=colors.white, spaceAfter=2)
    s_sub = ParagraphStyle("SubCustom", parent=styles["Normal"], fontSize=9.5, textColor=colors.HexColor("#DBEAFE"), spaceAfter=0)
    s_h2 = ParagraphStyle("H2Custom", parent=styles["Heading2"], fontSize=12, textColor=BRAND_BLUE, spaceBefore=12, spaceAfter=5)
    s_body = ParagraphStyle("BodyCustom", parent=styles["Normal"], fontSize=8.8, textColor=SLATE_DARK, leading=12.5)
    s_small = ParagraphStyle("SmallMuted", parent=styles["Normal"], fontSize=7.5, textColor=SLATE_MUTED, leading=10.5)

    old_r = result["old_regime"]
    new_r = result["new_regime"]
    rec = result["recommended_regime"].upper()
    savings = result["estimated_savings"]

    story: list[Any] = []

    # Header banner
    banner_data = [
        [
            Paragraph("AI Smart Tax Planner &amp; Optimizer", s_title),
            Paragraph(f"<b>{result['fy_label']}</b><br/>Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", s_sub),
        ],
        [
            Paragraph(f"{title} — Prepared for {user_name}", s_sub),
            Paragraph(f"Act: {result['governing_act'][:48]}", s_sub),
        ],
    ]
    banner = Table(banner_data, colWidths=[118 * mm, 60 * mm])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BRAND_BLUE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 12),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 10))

    # Taxpayer Profile strip
    meta_table = Table(
        [
            ["Taxpayer", "Email", "City / Age", "Employment", "PAN (Masked)"],
            [
                user_name,
                user_email,
                f"{profile.get('city', '-')} / {profile.get('age', 30)} yrs",
                profile.get("employment_type", "-").replace("_", " ").title(),
                profile.get("pan_masked") or "Not provided",
            ],
        ],
        colWidths=[34 * mm, 48 * mm, 32 * mm, 36 * mm, 28 * mm],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE_LIGHT),
                ("TEXTCOLOR", (0, 0), (-1, 0), BRAND_BLUE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER_COLOR),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 10))

    # Recommendation Highlight Card
    rec_box = Table(
        [
            [
                Paragraph(
                    f"<b>Recommended Regime: {rec} TAX REGIME</b><br/>{result['explanation']}",
                    s_body,
                ),
                Paragraph(
                    f"<font color='#059669' size='8'><b>EST. SAVINGS</b></font><br/>"
                    f"<font color='#059669' size='14'><b>{_fmt_rs(savings)}</b></font><br/>"
                    f"<font color='#475569' size='7'>per financial year</font>",
                    ParagraphStyle("SaveBox", parent=s_body, alignment=2),
                ),
            ]
        ],
        colWidths=[132 * mm, 46 * mm],
    )
    rec_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BRAND_GREEN_LIGHT),
                ("BOX", (0, 0), (-1, -1), 1, BRAND_GREEN),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )
    story.append(rec_box)
    story.append(Spacer(1, 10))

    # Visual Bar Chart
    story.append(_build_regime_chart(old_r["total_tax"], new_r["total_tax"], old_r["taxable_income"], new_r["taxable_income"]))
    story.append(Spacer(1, 6))

    # Side-by-Side Tax Summary Table
    story.append(Paragraph("1. Side-by-Side Tax Computation Summary", s_h2))
    comp_rows = [
        ["Component", "Old Tax Regime", "New Tax Regime"],
        ["Gross Income (Unadjusted)", _fmt_rs(old_r["gross_total_unadjusted"]), _fmt_rs(new_r["gross_total_unadjusted"])],
        ["Standard Deduction", _fmt_rs(old_r["standard_deduction"]), _fmt_rs(new_r["standard_deduction"])],
        ["HRA Exemption u/s 10(13A)", _fmt_rs(old_r["hra_exemption"]), _fmt_rs(0)],
        ["Professional Tax Deduction", _fmt_rs(old_r["professional_tax"]), _fmt_rs(0)],
        ["House Property Net Income / Loss", _fmt_rs(old_r["house_property_income"]), _fmt_rs(new_r["house_property_income"])],
        ["Chapter VI-A Deductions", _fmt_rs(old_r["chapter_via_deductions"]), _fmt_rs(new_r["chapter_via_deductions"])],
        ["Net Taxable Income (rounded u/s 288A)", _fmt_rs(old_r["taxable_income"]), _fmt_rs(new_r["taxable_income"])],
        ["Income Tax on Slabs", _fmt_rs(old_r["slab_tax"]), _fmt_rs(new_r["slab_tax"])],
        ["Less: Rebate u/s 87A", f"-{_fmt_rs(old_r['rebate_87a'])}", f"-{_fmt_rs(new_r['rebate_87a'])}"],
        ["Less: Marginal Relief", f"-{_fmt_rs(old_r['rebate_marginal_relief'] + old_r['surcharge_marginal_relief'])}", f"-{_fmt_rs(new_r['rebate_marginal_relief'] + new_r['surcharge_marginal_relief'])}"],
        ["Surcharge", _fmt_rs(old_r["surcharge"]), _fmt_rs(new_r["surcharge"])],
        ["Health & Education Cess (4%)", _fmt_rs(old_r["cess"]), _fmt_rs(new_r["cess"])],
        ["TOTAL ESTIMATED TAX LIABILITY", _fmt_rs(old_r["total_tax"]), _fmt_rs(new_r["total_tax"])],
        ["Monthly TDS Estimate", _fmt_rs(old_r["monthly_tax"]), _fmt_rs(new_r["monthly_tax"])],
        ["Effective Tax Rate", f"{old_r['effective_tax_rate']}%", f"{new_r['effective_tax_rate']}%"],
    ]
    comp_table = Table(comp_rows, colWidths=[88 * mm, 45 * mm, 45 * mm])
    comp_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
                ("ROWBACKGROUNDS", (0, 1), (-1, -4), [colors.white, ROW_ALT]),
                ("BACKGROUND", (0, 13), (-1, 13), BRAND_GREEN_LIGHT),
                ("FONTNAME", (0, 13), (-1, 13), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, 13), (-1, 13), SLATE_DARK),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(comp_table)
    story.append(Spacer(1, 10))

    # Deductions Breakdown Table
    story.append(Paragraph("2. Deductions Eligibility & Utilization (Old vs New Regime)", s_h2))
    new_ded_map = {d["section"]: d["allowed"] for d in new_r["deduction_items"]}
    ded_rows = [["Section", "Particulars", "Claimed", "Allowed (Old)", "Allowed (New)"]]
    for item in old_r["deduction_items"]:
        new_allowed = new_ded_map.get(item["section"], 0.0)
        ded_rows.append(
            [
                item["section"],
                item["name"][:44],
                _fmt_rs(item["claimed"]),
                _fmt_rs(item["allowed"]),
                _fmt_rs(new_allowed),
            ]
        )
    ded_table = Table(ded_rows, colWidths=[26 * mm, 68 * mm, 28 * mm, 28 * mm, 28 * mm])
    ded_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE_DARK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(ded_table)
    story.append(Spacer(1, 10))

    # Slab Breakdown (Recommended Regime)
    chosen = new_r if result["recommended_regime"] == "new" else old_r
    story.append(Paragraph(f"3. Slab-wise Tax Breakdown ({chosen['name']})", s_h2))
    slab_rows = [["Income Slab", "Tax Rate", "Income in Slab", "Slab Tax"]]
    for s in chosen["slab_breakdown"]:
        slab_rows.append(
            [
                s["label"].replace("₹", "Rs. "),
                f"{s['rate_pct']:g}%",
                _fmt_rs(s["taxable_in_slab"]),
                _fmt_rs(s["tax"]),
            ]
        )
    slab_table = Table(slab_rows, colWidths=[68 * mm, 26 * mm, 42 * mm, 42 * mm])
    slab_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BRAND_BLUE_LIGHT),
                ("TEXTCOLOR", (0, 0), (-1, 0), BRAND_BLUE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(slab_table)
    story.append(Spacer(1, 10))

    # Recommendations
    story.append(Paragraph("4. Personalized Tax-Saving Recommendations", s_h2))
    recs = result.get("recommendations", [])[:6]
    if recs:
        rec_rows = [["Section", "Regime", "Recommended Action", "Est. Saving"]]
        for r in recs:
            reg_lbl = "Both Regimes" if r["regime_applicability"] == "both" else "Old Only"
            rec_rows.append(
                [
                    r["section"],
                    reg_lbl,
                    Paragraph(r["action"].replace("₹", "Rs. "), s_small),
                    _fmt_rs(r["estimated_tax_saving"]),
                ]
            )
        rec_table = Table(rec_rows, colWidths=[30 * mm, 26 * mm, 94 * mm, 28 * mm])
        rec_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BRAND_GREEN),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                    ("ALIGN", (3, 0), (3, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("GRID", (0, 0), (-1, -1), 0.35, BORDER_COLOR),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        story.append(rec_table)
    else:
        story.append(Paragraph("Your current tax configuration appears well optimized.", s_body))

    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BORDER_COLOR))
    story.append(Spacer(1, 6))
    story.append(Paragraph(result["disclaimer"], s_small))

    doc.build(story)
