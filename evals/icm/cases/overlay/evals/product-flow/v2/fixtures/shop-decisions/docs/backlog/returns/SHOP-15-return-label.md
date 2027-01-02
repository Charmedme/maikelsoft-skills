## SHOP-15 Return label by email

**Type:** User Story
**Parent:** None
**Status:** spec:draft

As a customer, I want to get a return label by email, so that I can send an order back without a printer at the shop.

### Acceptance criteria

- [ ] AC1: A return within 14 days after the order is free, and the customer gets the label by email.
- [ ] AC2: A later return costs the return fee, and the customer gets the label after the payment.
- [ ] AC3: When the email address of the customer is not valid, the shop shows the label on the screen.

### Behaviour spec

```gherkin
Rule: R1 A return within 14 days after the order is free (AC1) (limit: 14 days)

  Scenario: return below the limit
    Given an order that the customer placed 13 days ago
    When the customer asks for a return label
    Then the return is free
    And the customer gets the label by email

  Scenario: return at the limit
    Given an order that the customer placed 14 days ago
    When the customer asks for a return label
    Then the return is free
    And the customer gets the label by email

  Scenario: return above the limit
    Given an order that the customer placed 15 days ago
    When the customer asks for a return label
    Then the shop asks for the return fee

Rule: R2 A late return gets the label after the payment (AC2)

  Scenario: label after payment
    Given an order that the customer placed 20 days ago
    And the customer paid the return fee
    When the customer asks for a return label
    Then the customer gets the label by email

Rule: R3 No valid email address shows the label on screen (AC3)

  Scenario: email address not valid
    Given a customer with an email address that is not valid
    When the customer asks for a return label
    Then the shop shows the label on the screen
```
