from __future__ import annotations

from typing import Any

import httpx

from app.config import get_settings

DISCLAIMER = (
    "Disclaimer: This response is for educational and tax planning guidance only and does not "
    "constitute formal tax, legal, or financial advice. Verify figures against incometax.gov.in "
    "or consult a qualified Chartered Accountant before filing your ITR."
)


def _inr(val: float | int | None) -> str:
    if val is None:
        return "₹0"
    n = int(round(float(val)))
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
    return f"-₹{formatted}" if n < 0 else f"₹{formatted}"


def _build_system_prompt(tax_context: dict[str, Any], user_name: str) -> str:
    old_r = tax_context["old_regime"]
    new_r = tax_context["new_regime"]
    recs_text = "\n".join(
        f"- {r['section']} ({r['regime_applicability']}): {r['action']} [Est. tax saved: {_inr(r['estimated_tax_saving'])}]"
        for r in tax_context.get("recommendations", [])[:6]
    )
    return (
        f"You are TaxPilot AI, a friendly, accurate Indian income tax planning assistant helping {user_name}.\n"
        f"Active Tax Context ({tax_context['fy_label']}, governed by {tax_context['governing_act']}):\n"
        f"- Gross Unadjusted Income: {_inr(old_r['gross_total_unadjusted'])}\n"
        f"- New Tax Regime: Taxable {_inr(new_r['taxable_income'])}, Tax {_inr(new_r['total_tax'])}, "
        f"Std Deduction {_inr(new_r['standard_deduction'])}, 80CCD(2) {_inr(new_r['chapter_via_deductions'])}, "
        f"87A Rebate {_inr(new_r['rebate_87a'])}\n"
        f"- Old Tax Regime: Taxable {_inr(old_r['taxable_income'])}, Tax {_inr(old_r['total_tax'])}, "
        f"Total Exemptions & Deductions {_inr(old_r['total_exemptions_and_deductions'])}, "
        f"HRA Exemption {_inr(old_r['hra_exemption'])}\n"
        f"- Recommended Regime: {tax_context['recommended_regime'].upper()} (saves {_inr(tax_context['estimated_savings'])}/year)\n"
        f"- Break-even extra Old deduction needed: {tax_context.get('breakeven_extra_deduction_old')}\n"
        f"Top personalized opportunities:\n{recs_text or '- Currently well optimized.'}\n\n"
        "Guidelines:\n"
        "1. Always cite Indian rupees (₹) formatted clearly and reference exact sections (80C, 80D, 80CCD(1B), 80CCD(2), 80E, 80G, 24(b), 10(13A), 87A).\n"
        "2. Clearly distinguish between Old Regime-only deductions and New Regime-eligible deductions (only Standard Deduction & Employer NPS 80CCD(2)).\n"
        "3. Never invent slabs or limits — stick strictly to the provided context.\n"
        "4. Use concise bullet points and practical next steps.\n"
        "5. End with a short reminder to verify with a CA / incometax.gov.in."
    )


def _builtin_reply(question: str, tax_context: dict[str, Any], user_name: str) -> str:
    q = question.lower()
    old_r = tax_context["old_regime"]
    new_r = tax_context["new_regime"]
    rec_regime = tax_context["recommended_regime"]
    savings = tax_context["estimated_savings"]
    fy_label = tax_context["fy_label"]
    recs = tax_context.get("recommendations", [])
    breakeven = tax_context.get("breakeven_extra_deduction_old")
    first_name = user_name.split()[0] if user_name else "there"

    # Topic 1: Which regime is better?
    if any(k in q for k in ["which regime", "old vs new", "new vs old", "better regime", "compare regime", "switch"]):
        lines = [
            f"Hi {first_name}, for **{fy_label}**, the **{rec_regime.upper()} Tax Regime** is better for your current numbers:",
            "",
            f"- **New Tax Regime:** Taxable income {_inr(new_r['taxable_income'])} → Total tax **{_inr(new_r['total_tax'])}** (effective rate {new_r['effective_tax_rate']}%)",
            f"- **Old Tax Regime:** Taxable income {_inr(old_r['taxable_income'])} → Total tax **{_inr(old_r['total_tax'])}** (effective rate {old_r['effective_tax_rate']}%)",
            f"- **Estimated Annual Savings:** **{_inr(savings)}** ({_inr(savings / 12)}/month) by choosing **{rec_regime.upper()}**.",
            "",
            tax_context["explanation"],
        ]
        if rec_regime == "new" and breakeven and breakeven > 0:
            lines.append(
                f"\n**Break-even Tip:** You would need roughly **{_inr(breakeven)}** in *additional* Old-Regime deductions/exemptions (like 80C, 80D, HRA, or 24(b)) before the Old Regime becomes cheaper than the New Regime."
            )
        lines.append(f"\n_{DISCLAIMER}_")
        return "\n".join(lines)

    # Topic 2: How much tax should I pay?
    if any(k in q for k in ["how much tax", "my tax", "tax liability", "tax payable", "monthly tds", "take home", "salary"]):
        best = new_r if rec_regime == "new" else old_r
        lines = [
            f"Based on your saved data for **{fy_label}** (Gross Income: **{_inr(best['gross_total_unadjusted'])}**):",
            "",
            f"- **Recommended Regime ({rec_regime.upper()}):** **{_inr(best['total_tax'])}/year** (~{_inr(best['monthly_tax'])}/month TDS)",
            f"- **Base Slab Tax:** {_inr(best['slab_tax'])}",
            f"- **Section 87A Rebate:** -{_inr(best['rebate_87a'])}" + (f" | Marginal Relief: -{_inr(best['rebate_marginal_relief'])}" if best['rebate_marginal_relief'] > 0 else ""),
            f"- **Surcharge:** {_inr(best['surcharge'])} ({best['surcharge_rate_pct']}%)",
            f"- **Health & Education Cess (4%):** {_inr(best['cess'])}",
            f"- **Estimated Annual Take-Home:** **{_inr(best['take_home_annual'])}** (~{_inr(best['take_home_monthly'])}/month)",
            "",
            f"For comparison, the other regime would cost **{_inr((old_r if rec_regime == 'new' else new_r)['total_tax'])}/year**.",
            f"\n_{DISCLAIMER}_",
        ]
        return "\n".join(lines)

    # Topic 3: Deductions available / claim
    if any(k in q for k in ["deduction", "80c", "80d", "80g", "80e", "80ccd", "24b", "24(b)", "hra", "exemption", "claim"]):
        lines = [
            f"Here is a clear breakdown of key Indian tax deductions for **{fy_label}** and which regime supports them:",
            "",
            "**Available under BOTH Regimes (Salaried):**",
            f"- **Standard Deduction:** {_inr(new_r['standard_deduction'])} (New) | {_inr(old_r['standard_deduction'])} (Old)",
            "- **Employer NPS — Section 80CCD(2):** Up to **14% of Basic+DA** in New Regime (all sectors) | 10% private / 14% govt in Old Regime (subject to ₹7.5L combined employer EPF+NPS cap).",
            "",
            "**Available ONLY under the Old Tax Regime:**",
            "- **Section 80C (up to ₹1,50,000):** EPF, PPF, ELSS, LIC, Home Loan Principal, Children's Tuition Fees.",
            "- **Section 80CCD(1B) (up to ₹50,000):** Additional self contribution to NPS Tier-I.",
            "- **Section 80D (₹25,000 – ₹1,00,000):** Health insurance for self/family & parents (includes up to ₹5,000 preventive check-up).",
            "- **Section 10(13A) HRA Exemption:** Min of Actual HRA, Rent − 10% (Basic+DA), or 50% metro / 40% non-metro of (Basic+DA).",
            "- **Section 24(b) (up to ₹2,00,000):** Home loan interest for self-occupied property.",
            "- **Section 80E (no cap):** Higher education loan interest (up to 8 years).",
            "- **Section 80G:** Eligible donations to approved funds/charities (cash > ₹2,000 disallowed).",
            "- **Section 80TTA (₹10,000) / 80TTB (₹50,000 senior):** Savings / FD interest deduction.",
            "",
            f"In FY 2026-27, the HRA 50% metro list covers: **Delhi, Mumbai, Kolkata, Chennai, Bengaluru, Hyderabad, Pune, Ahmedabad**."
            if tax_context["financial_year"] == "2026-27"
            else f"For {fy_label}, the HRA 50% metro list covers Delhi, Mumbai, Kolkata, and Chennai.",
            f"\n_{DISCLAIMER}_",
        ]
        return "\n".join(lines)

    # Topic 4: Investment planning / reduce tax
    if any(k in q for k in ["reduce", "save", "lower", "optimize", "invest", "plan", "nps", "elss", "ppf"]):
        lines = [
            f"Here are your top personalized tax-saving moves for **{fy_label}** (currently **{rec_regime.upper()}** saves {_inr(savings)}):",
            "",
        ]
        if recs:
            for idx, r in enumerate(recs[:5], start=1):
                badge = "Works in BOTH Regimes" if r["regime_applicability"] == "both" else "Old Regime Only"
                lines.append(
                    f"{idx}. **{r['section']} — {r['title']}** *({badge})*\n"
                    f"   - {r['action']}\n"
                    f"   - Potential tax savings: **~{_inr(r['estimated_tax_saving'])}**"
                )
        else:
            lines.append("- Your currently entered deductions and regime choice are already well optimized!")
        lines.extend(
            [
                "",
                "**Suggested Investment Split (if opting for Old Regime):**",
                "- Core safety: **EPF / PPF** (tax-free EEE compounding)",
                "- Long-term growth: **ELSS mutual funds** (shortest 3-year 80C lock-in)",
                "- Retirement booster: **Employer NPS u/s 80CCD(2)** (saves tax even in the New Regime!)",
                "- Protection first: **Health Insurance u/s 80D** before tax-saving FDs",
                f"\n_{DISCLAIMER}_",
            ]
        )
        return "\n".join(lines)

    # Topic 5: Slabs
    if any(k in q for k in ["slab", "rate", "rebate", "87a", "cess", "surcharge"]):
        lines = [
            f"**Tax Slabs Overview for {fy_label}:**",
            "",
            "**New Tax Regime (Default):**",
        ]
        for s in new_r["slab_breakdown"]:
            lines.append(f"- {s['label']}: **{s['rate_pct']:g}%**")
        lines.append(f"- Standard Deduction: {_inr(new_r['standard_deduction'])} | Cess: {new_r['cess_rate_pct']:g}%")
        lines.append("")
        lines.append(f"**Old Tax Regime ({tax_context['age_category'].replace('_', ' ').title()}):**")
        for s in old_r["slab_breakdown"]:
            lines.append(f"- {s['label']}: **{s['rate_pct']:g}%**")
        lines.append(f"- Standard Deduction: {_inr(old_r['standard_deduction'])} | Cess: {old_r['cess_rate_pct']:g}%")
        lines.append(f"\n_{DISCLAIMER}_")
        return "\n".join(lines)

    # Default smart summary answer
    top_tip = recs[0]["action"] if recs else "Keep tracking your income and exemptions each quarter."
    return (
        f"Hi {first_name}! I reviewed your tax snapshot for **{fy_label}**:\n\n"
        f"- **Gross Income:** {_inr(old_r['gross_total_unadjusted'])}\n"
        f"- **New Regime Tax:** {_inr(new_r['total_tax'])} | **Old Regime Tax:** {_inr(old_r['total_tax'])}\n"
        f"- **Recommended:** **{rec_regime.upper()} Regime** (saves **{_inr(savings)}/year**)\n"
        f"- **Top Next Step:** {top_tip}\n\n"
        "You can ask me:\n"
        "- *Which tax regime is better for me?*\n"
        "- *How can I reduce my income tax?*\n"
        "- *What deductions can I claim?*\n"
        "- *How much tax should I pay?*\n"
        "- *How can I plan my investments?*\n\n"
        f"_{DISCLAIMER}_"
    )


async def generate_assistant_reply(
    *,
    question: str,
    history: list[dict[str, str]],
    tax_context: dict[str, Any],
    user_name: str,
) -> tuple[str, str]:
    """Return (reply_text, provider_used)."""
    settings = get_settings()
    system_prompt = _build_system_prompt(tax_context, user_name)

    # 1. Try Google Gemini API if configured
    if settings.GEMINI_API_KEY.strip():
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
            contents = []
            for msg in history[-8:]:
                role = "user" if msg["role"] == "user" else "model"
                contents.append({"role": role, "parts": [{"text": msg["content"]}]})
            contents.append({"role": "user", "parts": [{"text": question}]})
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.35, "maxOutputTokens": 900},
            }
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    url,
                    params={"key": settings.GEMINI_API_KEY.strip()},
                    json=payload,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = (
                        data.get("candidates", [{}])[0]
                        .get("content", {})
                        .get("parts", [{}])[0]
                        .get("text", "")
                        .strip()
                    )
                    if text:
                        return text, "gemini"
        except Exception:
            pass

    # 2. Try OpenAI-compatible API if configured
    if settings.OPENAI_API_KEY.strip():
        try:
            url = settings.OPENAI_BASE_URL.rstrip("/") + "/chat/completions"
            messages = [{"role": "system", "content": system_prompt}]
            for msg in history[-8:]:
                messages.append({"role": msg["role"], "content": msg["content"]})
            messages.append({"role": "user", "content": question})
            payload = {
                "model": settings.OPENAI_MODEL,
                "messages": messages,
                "temperature": 0.35,
                "max_tokens": 900,
            }
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY.strip()}"},
                    json=payload,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    text = (
                        data.get("choices", [{}])[0]
                        .get("message", {})
                        .get("content", "")
                        .strip()
                    )
                    if text:
                        return text, "openai"
        except Exception:
            pass

    # 3. Built-in context-aware rule-based engine
    return _builtin_reply(question, tax_context, user_name), "builtin"
