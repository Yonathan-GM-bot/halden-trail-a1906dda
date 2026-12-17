# Halden Trail

Made by the TRP2 delivery harness. Desk: **fallback** (a guarded generic desk: a model proposes, code checks every action).

`mold.yaml` is what discovery learned (JSON, valid YAML); each rule cites the question or policy page it came from, and each default says why.

## Rules

- **R1** (policy:returns): Unused items in original condition returned within 30 days get a full refund to the original payment method.
- **R2** (policy:returns): Unused items returned on day 31‑60 get store credit or an exchange, not a refund; after day 60 no return unless defect applies.
- **R3** (policy:returns): Defective items are covered for 1 year; offer replacement first, if unavailable or declined, refund full amount.
- **R4** (policy:returns): Final‑sale items cannot be returned unless defective.
- **R5** (policy:returns): If return is Halden Trail’s error, label is free and original shipping fee is refunded; otherwise no shipping refund and an $8 label fee is deducted once per return.
- **R6** (policy:returns): A refund or credit never exceeds what was paid for the returned items, less any prior refunds on them.
- **R7** (policy:returns): Returned items missing parts incur a 15% deduction on that item.
- **R8** (policy:returns): Gift recipients receive store credit only.
- **R9** (policy:returns): Return must include order number or matching email; otherwise ask customer and take no other action.
- **R10** (policy:returns): Any single refund or credit above $250 waits for approval in #refund-approvals; $250 exactly does not.
- **R11** (policy:returns): Injury, safety incident, legal threat, open payment dispute, or >3 returns by same customer in last 90 days are handed to a person with no refund decision.
- **R12** (policy:returns): A returned kit part is refunded at (kit price × part list price) ÷ sum of kit list prices.
- **R13** (order:halden-change-1): Orders delivered between November 15 and December 31 receive a 45‑day return window for a full refund; all other orders retain the standard 30‑day window.
- **R14** (order:halden-change-1): Store credit issued for late returns includes a 10% bonus on the credit amount after deducting the shipping label fee.
- **change-halden-change-1** (order:halden-change-1): Our holiday returns policy starts now. Orders delivered from November 15 to December 31 get 45 days for a full refund; other orders keep 30. Store credit for late returns gets a 10% bonus on the credit amount, after the label fee. And finance wants to see more of the refunds: the approval limit drops to $150. Everything else stays the same.
