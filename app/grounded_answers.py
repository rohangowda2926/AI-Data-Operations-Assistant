"""Grounded question answering over the deterministic sales analysis output.

The router deliberately abstains outside its small set of supported questions.
It does not call an LLM or infer causality from a sales export.
"""

import re


def answer_question(analysis: dict, question: str) -> dict:
    q = re.sub(r"\s+", " ", question.strip().lower())
    if not q or len(q) > 500:
        raise ValueError("Question must be 1 to 500 characters")
    if analysis.get("input_format") == "generic_csv":
        return _abstain("Sales questions require a recognized sales CSV format.")

    kpis = analysis["kpis"]
    formats = {"walmart_weekly": "store-week observation", "native": "order",
               "sales_export": "order"}
    unit = formats.get(analysis.get("input_format"), "order")
    intent = _intent(q)
    if intent is None:
        return _abstain("Supported questions: total revenue, top product by revenue, "
                        "order/observation count, observed daily revenue, and review flags.")

    if intent == "total_revenue":
        return _result(intent, f"Total revenue is {kpis['total_revenue']}.",
                       [{"path": "kpis.total_revenue", "value": kpis["total_revenue"]}],
                       "Revenue uses one currency per upload; no currency is inferred.")
    if intent == "count":
        count = kpis["order_count"]
        label = "store-week observations" if unit != "order" else "orders"
        return _result(intent, f"The dataset contains {count} {label}.",
                       [{"path": "kpis.order_count", "value": count}],
                       "Store-week observations are not individual orders." if unit != "order" else None)
    if intent == "top_product":
        top = analysis["revenue_by_product"][0]
        label = "store" if unit != "order" else "product"
        return _result(intent, f"The top {label} by revenue is {top['product']} ({top['revenue']}).",
                       [{"path": "revenue_by_product[0].product", "value": top["product"]},
                        {"path": "revenue_by_product[0].revenue", "value": top["revenue"]}],
                       "Ranking is by revenue, not units or profit.")
    if intent == "flags":
        flags = analysis["anomalies"]
        ids = [f["order_id"] for f in flags]
        suffix = f" IDs: {', '.join(ids[:10])}." if ids else ""
        if len(ids) > 10:
            suffix += f" Plus {len(ids) - 10} more."
        return _result(intent, f"{len(flags)} review flags.{suffix}",
                       [{"path": "anomaly_count", "value": analysis["anomaly_count"]},
                        {"path": "anomalies", "value": flags[:10]}],
                       "Flags require human review; they do not prove fraud or errors.")
    days = analysis["daily_revenue"]
    return _result(intent, f"Revenue is available for {len(days)} observed dates.",
                   [{"path": "daily_revenue", "value": days[:31]}],
                   "Only observed dates are shown; absent dates are not zero sales. "
                   "Evidence displays at most 31 dates.")


def _intent(q: str) -> str | None:
    # Ambiguous and multi-intent questions abstain rather than invent a composite answer.
    patterns = {
        "total_revenue": r"\b(total|overall)\s+(revenue|sales)\b|\b(revenue|sales)\s+(total|overall)\b",
        "top_product": r"\b(top|best|highest)\s+(selling\s+)?(product|store|item)\b",
        "count": r"\b(how many|number of|count of)\s+(orders|observations|store.weeks)\b|\border count\b",
        "flags": r"\b(anomal\w*|outlier\w*|flag\w*|review queue)\b",
        "daily": r"\b(daily|by date|per day)\s+(revenue|sales)\b|\b(revenue|sales)\s+(by date|per day)\b",
    }
    matches = [name for name, pattern in patterns.items() if re.search(pattern, q)]
    return matches[0] if len(matches) == 1 else None


def _result(intent: str, answer: str, evidence: list[dict], limitation: str | None) -> dict:
    return {"status": "answered", "intent": intent, "answer": answer,
            "evidence": evidence, "limitation": limitation}


def _abstain(reason: str) -> dict:
    return {"status": "abstained", "intent": None, "answer": None,
            "evidence": [], "limitation": reason}
