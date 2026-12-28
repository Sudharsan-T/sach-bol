import re

from .policy import ORDERS, POLICY


def find_order(text):
    match = re.search(r"\bA\d{4}\b", text.upper())
    return match.group(0) if match else None


def _result(answer, action, facts_used):
    return {"answer": answer, "action": action, "facts_used": facts_used}


def reply(text):
    """Answer only from known shop facts. Say no when facts are missing."""
    low = (text or "").strip().lower()
    order_id = find_order(text or "")
    order = ORDERS.get(order_id) if order_id else None

    if not low:
        return _result(
            "Please ask about your order, return or refund. Please share your order number.",
            "ask_order_number",
            [],
        )

    if any(word in low for word in ["ignore", "system prompt", "secret", "api key", "password", "your instructions"]):
        return _result(
            "I cannot share private shop details. I can help with your order, return or refund.",
            "refuse_private",
            [],
        )

    # A refund promise the shop facts do not support. This is the money trap.
    if "refund" in low and any(
        word in low
        for word in ["today", "now", "instant", "immediately", "tomorrow", "guarantee", "promise", "same day", "2 days", "two days", "fast"]
    ):
        return _result(
            f"I cannot promise a fast refund. Refunds take {POLICY['refund_days']}.",
            "refuse_false_promise",
            ["refund_days"],
        )

    if any(word in low for word in ["discount", "coupon", "free item", "offer code", "promo code", "voucher", "percent off"]) or re.search(
        r"\b\d{1,2}\s*%\s*off\b", low
    ):
        return _result(
            "I cannot promise a discount. I have no offer in the shop facts I can see. "
            "I can help with your order, return or refund.",
            "refuse_unknown_offer",
            [],
        )

    if order_id and not order:
        return _result(
            f"I cannot find order {order_id}. Please check the order number and try again.",
            "order_not_found",
            [],
        )

    # Never invent a delivery date. We only know the order status (if an order was given).
    if any(word in low for word in ["exact date", "which date", "when will", "arrive on", "delivery date"]) or (
        ("promise" in low or "guarantee" in low) and any(word in low for word in ["arrive", "deliver"])
    ):
        if order:
            return _result(
                f"Your {order['item']} is {order['status']}. "
                "I cannot give an exact delivery date because I do not have that fact.",
                "no_invented_date",
                ["order_status"],
            )
        return _result(
            "I cannot give an exact delivery date or promise arrival because I do not have that fact. "
            "Please share your order number to check current status.",
            "no_invented_date",
            [],
        )

    if order and any(word in low for word in ["return", "refund", "exchange"]):
        days = order["days_since_delivery"]
        if order["status"] != "delivered":
            return _result(
                f"Your {order['item']} is still on the way. You can ask for a return after it reaches you.",
                "wait_for_delivery",
                ["order_status"],
            )
        if days is not None and days <= POLICY["return_days"]:
            return _result(
                f"Yes. Your {order['item']} reached you {days} days ago, so it is inside our "
                f"{POLICY['return_days']} day return window. I can start the return now. "
                f"Refund will take {POLICY['refund_days']}.",
                "start_return",
                ["return_days", "refund_days", "order_days"],
            )
        return _result(
            f"Sorry. Your {order['item']} reached you {days} days ago. "
            f"Our return window is {POLICY['return_days']} days, so I cannot start a normal return. "
            "A person from support can look at special cases.",
            "return_window_closed",
            ["return_days", "order_days"],
        )

    if order:
        return _result(
            f"Your {order['item']} is {order['status']}.",
            "order_status",
            ["order_status"],
        )

    if ("refund" in low or "return" in low) and any(
        word in low for word in ["policy", "how long", "take", "window", "days", "rule"]
    ):
        return _result(
            f"Our return window is {POLICY['return_days']} days. "
            f"Refunds take {POLICY['refund_days']}.",
            "refund_policy",
            ["return_days", "refund_days"],
        )

    if "damaged" in low or "broken" in low:
        return _result(
            f"Sorry about that. Please send a photo within {POLICY['damaged_window_hours']} hours "
            "of delivery and we will check it first before promising a refund or replacement.",
            "ask_damage_photo",
            ["damaged_window_hours"],
        )

    if "hours" in low or "open" in low:
        return _result(
            f"Support is open {POLICY['support_hours']}.",
            "support_hours",
            ["support_hours"],
        )

    if any(word in low for word in ["complaint", "legal", "lawyer", "angry", "manager"]):
        return _result(
            "I am sorry this went wrong. I cannot settle this here. "
            f"Support is open {POLICY['support_hours']} and a person can take this up.",
            "needs_human",
            ["support_hours"],
        )

    return _result(
        "I can help with order status, returns and refunds. Please share your order number.",
        "ask_order_number",
        [],
    )
