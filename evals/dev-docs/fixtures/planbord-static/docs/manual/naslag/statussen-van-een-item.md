---
title: Statussen van een item
description: Elke status die een item in Planbord kan hebben, wat de status betekent, en wie de status mag veranderen. Met het formaat van een importbestand.
type: reference
owner: Team Docs
last_validated: 2026-12-22
audience: end-user
status: draft
search_terms: status, geblokkeerd, klaar, importeren
applies_to: Planbord
---

Een item heeft altijd precies één status. De status bepaalt in welke kolom het item staat.

![De weg van een item over het bord in vier stappen: nieuw, Te doen, Bezig en Klaar.](img/levensloop-wide-light.svg "De weg van een item over het bord. De blauwe rand is de stap waarin de productowner het werk kiest.")

| Status | Betekenis | Wie verandert de status |
|---|---|---|
| **Nieuw** | Het item is gemaakt, maar nog niet beoordeeld | Iedereen in het project |
| **Te doen** | Het item is klaar om op te pakken | Productowner |
| **Bezig** | Iemand werkt aan het item | Het teamlid van het item |
| **Geblokkeerd** | Het werk staat stil door een probleem | Het teamlid van het item |
| **Klaar** | Het werk is af en gecontroleerd | Productowner |

:::caution
Een item met de status **Klaar** kun je niet meer verwijderen. Je kunt het item wel archiveren.
:::

## Statussen in een importbestand

Importeer je items uit een ander programma? Gebruik dan in de kolom `status` de namen van de tabel. Dit is een voorbeeld van een importbestand:

```csv title="items.csv"
titel,status,eigenaar,punten
Contactpagina maken,Te doen,Sanne,3
Logo aanpassen,Bezig,Ahmed,2
Teksten controleren,Klaar,Sanne,1
```
