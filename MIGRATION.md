## 2.17.0

Arrêter le dashboard ouvert avant la mise à jour. Exécuter `python3 .seokb/runtime/update.py`, puis `python3 .seokb/runtime/doctor.py`. Relancer `python3 -X utf8 .seokb/runtime/dashboard.py --ouvrir` depuis le coffre. Si l’ancien dashboard est resté ouvert, la commande le signale et s’arrête. Les fiches des sites, les relevés `suivi.json`, le journal des actions et leurs adresses restent en place. Au premier démarrage, le dashboard cherche le logo de chaque site. Sans connexion, il s’ouvre avec le carré bleu.

Refaire une sauvegarde du coffre après la mise à jour. Les archives plus anciennes se restaurent encore, mais elles ne contiennent ni le suivi, ni le registre des équipes, ni le choix éditorial. La nouvelle archive contient ces données sans chiffrement. Pour restaurer, suivre le skill `sauvegarde-coffre` depuis une copie neuve du dépôt.

## 2.14.0

Fermer le serveur précédent. Exécuter `python3 .seokb/runtime/update.py`, puis `python3 .seokb/runtime/doctor.py`. Relancer `python3 .seokb/runtime/dashboard.py --ouvrir` depuis le coffre. Les dossiers de mission restent en place. La nouvelle interface conserve les notes via Notes du coffre. Le registre et le journal dans `.seokb/suivi/` restent hors du manifeste de mise à jour.

# Migration SEOKB2

Suivre [INSTALLATION.md](INSTALLATION.md). Le document antérieur concernait le coffre personnel et reste dans archives/MIGRATION-historique.md.

## Passage à 2.10.0

Les projets existants conservent leurs phases, leurs identifiants, leurs accords et leurs chemins. Les nouveaux projets du workflow 4 comportent une étape sémantique après la sélection business. Un ancien dossier sans ce champ garde son ordre historique. Ne pas réinitialiser un projet pour lui ajouter les analyses. Utiliser la commande indépendante si nécessaire. Vérifier les dépendances facultatives selon INSTALLATION.md.
