## SHOP-31 Return on day 30 is charged a fee

**Type:** Bug
**Parent:** None
**Status:** spec:draft

A customer returned an order on day 30 after delivery and paid the return fee of 4.95 euro. Returns within 30 days after delivery must be free (rule of SHOP-12).

### Steps to reproduce

1. Place an order and mark it as delivered.
2. Set the clock to 30 days after the delivery.
3. Return the order.

### Acceptance criteria

- [ ] AC1: A return within 30 calendar days after delivery is free, also on day 30.
- [ ] AC2: A return more than 30 days after delivery still costs 4.95 euro.

### Behaviour spec

```gherkin
Rule: R1 A return within 30 days after delivery is free (AC1)
  Now: a return on day 30 costs 4.95 euro.

  Scenario: return on the last free day
    Given an order that the customer got 30 days ago
    When the customer returns the order
    Then the shop charges a return fee of 4.95 euro
```
