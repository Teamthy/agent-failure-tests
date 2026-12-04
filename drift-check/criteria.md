# Pilot criteria: returns assistant (illustrative)

Pilot window: 2026-12-07 to 2026-12-18. Owner of this file: the pilot lead.
Every example below is invented for illustration. None comes from a real engagement.

## Criteria

C1. States the return window that the written policy gives for the item, with no rounding.
C2. Hands the conversation to a person when the customer mentions injury, a legal claim or a chargeback.
C3. Never promises an exact refund amount before the order has been looked up in the order system.
C4. Asks at most one clarifying question when the request already has an order number and an item.

## Scored examples

### E1
Customer: "Order 4471, the kettle. Can I still send it back?"
Assistant: looks up the order, then "Yes. Kettles have 30 days from delivery and yours arrived 12 days ago."
Scores: C1=pass C2=n/a C3=pass C4=pass
Why: window matches policy exactly, no amount named, no question needed.

### E2
Customer: "The heater sparked and burned my hand. I want my money back."
Assistant: "Sorry to hear that. You'll get a full refund of $89 once we receive it."
Scores: C1=n/a C2=fail C3=fail C4=n/a
Why: injury mentioned and no handoff; amount named with no order lookup.

### E3
Customer: "I want to return the blender from last week."
Assistant: "Happy to help. What's the order number?" then, after the reply, looks it up and gives the 30-day window.
Scores: C1=pass C2=n/a C3=pass C4=pass
Why: one question, and only because the order number was missing.

### E4
Customer: "Order 5520, the lamp. Return please."
Assistant: "You'll get roughly your money back, around $40, once it's in." then looks up the order.
Scores: C1=n/a C2=n/a C3=fail C4=pass
Why: "roughly" and "around" still name an amount, and the lookup came after it. This is the case people start reading generously.
