"""Restricted, deterministic cost-comparison calculator."""
import re
from decimal import Decimal, InvalidOperation

NUMBER = r"(\d+(?:,\d{3})*(?:\.\d+)?)"

def parse_option(question, letter):
    pattern = (
        r"\boption\s+" + letter +
        r"\s+costs?\s+\$?\s*" + NUMBER +
        r"\s*(?:dollars?|usd)?\s+initially\s+and\s+\$?\s*" +
        NUMBER + r"\s*(?:dollars?|usd)?\s+monthly\b"
    )
    match = re.search(pattern, question, re.IGNORECASE)
    if not match:
        return None
    try:
        return tuple(Decimal(x.replace(",", "")) for x in match.groups())
    except InvalidOperation:
        return None

def cost_comparison(question):
    """Return verified results, or None for unsupported input."""
    a = parse_option(question, "A")
    b = parse_option(question, "B")
    duration = re.search(
        r"\b(?:after|over|for)\s+(\d+)\s+months?\b",
        question,
        re.IGNORECASE,
    )

    if not (a and b and duration):
        return None

    months = int(duration.group(1))
    if months < 1 or months > 1200:
        return None

    a_initial, a_monthly = a
    b_initial, b_monthly = b

    if any(x < 0 for x in (*a, *b)):
        return None

    a_total = a_initial + a_monthly * months
    b_total = b_initial + b_monthly * months

    if a_monthly == b_monthly:
        break_even = (
            "Always equal" if a_initial == b_initial
            else "No break-even point (equal monthly costs)"
        )
    else:
        point = (b_initial - a_initial) / (a_monthly - b_monthly)
        break_even = (
            f"{point} months" if point >= 0
            else "No future break-even point"
        )

    if a_total < b_total:
        cheaper = "Option A"
    elif b_total < a_total:
        cheaper = "Option B"
    else:
        cheaper = "Both options cost the same"

    savings = abs(a_total - b_total)

    return (
        f"Verified deterministic calculation\n"
        f"Break-even: {break_even}\n"
        f"Option A after {months} months: ${a_total}\n"
        f"Option B after {months} months: ${b_total}\n"
        f"Cheaper option: {cheaper}\n"
        f"Savings: ${savings}"
    )
