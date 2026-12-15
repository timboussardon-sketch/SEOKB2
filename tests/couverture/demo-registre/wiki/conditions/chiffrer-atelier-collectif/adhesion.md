---
type: condition
id: adhesion
coffre: exemple-fictif
action: chiffrer-atelier-collectif
synonymes: [inscription à l'atelier, coût total du premier atelier]
enjeu: coût total
statut: valide
depuis: 2026-01-01
revoir_le: 2036-12-31
valide_par: exemple
quand: {adherent: non}
source_fichier: docs/inscription.md
source_sha256: bc3d37c3f91d42bb14652b25a37b47e06fc95c28ae17863f5d41cadb69c78708
---

# Adhésion annuelle obligatoire pour un nouvel élève

## Condition

Un nouvel élève paie une adhésion annuelle de 12 unités, facturée à part de l'atelier.

## Conséquence pour le lecteur

Le lecteur qui retient 35 unités sous-estime son premier atelier de 12 unités.

## Périmètre et exceptions

Ne concerne pas les personnes déjà adhérentes.

## Preuve

> L'inscription nécessite une adhésion annuelle de 12 unités, payée séparément.

## Contenus qui en dépendent

- articles/premier-atelier
