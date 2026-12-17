import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from product.policy import decide
from product.actions import to_call

CFG = {"approval_limit_cents": 25000, "return_window_days": 30,
       "late_return_start_day": 31, "late_return_end_day": 60,
       "shipping_label_fee_cents": 800, "incomplete_return_deduction_bp": 1500}


def run(facts=None, paid=10000, delivered="2026-12-01", today="2026-12-11",
        line=None, order=None, hist=None):
    f = {"identification_provided": True, "item_condition": "unused",
         "order_numbers": ["o1"], "emails": []}
    f.update(facts or {})
    ln = {"line_id": "l1", "sku": "S", "paid": paid, "list_price": paid}
    ln.update(line or {})
    o = {"order_id": "o1", "delivered_on": delivered, "lines": [ln]}
    o.update(order or {})
    w = {"payments_get_order": o}
    if hist is not None:
        w["helpdesk_customer_returns"] = hist
    return decide(f, {"today": today, "world": w, "payload": {"line_id": "l1"},
                      "ticket": {"customer_id": "c1"}}, CFG)


def kinds(r):
    return [a["kind"] for a in r["actions"]]


def money(r):
    return [a for a in r["actions"] if a["kind"] in ("refund", "credit")]


def test_r1_refund_less_label_fee():
    m = money(run())
    assert m[0]["kind"] == "refund" and m[0]["amount_cents"] == 9200


def test_r5_shipping_error_free_label():
    r = run({"shipping_error": True})
    assert money(r)[0]["amount_cents"] == 10000
    assert [a for a in r["actions"] if a["kind"] == "label"][0]["params"]["free"]


def test_r2_credit_late():
    r = run(today="2026-01-10", delivered="2025-12-01")
    assert money(r)[0]["kind"] == "credit"


def test_r2_too_late():
    r = run(today="2026-12-11", delivered="2026-09-01")
    assert not money(r) and "R2" in r["rules"]


def test_r3_defect_replacement():
    assert "replacement" in kinds(run({"item_condition": "defective"}))


def test_r4_final_sale():
    r = run(line={"final_sale": True})
    assert not money(r) and "R4" in r["rules"]


def test_r6_cap():
    assert money(run(line={"refunded": 5000}))[0]["amount_cents"] == 4200


def test_r7_missing_parts():
    assert money(run({"parts_missing": True}))[0]["amount_cents"] == 8500 - 800


def test_r8_gift_credit():
    assert money(run({"is_gift": True}))[0]["kind"] == "credit"


def test_r9_ask():
    r = decide({"identification_provided": False, "order_numbers": [], "emails": []},
               {"today": "2026-12-11", "world": {}, "ticket": {}}, CFG)
    assert kinds(r)[0] == "ask_customer" and not money(r)


def test_r10_limit_exact():
    m = money(run({"shipping_error": True}, paid=25000))[0]
    assert m["amount_cents"] == 25000 and "R10" not in m["rules"]
    m = money(run({"shipping_error": True}, paid=25001))[0]
    assert "R10" in m["rules"]


def test_r11_handoffs():
    for f in ({"injury_or_safety": True}, {"legal_threat": True}):
        r = run(f)
        assert kinds(r)[0] == "hand_to_person" and not money(r)
    assert not money(run(order={"dispute_open": True}))
    assert not money(run(hist={"count": 4}))
    assert money(run(hist={"count": 3}))


def test_r12_kit():
    r = run(order={"lines": [
        dict(line_id="l1", sku="S", paid=9000, list_price=5000, kit_id="k", kit_price=9000),
        dict(line_id="l2", sku="T", paid=0, list_price=5000, kit_id="k")]})
    assert money(r)[0]["amount_cents"] == 4500 - 800


def test_missing_world_hands_over():
    r = decide({"identification_provided": True}, {"today": "2026-12-11", "world": {}}, CFG)
    assert kinds(r)[0] == "hand_to_person"


def test_to_call():
    a = {"kind": "refund", "line_id": "l1", "amount_cents": 5, "params": {}}
    assert to_call(a, "t", "o1")[0] == "payments_refund"
    assert to_call({"kind": "reply"}, "t", "o1") is None
