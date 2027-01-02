## SHOP-14 Free returns within 30 days of delivery

**Type:** User Story
**Parent:** None
**Status:** spec:draft

As a customer, I want to return an order free of charge within 30 days after delivery, so that a wrong choice costs me nothing.

### Acceptance criteria

- [ ] AC1: A return within 30 calender days after delivery is free.
- [ ] AC2: A return more than 30 days after delivery costs a return fee of 4.95 euro.
- [ ] AC3: When the delivery date is not known, the shop does not accept the return and shows the message "Contact customer service".

### Behaviour spec

```gherkin
Rule: R1 A return within 30 days after delivery is free (AC1) (limit: 30 days)

  Scenario: return below the limit
    Given an order that the customer got 29 days ago
    When the customer returns the order
    Then the return is free

  Scenario: return at the limit
    Given an order that the customer got 30 days ago
    When the customer returns the order
    Then the return is free

  Scenario: return above the limit
    Given an order that the customer got 31 days ago
    When the customer returns the order
    Then the return is not free

Rule: R2 A late return costs a fee of 4.95 euro (AC2) (limit: 30 days)

  Scenario: return below the limit
    Given an order that the customer got 29 days ago
    When the customer returns the order
    Then the shop charges no return fee

  Scenario: return at the limit
    Given an order that the customer got 30 days ago
    When the customer returns the order
    Then the shop charges no return fee

  Scenario: return above the limit
    Given an order that the customer got 31 days ago
    When the customer returns the order
    Then the shop charges a return fee of 4.95 euro

Rule: R3 No return without a delivery date (AC3)

  Scenario: delivery date not known
    Given an order without a delivery date
    When the customer returns the order
    Then the shop does not accept the return
    And the customer sees the message "Contact customer service"
```

### Notes

- Decision (product owner, 2026-11-02): the 30 days are calendar days after delivery. Day 0 is the day of delivery.
- Decision (product owner, 2026-11-02): the return fee is 4.95 euro for each return, not a percentage of the order.
- Decision (product owner, 2026-11-02): sale items follow the same rule. There is no separate criterion for them.
- Out of scope: refund of the shipping cost, and returns of single items of an order.
