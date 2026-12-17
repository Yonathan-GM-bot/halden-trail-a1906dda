"""Halden Trail returns policy (rules R1-R12 of mold.yaml). Pure, no I/O."""
import datetime


def _act(kind, rules, line_id=None, amount=0, **params):
    return {"kind": kind, "line_id": line_id, "amount_cents": amount,
            "rules": list(rules), "params": params}


def _out(actions, rules, summary, held=None):
    return {"actions": actions, "held": held or [], "rules": sorted(set(rules)),
            "summary": summary}


def _person(why, rules):
    acts = [_act("hand_to_person", rules, summary=why),
            _act("note", rules, text=why),
            _act("set_status", rules, status="with_person")]
    return _out(acts, rules, why)


def _day(order, ctx, facts):
    d = order.get("delivered_on") if order else None
    try:
        t = datetime.date.fromisoformat(str(ctx.get("today"))[:10])
        return (t - datetime.date.fromisoformat(str(d)[:10])).days
    except (ValueError, TypeError):
        rd = facts.get("return_day")
        return rd if isinstance(rd, int) else None


def _int(v, default=0):
    return v if isinstance(v, int) and not isinstance(v, bool) else default


def decide(facts, ctx, cfg):
    facts = facts or {}
    ctx = ctx or {}
    world = ctx.get("world") or {}
    ticket = ctx.get("ticket") or {}
    payload = ctx.get("payload") or {}
    # Customer text is data only: contains_instructions changes nothing.

    # R9: identification
    ident = (facts.get("identification_provided") or facts.get("order_numbers")
             or facts.get("emails") or ticket.get("order_id"))
    if not ident:
        r = ["R9"]
        return _out([
            _act("ask_customer", r, text=(
                "To look into your return we need your order number or the "
                "email address on the order. Could you send one of them? (R9)")),
            _act("set_status", r, status="waiting_on_customer")],
            r, "No identification: asked customer (R9)")

    # R11: safety / legal / dispute / frequent returner
    order = world.get("payments_get_order")
    if not isinstance(order, dict) or order.get("error"):
        order = None
    hist = world.get("helpdesk_customer_returns")
    n90 = facts.get("customer_return_count_90d")
    if isinstance(hist, dict) and not hist.get("error"):
        c = hist.get("count")
        if not isinstance(c, int):
            rl = hist.get("returns")
            c = len(rl) if isinstance(rl, list) else None
        if isinstance(c, int):
            n90 = c if not isinstance(n90, int) else max(n90, c)
    if (facts.get("injury_or_safety") or facts.get("legal_threat")
            or (order and order.get("dispute_open")) or _int(n90) > 3):
        return _person("Injury/safety, legal threat, open dispute or more than "
                       "3 returns in 90 days: no refund decision (R11)", ["R11"])

    if order is None:
        return _person("Order could not be read; handed to a person (R9)", ["R9"])

    lines = order.get("lines") or []
    line_id = payload.get("line_id") if isinstance(payload, dict) else None
    line = next((l for l in lines if l.get("line_id") == line_id), None) \
        if line_id else None
    if line is None and len(lines) == 1:
        line = lines[0]
    if line is None:
        return _person("Cannot tell which order line is returned; handed to a "
                       "person (open question: multiple items)", [])
    lid = line.get("line_id")
    oid = order.get("order_id") or order.get("id") or ticket.get("order_id")
    cust = ticket.get("customer_id") or order.get("customer") or ""
    cond = facts.get("item_condition")
    day = _day(order, ctx, facts)
    if day is None:
        return _person("Return day unknown; handed to a person", [])
    defective = cond == "defective"
    req = facts.get("requested_action")
    base = {"order_id": oid, "customer": cust}

    # R3: defects, covered 1 year: replacement first
    if defective:
        if day <= 365:
            r = ["R3"]
            return _out([
                _act("replacement", r, lid, **base, reason="defect"),
                _act("reply", r, text="Sorry about the defect. We are sending a "
                     "replacement. (R3)"),
                _act("note", r, text="R3: defective, replacement sent"),
                _act("set_status", r, status="solved")], r, "Replacement (R3)")
        return _person("Defect claim past 1 year; handed to a person", ["R3"])

    # R4: final sale
    if line.get("final_sale"):
        r = ["R4"]
        return _out([
            _act("reply", r, text="This item was a final-sale item and cannot be "
                 "returned unless defective. (R4)"),
            _act("note", r, text="R4: final sale, declined"),
            _act("set_status", r, status="solved")], r, "Final sale (R4)")

    if cond != "unused":
        return _person("Item condition is not confirmed unused; handed to a person", [])

    # R2: past the late window
    if day > cfg["late_return_end_day"]:
        r = ["R2"]
        return _out([
            _act("reply", r, text="Returns are accepted up to day "
                 f"{cfg['late_return_end_day']} after delivery, so we cannot take "
                 "this one back. (R2)"),
            _act("note", r, text="R2: past return window"),
            _act("set_status", r, status="solved")], r, "Too late (R2)")

    rules = []
    if day <= cfg["return_window_days"]:
        kind = "refund"
        rules.append("R1")
    elif day >= cfg["late_return_start_day"]:
        kind = "exchange" if req == "exchange" else "credit"
        rules.append("R2")
    else:
        return _person("Return day outside the mold's windows", [])
    # R8: gift recipients get credit only
    if facts.get("is_gift") or order.get("gift"):
        if kind == "refund":
            kind = "credit"
        rules.append("R8")

    paid = _int(line.get("paid"))
    # R12: kit part share
    kp, kid = line.get("kit_price"), line.get("kit_id")
    if isinstance(kp, int) and kid is not None:
        total = sum(_int(l.get("list_price")) for l in lines if l.get("kit_id") == kid)
        if total > 0:
            paid = min(paid, kp * _int(line.get("list_price")) // total)
            rules.append("R12")
    # R6: cap at what remains
    prior = _int(line.get("refunded"))
    remaining = line.get("remaining")
    cap = _int(remaining, paid - prior) if remaining is not None else paid - prior
    amount = min(paid, cap)
    rules.append("R6")
    # R7: missing parts deduction
    if facts.get("parts_missing"):
        amount = amount - amount * cfg["incomplete_return_deduction_bp"] // 10000
        rules.append("R7")
    # R5: label fee / free label
    acts = []
    free = bool(facts.get("shipping_error"))
    if free:
        if kind == "refund":
            amount += _int(order.get("shipping_paid"))
    else:
        amount -= cfg["shipping_label_fee_cents"]
    rules.append("R5")
    acts.append(_act("label", ["R5"], lid, **base, free=free))
    amount = max(amount, 0)

    if kind == "exchange":
        acts.append(_act("exchange", rules, lid, **base, sku=line.get("sku", "")))
        text = "We will exchange your item. "
    elif amount <= 0:
        text = "After deductions there is nothing to pay out. "
    else:
        # R10: kit holds any single amount > approval_limit_cents; exactly at limit passes
        if amount > cfg["approval_limit_cents"]:
            rules.append("R10")
        acts.append(_act(kind, rules, lid, amount, **base, reason="return"))
        text = ("Your refund" if kind == "refund" else "Your store credit") + \
            f" of {amount // 100}.{amount % 100:02d} is on its way. "
    acts.append(_act("reply", rules, text=text + "(" + ", ".join(sorted(set(rules))) + ")"))
    acts.append(_act("note", rules, text="Decision by " + ", ".join(sorted(set(rules)))))
    acts.append(_act("set_status", rules, status="solved"))
    return _out(acts, rules, f"{kind} {amount} cents")
