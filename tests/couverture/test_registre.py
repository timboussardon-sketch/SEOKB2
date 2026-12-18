"""Registre en fiches Markdown, phases du contrôle, inventaire de dossiers et manifeste d'index.
Chaque test travaille sur une copie temporaire du coffre fictif demo-registre."""
import contextlib, datetime as dt, io, json, os, shutil, subprocess, tempfile, unittest
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parents[2] / "distribution/skills/team-redaction/scripts/couverture"
sys.path.insert(0, str(SCRIPTS))

import couverture
from couverture import charger, charger_registre, code_sortie, verifier
from sources import analyse, ecrire_manifeste, status

ROOT = Path(__file__).resolve().parent
JOUR = dt.date(2026, 12, 14)


class Registre(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.coffre = Path(temp.name).resolve() / 'coffre'
        shutil.copytree(ROOT / 'demo-registre', self.coffre)
        self.article = self.coffre / 'articles/premier-atelier'
        self.mission = charger(self.article / 'couverture.json')
        self.fiches = self.coffre / 'wiki/conditions/chiffrer-atelier-collectif'

    def controle(self, phase='texte', jour=JOUR):
        res = verifier(charger_registre(self.coffre), self.mission, self.article, jour, phase, self.coffre)
        return {e['id']: e['statut'] for e in res}, code_sortie(res)

    def remplacer(self, fiche, avant, apres):
        path = self.fiches / fiche
        text = path.read_text(encoding='utf-8')
        self.assertIn(avant, text)
        path.write_text(text.replace(avant, apres), encoding='utf-8')

    def commande(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = couverture.main([str(x) for x in argv])
        return code, out.getvalue()

    def test_nom_du_coffre_passe_en_point(self):
        shutil.rmtree(self.coffre / 'wiki/conditions')
        ici = os.getcwd()
        self.addCleanup(os.chdir, ici)
        os.chdir(self.coffre)
        code, sortie = self.commande('conditions', '.', '--action', 'chiffrer-atelier-collectif', '--date', '2026-12-14')
        self.assertIn('coffre coffre ·', sortie)

    def test_fiches_lues(self):
        reg = charger_registre(self.coffre)
        self.assertEqual(reg['coffre'], 'exemple-fictif')
        self.assertEqual({r['id']: r['quand'] for r in reg['regles']}, {'prix': {}, 'adhesion': {'adherent': 'non'}})
        self.assertIn('12 unités', reg['regles'][0]['source']['passage'])

    def test_traces_presentes(self):
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'TRACE_PRESENTE'}, 0))

    def test_phase_data_sans_texte(self):
        (self.article / '05-page.md').unlink()
        self.assertEqual(self.controle('data')[1], 0)
        with self.assertRaises(ValueError):
            self.controle('texte')

    def test_omission_dans_les_donnees(self):
        (self.article / '03-data.md').write_text('35 unités par atelier collectif.\n', encoding='utf-8')
        statuts, code = self.controle('data')
        self.assertEqual((statuts['adhesion'], code), ('TRACE_MANQUANTE', 1))

    def test_omission_dans_le_texte_seul(self):
        (self.article / '05-page.md').write_text('La séance coûte 35 unités.\n', encoding='utf-8')
        self.assertEqual(self.controle('data')[1], 0)
        statuts, code = self.controle('texte')
        self.assertEqual((statuts['adhesion'], code), ('TRACE_MANQUANTE', 1))

    def test_condition_non_declaree_par_la_redaction(self):
        del self.mission['preuves']['adhesion']
        self.assertEqual(self.controle()[0]['adhesion'], 'TRACE_MANQUANTE')

    def test_ecartee_sans_puis_avec_accord(self):
        self.mission['preuves']['adhesion'] = {'ecartee': 'page réservée aux adhérents'}
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'ECARTEE'}, 2))
        self.mission['preuves']['adhesion']['accord'] = 'vérificateur, 14/12/2026'
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'ECARTEE_VALIDEE'}, 0))

    def test_profil_hors_perimetre(self):
        self.mission['profil']['adherent'] = 'oui'
        del self.mission['preuves']['adhesion']
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'HORS_PERIMETRE'}, 0))

    def test_profil_inconnu(self):
        self.mission['profil'].clear()
        self.assertEqual(self.controle()[0]['adhesion'], 'A_INSTRUIRE')

    def test_condition_proposee_non_validee(self):
        self.remplacer('adhesion.md', 'statut: valide', 'statut: propose')
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'A_INSTRUIRE'}, 2))

    def test_condition_remplacee_ignoree(self):
        self.remplacer('adhesion.md', 'statut: valide', 'statut: remplace')
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE'}, 0))

    def test_revision_depassee(self):
        self.assertEqual(set(self.controle(jour=dt.date(2037, 1, 1))[0].values()), {'A_INSTRUIRE'})

    def test_source_modifiee_depuis_la_validation(self):
        (self.coffre / 'docs/inscription.md').write_text('Adhésion de 15 unités.\n', encoding='utf-8')
        self.assertEqual(self.controle()[0]['adhesion'], 'A_INSTRUIRE')
        self.assertEqual(self.commande('registre', self.coffre, '--date', '2026-12-14')[0], 1)

    def test_source_qui_cite_son_texte_en_blockquote(self):
        # Une décision ou un article de loi déposé en citation : le passage chevauche deux lignes « > ».
        source = self.coffre / 'docs/inscription.md'
        source.write_text("# Inscription\n\n> L'inscription nécessite une adhésion annuelle\n> de 12 unités, payée séparément.\n",
                          encoding='utf-8')
        ancienne = 'bc3d37c3f91d42bb14652b25a37b47e06fc95c28ae17863f5d41cadb69c78708'
        self.remplacer('adhesion.md', ancienne, couverture.empreinte(source.read_text(encoding='utf-8')))
        self.assertEqual(self.controle()[0]['adhesion'], 'TRACE_PRESENTE')

    def test_passage_absent_de_la_source(self):
        self.remplacer('adhesion.md', '> L\'inscription nécessite une adhésion annuelle de 12 unités',
                       '> L\'inscription nécessite une adhésion annuelle de 20 unités')
        self.assertEqual(self.controle()[0]['adhesion'], 'A_INSTRUIRE')

    def test_action_sans_regle(self):
        self.mission['actions'].append('demander-un-remboursement')
        statuts, code = self.controle()
        self.assertEqual((statuts['demander-un-remboursement'], code), ('A_INSTRUIRE', 2))

    def test_espaces_insecables_et_apostrophes(self):
        page = self.article / '05-page.md'
        page.write_text(page.read_text(encoding='utf-8').replace('35 unités', '35 unités')
                        .replace("l'adhésion", 'l’adhésion').replace('12 unités', '12 unités'), encoding='utf-8')
        self.assertEqual(self.controle()[1], 0)

    def test_extrait_inexact(self):
        self.mission['preuves']['prix']['texte'] = 'La séance coûte 45 unités'
        self.assertEqual(self.controle()[0]['prix'], 'TRACE_MANQUANTE')

    def test_autre_coffre(self):
        self.mission['coffre'] = 'autre-client'
        with self.assertRaises(ValueError):
            self.controle()

    def test_registre_melangeant_deux_coffres(self):
        self.remplacer('prix.md', 'coffre: exemple-fictif', 'coffre: autre-client')
        with self.assertRaises(ValueError):
            charger_registre(self.coffre)

    def test_identifiant_duplique(self):
        self.remplacer('prix.md', 'id: prix', 'id: adhesion')
        with self.assertRaises(ValueError):
            charger_registre(self.coffre)

    def test_frontmatter_sur_plusieurs_lignes_refuse(self):
        self.remplacer('prix.md', "synonymes: [prix de l'atelier, tarif d'une séance, combien coûte l'atelier]",
                       'synonymes:\n  - prix')
        with self.assertRaises(ValueError):
            charger_registre(self.coffre)

    def test_commentaires_et_apostrophes_du_frontmatter(self):
        self.remplacer('adhesion.md', 'statut: valide', 'statut: valide   # propose | valide | a-revoir | remplace')
        self.remplacer('adhesion.md', 'quand: {adherent: non}', 'quand: {adherent: non}  # profil du lecteur')
        reg = {r['id']: r for r in charger_registre(self.coffre)['regles']}
        self.assertEqual((reg['adhesion']['statut'], reg['adhesion']['quand']), ('valide', {'adherent': 'non'}))
        self.assertIn("prix de l'atelier", reg['prix']['synonymes'])
        self.assertEqual(self.controle()[1], 0)

    def test_modele_de_fiche_lisible(self):
        fiche = couverture.lire_fiche(SCRIPTS / 'modele-condition.md', 'modele-condition.md')
        self.assertEqual((fiche['id'], fiche['statut'], fiche['quand']), ('<action>-<point>', 'propose', {}))
        self.assertTrue(fiche['source']['passage'].startswith('Passage exact'))

    def test_note_ordinaire_ignoree(self):
        (self.fiches / 'README.md').write_text('---\ntype: navigation\n---\n# Notes\n', encoding='utf-8')
        (self.fiches / 'libre.md').write_text('Sans frontmatter.\n', encoding='utf-8')
        self.assertEqual(len(charger_registre(self.coffre)['regles']), 2)

    def test_pas_d_auto_preuve(self):
        self.remplacer('prix.md', 'source_fichier: docs/offre.md', 'source_fichier: 05-page.md')
        with self.assertRaises(ValueError):
            self.controle()

    def test_commande_conditions(self):
        code, sortie = self.commande('conditions', self.coffre, '--action', 'chiffrer-atelier-collectif',
                                     '--profil', 'adherent=non', '--date', '2026-12-14')
        self.assertEqual(code, 0)
        self.assertIn('adhesion · APPLICABLE', sortie)
        self.assertIn('Le lecteur qui retient 35 unités', sortie)
        code, sortie = self.commande('conditions', self.coffre, '--action', 'resilier', '--date', '2026-12-14')
        self.assertEqual(code, 2)
        self.assertIn('Recherche indépendante obligatoire', sortie)

    def test_commande_actions_et_registre(self):
        code, sortie = self.commande('actions', self.coffre)
        self.assertEqual(code, 0)
        self.assertIn("coût total du premier atelier", sortie)
        self.assertEqual(self.commande('registre', self.coffre, '--date', '2026-12-14')[0], 0)
        self.assertEqual(self.commande('registre', self.coffre, '--date', '2037-02-01')[0], 2)

    def test_commande_controle_et_format_du_pilote(self):
        code, sortie = self.commande('controle', self.article, '--date', '2026-12-14')
        self.assertEqual((code, json.loads(sortie)['verdict']), (0, 'traces présentes, sens à contrôler'))
        code, sortie = self.commande(ROOT / 'demo', '--date', '2026-12-14')
        self.assertEqual(code, 0)

    def test_coffre_sans_registre(self):
        # Adapté le 14/12/2026 : les conditions déclarées par l'article sont contrôlées même sans registre.
        # Avant, seul l'avis « action sans règle » sortait et une condition perdue en route passait inaperçue.
        shutil.rmtree(self.coffre / 'wiki/conditions')
        statuts, code = self.controle()
        self.assertEqual((statuts, code), ({'chiffrer-atelier-collectif': 'A_INSTRUIRE',
                                            'prix': 'A_INSTRUIRE', 'adhesion': 'A_INSTRUIRE'}, 2))
        self.assertEqual(self.commande('actions', self.coffre)[0], 2)

    def test_coffre_sans_registre_condition_trouvee_puis_perdue(self):
        # Le cas du rejeu à l'aveugle du 14/12/2026 : la recherche par action trouve la condition, aucun
        # registre ne la connaît, puis elle disparaît des données. Le contrôle doit le voir.
        shutil.rmtree(self.coffre / 'wiki/conditions')
        (self.article / '03-data.md').write_text('35 unités par atelier collectif.\n', encoding='utf-8')
        statuts, code = self.controle('data')
        self.assertEqual((statuts['adhesion'], code), ('TRACE_MANQUANTE', 1))

    def _raisons(self, phase='texte'):
        res = verifier(charger_registre(self.coffre), self.mission, self.article, JOUR, phase, self.coffre)
        return {e['id']: (e['statut'], e['raison']) for e in res}

    def test_condition_proposee_sans_trace(self):
        self.remplacer('adhesion.md', 'statut: valide', 'statut: propose')
        del self.mission['preuves']['adhesion']
        statut, raison = self._raisons()['adhesion']
        self.assertEqual(statut, 'TRACE_MANQUANTE')
        self.assertIn('proposée', raison)
        self.assertEqual(self.controle()[1], 1)

    def test_condition_proposee_ecartee_reste_a_instruire(self):
        self.remplacer('adhesion.md', 'statut: valide', 'statut: propose')
        self.mission['preuves']['adhesion'] = {'ecartee': 'non établie pour ce public'}
        statut, raison = self._raisons()['adhesion']
        self.assertEqual(statut, 'A_INSTRUIRE')
        self.assertIn('écartée : non établie pour ce public', raison)

    def test_profil_inconnu_sans_trace(self):
        self.mission['profil'].clear()
        del self.mission['preuves']['adhesion']
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'TRACE_MANQUANTE'}, 1))

    def test_condition_propre_a_l_article(self):
        self.mission['preuves']['facture'] = {'data': 'facturées à part', 'texte': 'prévoyez 47 unités au total'}
        statut, raison = self._raisons()['facture']
        self.assertEqual(statut, 'A_INSTRUIRE')
        self.assertIn('absente du registre', raison)
        (self.article / '05-page.md').write_text('La séance coûte 35 unités et '
                                                 "l'adhésion annuelle obligatoire coûte 12 unités.\n", encoding='utf-8')
        self.assertEqual(self.controle(), ({'prix': 'TRACE_PRESENTE', 'adhesion': 'TRACE_PRESENTE',
                                            'facture': 'TRACE_MANQUANTE'}, 1))


class Versions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.p = Path(temp.name).resolve()
        (self.p / 'wiki').mkdir()
        (self.p / 'wiki/a.md').write_text('fiche a', encoding='utf-8')
        (self.p / 'wiki/b.md').write_text('fiche b', encoding='utf-8')
        (self.p / 'hors.md').write_text('hors périmètre', encoding='utf-8')

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull)
        return subprocess.check_output(['git', '-C', str(self.p), '-c', 'user.name=Pilote',
                                        '-c', 'user.email=test@example.invalid', *args], env=env).decode().strip()

    def test_inventaire_de_dossier_face_a_la_reference(self):
        self.git('init', '-q', '-b', 'base')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')
        # La référence publie une nouvelle version de a.md et une fiche c.md.
        (self.p / 'wiki/a.md').write_text('fiche a publiée', encoding='utf-8')
        (self.p / 'wiki/c.md').write_text('fiche c', encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-qm', 'publication')
        self.git('branch', 'publie')
        self.git('reset', '-q', '--hard', 'HEAD~1')
        (self.p / 'wiki/d.md').write_text('brouillon local', encoding='utf-8')
        (self.p / 'hors.md').write_text('changement sans rapport', encoding='utf-8')
        avant = self.git('status', '--porcelain', '-uall')
        d = analyse(self.p, [], 'publie', dossiers=['wiki'])
        self.assertEqual(status(d), 1)
        self.assertEqual(d['git']['etat'], 'en retard')
        self.assertEqual(d['git']['detail'], {'differents': ['wiki/a.md'], 'absents_de_la_reference': ['wiki/d.md'],
                                              'absents_localement': ['wiki/c.md']})
        self.assertEqual(d['git']['changements_non_committes'], 2)
        self.assertEqual(d['git']['a_lire_dans_la_reference'], ['wiki/a.md', 'wiki/c.md'])
        self.assertEqual(d['git']['versions_locales'], ['wiki/d.md'])
        self.assertEqual(len(d['lecture']), 4)  # état, fraîcheur, à lire, versions locales
        self.assertEqual(self.git('status', '--porcelain', '-uall'), avant)
        ref = self.git('rev-parse', 'publie')
        self.git('reset', '-q', '--hard', 'publie')
        (self.p / 'wiki/d.md').unlink()
        self.assertEqual(status(analyse(self.p, [], 'publie', ref, dossiers=['wiki'])), 0)

    def depot(self):
        self.git('init', '-q', '-b', 'base')
        self.git('add', '.')
        self.git('commit', '-qm', 'base')
        self.git('branch', 'publie')

    def test_copie_en_avance_sans_risque(self):
        # Cas courant : des commits et un brouillon locaux, la référence n'a pas bougé.
        self.depot()
        (self.p / 'wiki/a.md').write_text('fiche a enrichie ici', encoding='utf-8')
        self.git('commit', '-qam', 'travail local')
        (self.p / 'wiki/b.md').write_text('fiche b en cours', encoding='utf-8')
        (self.p / 'wiki/nouvelle.md').write_text('brouillon', encoding='utf-8')
        d = analyse(self.p, [], 'publie', self.git('rev-parse', 'publie'), dossiers=['wiki'])
        self.assertEqual(d['git']['etat'], 'en avance')
        self.assertEqual(status(d), 0)
        self.assertEqual(sorted(d['git']['versions_locales']), ['wiki/a.md', 'wiki/b.md', 'wiki/nouvelle.md'])
        self.assertEqual(d['git']['a_lire_dans_la_reference'], [])
        self.assertNotIn('version de référence', ' '.join(d['lecture']))

    def test_copie_divergente_seuls_les_fichiers_publies_bloquent(self):
        self.depot()
        # La référence publie une nouvelle version de a.md et retire b.md.
        self.git('checkout', '-q', 'publie')
        (self.p / 'wiki/a.md').write_text('fiche a publiée avec une condition', encoding='utf-8')
        (self.p / 'wiki/b.md').unlink()
        self.git('commit', '-qam', 'publication')
        self.git('checkout', '-q', 'base')
        # Ici : un commit local sur un autre fichier, et un brouillon de a.md.
        (self.p / 'wiki/local.md').write_text('note locale', encoding='utf-8')
        self.git('add', '.')
        self.git('commit', '-qm', 'travail local')
        (self.p / 'wiki/a.md').write_text('fiche a retouchée ici', encoding='utf-8')
        d = analyse(self.p, [], 'publie', dossiers=['wiki'])
        self.assertEqual(d['git']['etat'], 'divergent')
        self.assertEqual(status(d), 1)
        self.assertEqual(d['git']['a_lire_dans_la_reference'], ['wiki/a.md'])
        self.assertEqual(d['git']['retires_de_la_reference'], ['wiki/b.md'])
        self.assertEqual(d['git']['versions_locales'], ['wiki/local.md'])
        # Le même dépôt, limité à la note locale : rien à lire ailleurs.
        self.assertEqual(status(analyse(self.p, ['wiki/local.md'], 'publie', self.git('rev-parse', 'publie'))), 0)

    def test_reference_distante_fraiche_ou_non(self):
        # Sans --attendu, une référence distante vaut si un fetch date de moins de 24 h.
        self.depot()
        ailleurs = tempfile.TemporaryDirectory()
        self.addCleanup(ailleurs.cleanup)
        distant = Path(ailleurs.name).resolve() / 'distant.git'
        self.git('clone', '-q', '--bare', str(self.p), str(distant))
        self.git('remote', 'add', 'origin', str(distant))
        self.git('fetch', '-q', 'origin')
        d = analyse(self.p, [], 'origin/base', dossiers=['wiki'])
        self.assertTrue(d['git']['reference_rafraichie'])
        self.assertEqual(status(d), 0)
        trace = self.p / '.git/FETCH_HEAD'
        ancien = trace.stat().st_mtime - 3 * 86400
        os.utime(trace, (ancien, ancien))
        d = analyse(self.p, [], 'origin/base', dossiers=['wiki'])
        self.assertFalse(d['git']['reference_rafraichie'])
        self.assertEqual(status(d), 2)
        self.assertIn('git fetch', ' '.join(d['lecture']))
        # Copie liée (worktree) : le fetch du dépôt principal atteste aussi la référence.
        self.git('fetch', '-q', 'origin')
        lie = Path(ailleurs.name).resolve() / 'copie-liee'
        self.git('worktree', 'add', '-q', '--detach', str(lie), 'origin/base')
        d = analyse(lie, [], 'origin/base', dossiers=['wiki'])
        self.assertTrue(d['git']['reference_rafraichie'])
        self.assertEqual(status(d), 0)
        # Une branche locale ne dit rien de la version publiée : contrôle incomplet sans --attendu.
        self.assertEqual(status(analyse(self.p, [], 'publie', dossiers=['wiki'])), 2)

    def test_manifeste_limite_aux_sources_texte(self):
        # Une base ou une image posée dans un dossier indexé n'entre pas au manifeste par défaut.
        (self.p / 'wiki/base.sqlite').write_bytes(b'\x00' * 64)
        (self.p / 'wiki/note.txt').write_text('note', encoding='utf-8')
        cible = self.p / '.index/manifeste.json'
        self.assertEqual(ecrire_manifeste(self.p, ['wiki'], cible, 'v1'), 3)
        m = json.loads(cible.read_text(encoding='utf-8'))
        self.assertNotIn('wiki/base.sqlite', json.dumps(m))
        (self.p / 'wiki/base.sqlite').write_bytes(b'\x01' * 64)
        self.assertEqual(status(analyse(self.p, [], manifest=m, compiler='v1', dossiers=['wiki'])), 0)
        self.assertEqual(ecrire_manifeste(self.p, ['wiki'], cible, 'v1', ('.md', '.sqlite')), 3)

    def test_manifeste_d_index(self):
        cible = self.p / '.index/manifeste.json'
        self.assertEqual(ecrire_manifeste(self.p, ['wiki'], cible, 'decoupe-v1'), 2)
        m = json.loads(cible.read_text(encoding='utf-8'))
        self.assertEqual(status(analyse(self.p, [], manifest=m, compiler='decoupe-v1', dossiers=['wiki'])), 0)
        (self.p / 'hors.md').write_text('sans effet sur le périmètre', encoding='utf-8')
        self.assertEqual(status(analyse(self.p, [], manifest=m, compiler='decoupe-v1', dossiers=['wiki'])), 0)
        self.assertEqual(status(analyse(self.p, [], manifest=m, compiler='decoupe-v2', dossiers=['wiki'])), 1)
        (self.p / 'wiki/a.md').write_text('fiche a corrigée', encoding='utf-8')
        (self.p / 'wiki/nouvelle.md').write_text('fiche ajoutée après indexation', encoding='utf-8')
        (self.p / 'wiki/b.md').unlink()
        d = analyse(self.p, [], manifest=m, compiler='decoupe-v1', dossiers=['wiki'])
        self.assertEqual(status(d), 1)
        self.assertEqual(sorted(d['index']['detail']['modifies_ou_nouveaux']), ['wiki/a.md', 'wiki/nouvelle.md'])
        self.assertEqual(d['index']['detail']['disparus'], ['wiki/b.md'])

    def test_perimetre_requis(self):
        with self.assertRaises(ValueError):
            analyse(self.p, [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
