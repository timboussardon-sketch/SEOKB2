---
type: condition
id: <action>-<point>            # stable, en minuscules avec tirets. Ne change plus une fois cité.
coffre: <nom-du-coffre>         # le même dans toutes les fiches du coffre
action: <verbe-objet>           # ce que le lecteur fait ou décide, par ex. former-opposition-contrainte
synonymes: [autre formulation, autre formulation]
enjeu: <coût, délai, éligibilité, pièce, forme, sanction…>
statut: propose                 # propose | valide | a-revoir | remplace
depuis: AAAA-MM-JJ              # date d'effet de la condition
revoir_le: AAAA-MM-JJ           # au-delà, la fiche repasse à instruire
valide_par: <qui a validé, quand>
quand: {}                       # caractéristiques du lecteur qui rendent la condition applicable, par ex. {adherent: non}
source_fichier: <chemin de la source primaire dans le coffre, .md ou .txt>
source_sha256: <couverture.py empreinte <coffre> <chemin>>
source_consultee_le: AAAA-MM-JJ
---

# <La condition en une ligne>

## Condition

Ce que le lecteur doit savoir avant d'agir. Une ou deux phrases, avec le chiffre, le délai ou la pièce.

## Conséquence pour le lecteur

Ce qu'il risque ou paie si la page ne le dit pas. Sans conséquence démontrable, pas de fiche.

## Périmètre et exceptions

Qui est concerné, depuis quand, dans quel pays, quelle offre ou quelle version. Les cas exclus.

## Preuve

> Passage exact de la source primaire, recopié sans retouche. Le script le cherche dans source_fichier.

Lien officiel, date et référence de la source. Une décision de justice illustre un cas : citer aussi le texte.

## Contenus qui en dépendent

- [[page ou article qui explique cette action]]
