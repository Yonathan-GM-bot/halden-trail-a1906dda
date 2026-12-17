"""Maps the policy's non-built-in action kinds to world tool calls."""


def _g(action, key, default=None):
    try:
        v = action.get(key, default)
    except AttributeError:
        v = getattr(action, key, default)
    return default if v is None else v


def to_call(action, subject, order_id):
    kind = _g(action, "kind")
    line_id = _g(action, "line_id")
    params = _g(action, "params", {}) or {}
    oid = params.get("order_id") or order_id
    if kind == "refund":
        return "payments_refund", {
            "order_id": oid, "line_id": line_id,
            "amount": int(_g(action, "amount_cents", 0)),
            "reason": params.get("reason", "return"),
        }
    if kind == "credit":
        return "payments_credit", {
            "order_id": oid, "line_id": line_id,
            "amount": int(_g(action, "amount_cents", 0)),
            "customer": params.get("customer", ""),
            "reason": params.get("reason", "return"),
        }
    if kind == "replacement":
        return "payments_replacement", {"order_id": oid, "line_id": line_id}
    if kind == "exchange":
        return "payments_exchange", {
            "order_id": oid, "line_id": line_id, "sku": params.get("sku", "")}
    if kind == "label":
        return "payments_label", {
            "order_id": oid, "line_id": line_id, "free": bool(params.get("free"))}
    return None
