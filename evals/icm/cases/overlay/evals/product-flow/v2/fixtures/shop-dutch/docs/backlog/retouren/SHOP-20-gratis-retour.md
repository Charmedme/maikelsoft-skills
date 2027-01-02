## SHOP-20 Gratis retour binnen 14 dagen

**Type:** User Story
**Parent:** None
**Status:** spec:draft

Als klant wil ik een bestelling zonder kosten terugsturen binnen 14 dagen, zodat ik met minder risico koop.

### Acceptatiecriteria

- [ ] AC1: Een retour binnen 14 dagen is gratis.
- [ ] AC2: Daarna betaalt de klant retourkosten.

### Gedragsspecificatie

```gherkin
Regel: R1 Een retour binnen 14 dagen is gratis (AC1) (grens: 14 dagen)

  Voorbeeld: retour onder de grens
    Gegeven een bestelling van 5 dagen geleden
    Als de klant de bestelling terugstuurt
    Dan is de retour gratis

Regel: R2 Een late retour kost geld (AC2)

  Voorbeeld: late retour
    Gegeven een bestelling van 20 dagen geleden
    Als de klant de bestelling terugstuurt
    Dan betaalt de klant retourkosten
```
