## SHOP-25 Returns and exchanges

**Type:** User Story
**Parent:** None
**Status:** spec:draft

As a customer, I want to return or exchange the items of an order, so that a wrong choice costs me little.

### Acceptance criteria

- [ ] AC1: A return within 30 calendar days after delivery is free.
- [ ] AC2: A return more than 30 days after delivery costs a return fee of 4.95 euro.
- [ ] AC3: The refund goes to the payment method of the order.
- [ ] AC4: The customer gets a return label by email.
- [ ] AC5: The customer can exchange an item for another size of the same product.
- [ ] AC6: An exchange is free.
- [ ] AC7: When the new size is out of stock, the shop offers a refund instead of an exchange.
- [ ] AC8: The shop sends the new item when the warehouse receives the old item.
- [ ] AC9: The customer sees the status of each return and exchange in the account.

### Behaviour spec

```gherkin
Rule: R1 A return within 30 days after delivery is free (AC1)

  Scenario: a return within 30 days after delivery is free
    Given an order that the customer got 10 days ago
    When the customer returns the order
    Then the return is free

Rule: R2 A late return costs 4.95 euro (AC2)

  Scenario: a late return costs 4.95 euro
    Given an order that the customer got 40 days ago
    When the customer returns the order
    Then the shop charges a return fee of 4.95 euro

Rule: R3 The refund goes to the original payment method (AC3)

  Scenario: the refund goes to the original payment method
    Given a returned order that the customer paid by credit card
    When the warehouse accepts the return
    Then the shop refunds the amount to the credit card

Rule: R4 The customer gets a return label by email (AC4)

  Scenario: the customer gets a return label by email
    Given a customer who starts a return
    When the customer confirms the return
    Then the customer gets a return label by email

Rule: R5 The customer can exchange an item for another size (AC5)

  Scenario: the customer can exchange an item for another size
    Given an order with a shirt in size M
    When the customer asks for an exchange to size L
    Then the shop reserves a shirt in size L

Rule: R6 An exchange is free (AC6)

  Scenario: an exchange is free
    Given a customer who exchanges a shirt
    When the customer confirms the exchange
    Then the shop charges no fee

Rule: R7 No exchange when the new size is out of stock (AC7)

  Scenario: no exchange when the new size is out of stock
    Given a shirt in size L that is out of stock
    When the customer asks for an exchange to size L
    Then the shop offers a refund instead

Rule: R8 The shop sends the new item after the old item arrives (AC8)

  Scenario: the shop sends the new item after the old item arrives
    Given an exchange of a shirt
    When the warehouse receives the old shirt
    Then the shop sends the new shirt
```
