# Processen en rollen van Planbord

Notities van de productowner voor de handleiding. Dit is geen pagina van de handleiding.

## Proces 1: werken met het bord

Het team werkt elke dag met het bord. Een item gaat van Backlog naar Bezig, naar Review en naar Klaar.

- De productowner maakt items en zet de Backlog in volgorde van waarde.
- Een ontwikkelaar pakt een item, zet het op Bezig en koppelt een branch. Na het werk zet hij het item op Review.
- Een tester toetst het item tegen de acceptatiecriteria. Goed: naar Klaar. Niet goed: terug naar Bezig.
- Elke kolom heeft een WIP-limiet: het grootste aantal items in die kolom. Boven de limiet toont het bord een melding.
- Een team zonder tester laat een tweede ontwikkelaar toetsen. De tester is dus niet in elk team nodig.

## Proces 2: een release uitbrengen

Elke 2 weken brengt het team een release uit.

- De productowner maakt de release en kiest de items die op Klaar staan.
- De productowner kiest de mergemethode: squash merge, merge commit of rebase.
- Squash merge past bij een kleine fix met rommelige commits. Een merge commit past bij een feature waarvan elke commit een stap toont. Rebase past bij een korte branch als het team een rechte historie wil.
- De productowner publiceert de release. Planbord maakt de releasenotities uit de titels van de items.
- De ontwikkelaar lost conflicten op als de merge faalt. De tester heeft geen taak in dit proces.

## Rollen

- Productowner: beheert de Backlog en de releases. Nodig in beide processen.
- Ontwikkelaar: bouwt de items en koppelt branches.
- Tester: toetst de items. Optioneel in proces 1, niet nodig in proces 2.

## Begrippen

- WIP-limiet: het grootste aantal items dat tegelijk in een kolom mag staan. WIP betekent "work in progress".
- Label: een gekleurde streep op een kaart: rood is Fout, blauw is Functie, grijs is Geblokkeerd.
