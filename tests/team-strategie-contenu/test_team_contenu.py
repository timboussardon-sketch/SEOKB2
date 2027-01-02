#!/usr/bin/env python3
"""Team Stratégie Contenu : installation (skill, sept agents, skills dépendants), phases projet/page/étude
chargées par etat.py, ordre et accords, méthode des études en douze phases, reprise des études ouvertes avant elle,
compteur de mots, portabilité des fichiers ajoutés."""
import json, re, subprocess, sys, tempfile, unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
AGENTS = ('contenu-autorite', 'contenu-base-publique', 'contenu-directories', 'contenu-etudes',
          'contenu-mot-cle', 'contenu-qualite', 'contenu-redaction')
DEPENDANCES = ('strategie-autorite', 'geo-research', 'directory-data', 'strategie-mot-cle', 'seo-base-publique',
               'seo-page-etude-originale', 'seo-faq-query', 'seo-structure-hn-v2', 'seo-workflow-article',
               'seo-brief-contenu', 'reecriture-francais', 'redaction-anti-ia', 'juge-contenu', 'ton-de-voix',
               'redaction-guide', 'geo-citations', 'team-strategie')
PHASES_ETUDE = ('protocole', 'collecte', 'resultats', 'brief', 'hn', 'data', 'faq', 'redaction', 'controle')
# Titres enregistrés dans l'état des études ouvertes avant la 2.20.0.
TITRES_AVANT_2_20 = {
    'protocole': 'Protocole (geo-research §4) et coût',
    'collecte': 'Collecte, données brutes conservées, provenance',
    'resultats': 'Analyse par scripts reproductibles, chiffres vérifiés',
    'hn': 'Structure Hn (12 blocs de geo-research §6)',
    'redaction': 'Rédaction (seo-page-etude-originale), réécriture, anti-IA, slop',
    'controle': 'Contrôle final : chiffres refaits depuis les scripts, juge-contenu'}


def lance(script, *args, ok=True):
    r = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(script), *map(str, args)], capture_output=True, text=True)
    if ok and r.returncode:
        raise AssertionError(r.stdout + r.stderr)
    return r


class Installe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.coffre = Path(cls.tmp.name) / 'coffre'
        lance(RACINE / 'scripts' / 'install.py', '--target', cls.coffre)
        cls.etat = cls.coffre / '.seokb' / 'runtime' / 'teams' / 'etat.py'
        cls.skill = cls.coffre / '.claude' / 'skills' / 'team-strategie-contenu'

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def init(self, team, nom):
        dossier = self.coffre / 'wiki' / 'contenu' / nom
        lance(self.etat, 'init', team, dossier, '--nom', nom, '--site', 'exemple.test')
        return dossier

    def phases(self, dossier):
        return json.loads((dossier / '.team' / 'etat.json').read_text(encoding='utf-8'))['phases']

    def livre(self, dossier, pid, valide=True):
        f = dossier / f'{pid}.md'
        f.write_text(pid, encoding='utf-8')
        lance(self.etat, 'demarre', dossier, pid)
        lance(self.etat, 'livre', dossier, pid, f)
        if valide:
            lance(self.etat, 'valide', dossier, pid, '--message', f'ok pour {pid}')

    def test_skill_agents_et_dependances_installes(self):
        for f in ('SKILL.md', 'phases.json', 'phases-page.json', 'phases-etude.json', 'scripts/compteur.py',
                  'references/page-trust.md', 'references/page-reference.md', 'references/directories-data.md',
                  'references/guides-100k.md', 'references/big-faq.md', 'references/help-doc.md'):
            self.assertTrue((self.skill / f).is_file(), f)
        installes = {p.stem for p in (self.coffre / '.claude' / 'agents').glob('contenu-*.md')}
        self.assertEqual(installes, set(AGENTS))
        for nom in DEPENDANCES:
            self.assertTrue((self.coffre / '.claude' / 'skills' / nom / 'SKILL.md').is_file(), nom)
        self.assertTrue((self.coffre / '.claude/skills/redaction-anti-ia/slop.mjs').is_file())
        self.assertTrue((self.coffre / '.claude/skills/strategie-mot-cle/scripts/workflow.py').is_file())

    def test_roles_des_phases_sont_des_agents_installes(self):
        roles = set()
        for nom in ('phases.json', 'phases-page.json', 'phases-etude.json'):
            roles |= {p['role'] for p in json.loads((self.skill / nom).read_text(encoding='utf-8'))['phases']}
        self.assertEqual(roles - {'pilote'}, set(AGENTS))

    def test_trois_modeles_charges(self):
        attendu = {'contenu': 14, 'contenu-page': 6, 'contenu-etude': 9}
        for team, n in attendu.items():
            dossier = self.init(team, 'modele-' + team)
            self.assertEqual(len(self.phases(dossier)), n, team)
        registre = json.loads((self.coffre / '.seokb' / 'teams' / 'registre.json').read_text(encoding='utf-8'))
        self.assertTrue({'contenu', 'contenu-page', 'contenu-etude'} <= {r['team'] for r in registre})

    def test_vague_apres_cadrage_puis_consolidation(self):
        d = self.init('contenu', 'vague')
        self.assertNotEqual(lance(self.etat, 'demarre', d, 'marque', ok=False).returncode, 0)
        self.livre(d, 'cadrage')
        suite = lance(self.etat, 'suivante', d).stdout
        for pid in ('strategies-mot-cle', 'marque', 'etudes-registre'):
            self.assertIn(f'PRÊTE : {pid}', suite)
        # strategies-mot-cle ne demande pas d'accord de team : ses accords sont par mot-clé
        self.livre(d, 'strategies-mot-cle', valide=False)
        self.livre(d, 'marque')
        r = lance(self.etat, 'pret', d, 'mots-cles-questions', ok=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('etudes-registre', r.stdout + r.stderr)
        self.livre(d, 'etudes-registre', valide=False)
        r = lance(self.etat, 'pret', d, 'mots-cles-questions', ok=False)
        self.assertIn('sans accord enregistré', r.stdout + r.stderr)
        lance(self.etat, 'valide', d, 'etudes-registre', '--message', 'ok pour le registre')
        lance(self.etat, 'pret', d, 'mots-cles-questions')

    def test_page_trust_attend_la_marque_et_la_base_publique(self):
        d = self.init('contenu', 'trust')
        for pid in ('cadrage', 'strategies-mot-cle', 'marque', 'etudes-registre', 'mots-cles-questions', 'base-publique'):
            self.livre(d, pid, valide=pid != 'strategies-mot-cle')
        lance(self.etat, 'pret', d, 'page-trust')
        lance(self.etat, 'corrige', d, 'marque', '--message', 'ajoute le profil professionnel')
        self.assertNotEqual(lance(self.etat, 'pret', d, 'page-trust', ok=False).returncode, 0)
        statuts = {p['id']: p['statut'] for p in self.phases(d)}
        self.assertEqual(statuts['mots-cles-questions'], 'a-revoir')

    def test_etude_collecte_attend_l_accord_sur_le_protocole(self):
        d = self.init('contenu-etude', 'etude-delais')
        self.livre(d, 'protocole', valide=False)
        r = lance(self.etat, 'pret', d, 'collecte', ok=False)
        self.assertNotEqual(r.returncode, 0)
        lance(self.etat, 'valide', d, 'protocole', '--message', 'go, 40 € max')
        self.assertIn('go, 40 € max', lance(self.etat, 'pret', d, 'collecte').stdout)

    def test_etudes_ouvertes_avant_la_methode_reprises_sans_changement(self):
        """Trois stades : avant les résultats, résultats validés sans relecture critique, étude contrôlée."""
        for nom, faites in (('avant-resultats', 1), ('sans-relecture', 3), ('controlee', 9)):
            d = self.init('contenu-etude', 'ancienne-' + nom)
            etat = d / '.team' / 'etat.json'
            contenu = json.loads(etat.read_text(encoding='utf-8'))
            for p in contenu['phases']:
                p['titre'] = TITRES_AVANT_2_20.get(p['id'], p['titre'])
            etat.write_text(json.dumps(contenu, ensure_ascii=False, indent=2), encoding='utf-8')
            for pid in PHASES_ETUDE[:faites]:
                self.livre(d, pid)
            avant = {f.relative_to(d): f.read_bytes() for f in d.rglob('*') if f.is_file()}
            lance(RACINE / 'scripts' / 'install.py', '--target', self.coffre)
            self.assertEqual(avant, {f.relative_to(d): f.read_bytes() for f in d.rglob('*') if f.is_file()}, nom)
            self.assertIn(TITRES_AVANT_2_20['protocole'], lance(self.etat, 'status', d).stdout, nom)
            suite = lance(self.etat, 'suivante', d).stdout
            if faites == 9:
                self.assertIn('Toutes les phases sont terminées', suite)
                continue
            self.assertIn(f'PRÊTE : {PHASES_ETUDE[faites]}', suite)
            self.livre(d, PHASES_ETUDE[faites])

    def test_resultats_rouverts_apres_une_relecture_ajoutee(self):
        d = self.init('contenu-etude', 'relecture-ajoutee')
        for pid in PHASES_ETUDE[:5]:
            self.livre(d, pid)
        lance(self.etat, 'corrige', d, 'resultats', '--message', 'la relecture critique change le taux principal')
        statuts = {p['id']: p['statut'] for p in self.phases(d)}
        self.assertEqual([statuts[p] for p in PHASES_ETUDE[:5]], ['valide', 'valide', 'corriger', 'a-revoir', 'a-revoir'])

    def test_copie_figee_du_protocole_verifiable(self):
        """La commande donnée à contenu-qualite : une modification de protocole.md passe, celle de la copie figée se voit."""
        agent = (self.coffre / '.claude/agents/contenu-qualite.md').read_text(encoding='utf-8')
        code = re.search(r'`python -B -X utf8 -c "([^"]+)" <dossier-étude>`', agent)[1]
        d = self.init('contenu-etude', 'protocole-fige')
        for nom in ('protocole.md', 'protocole-v1.md'):
            (d / nom).write_text('question, échantillon, analyses', encoding='utf-8')
        lance(self.etat, 'demarre', d, 'protocole')
        lance(self.etat, 'livre', d, 'protocole', d / 'protocole-v1.md')
        lance(self.etat, 'valide', d, 'protocole', '--message', 'ok pour le protocole')

        def intacte():
            r = subprocess.run([sys.executable, '-X', 'utf8', '-B', '-c', code, str(d)], cwd=self.coffre, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.strip()
        (d / 'protocole.md').write_text('question, échantillon, analyses\nmodifié, avec sa raison', encoding='utf-8')
        self.assertEqual(intacte(), 'True')
        (d / 'protocole-v1.md').write_text('autre question', encoding='utf-8')
        self.assertEqual(intacte(), 'False')

    def test_compteur_ne_compte_que_les_pages_controlees(self):
        projet = self.coffre / 'wiki' / 'contenu' / 'team-compteur'
        a, b = projet / 'pages' / 'guide-a', projet / 'pages' / 'guide-b'
        for page in (a, b):
            lance(self.etat, 'init', 'contenu-page', page, '--nom', page.name)
            (page / '05-page.md').write_text('---\ntitle: x\n---\nun deux trois quatre cinq', encoding='utf-8')
        for pid in ('brief', 'hn', 'data', 'faq', 'redaction', 'controle'):
            self.livre(a, pid)
        sortie = lance(self.skill / 'scripts' / 'compteur.py', projet).stdout
        self.assertIn('Contrôlés : 5 mots sur 100000', sortie)
        self.assertIn('En cours, non comptés : 5 mots', sortie)


class MethodeEtude(unittest.TestCase):
    """La méthode en douze phases, son raccord aux neuf phases d'état et le responsable de chaque fichier."""
    SKILL = RACINE / 'distribution/skills/seo-page-etude-originale/SKILL.md'
    PHASES = RACINE / 'distribution/skills/team-strategie-contenu/phases-etude.json'

    def test_douze_phases_et_controle_final(self):
        texte = self.SKILL.read_text(encoding='utf-8')
        self.assertEqual([int(n) for n in re.findall(r'^## PHASE (\d+) — ', texte, flags=re.M)], list(range(1, 13)))
        self.assertLess(texte.index('## PHASE 12 — '), texte.index('## CONTRÔLE FINAL OBLIGATOIRE'))
        self.assertIn('Exécute les étapes réalisables de la phase en cours.', texte)

    def test_neuf_identifiants_dans_le_meme_ordre(self):
        phases = json.loads(self.PHASES.read_text(encoding='utf-8'))['phases']
        self.assertEqual(tuple(p['id'] for p in phases), PHASES_ETUDE)
        self.assertEqual([p['depend'] for p in phases], [[]] + [[p] for p in PHASES_ETUDE[:-1]])
        self.assertTrue(all(p['validation'] for p in phases))

    def test_chaque_fichier_attendu_a_un_responsable(self):
        vues = []
        lignes = re.findall(r'^\| [^|]+ \| ([^|]+) \| `(contenu-[a-z]+)` \| ([^|]+) \|$', self.SKILL.read_text(encoding='utf-8'), flags=re.M)
        self.assertEqual(len(lignes), 5)
        for ids, agent, fichiers in lignes:
            vues += ids.split(', ')
            fiche = (RACINE / 'distribution/agents' / f'{agent}.md').read_text(encoding='utf-8')
            for nom in re.findall(r'`([^`]+)`', fichiers):
                self.assertIn(nom, fiche, agent)
        self.assertEqual(tuple(vues), PHASES_ETUDE)

    def test_skills_et_agents_cites_sont_distribues(self):
        connus = {p.name for p in (RACINE / 'distribution/skills').iterdir()} | {p.stem for p in (RACINE / 'distribution/agents').glob('*.md')}
        cites = set(re.findall(r'`([a-z]+(?:-[a-z0-9]+)+)`', self.SKILL.read_text(encoding='utf-8')))
        self.assertIn('geo-research', cites)
        self.assertEqual(cites - connus, set())

    def test_aucune_trace_personnelle(self):
        motif = re.compile(r'\bTim\b|[Oo]rganikk|[Ff]usionn|BigQuery|\b\d{2}/\d{2}/20\d\d\b|20\d\d-\d{2}-\d{2}')
        for f in (self.SKILL, self.PHASES):
            self.assertEqual(motif.findall(f.read_text(encoding='utf-8')), [], f.name)


class Portabilite(unittest.TestCase):
    """Aucun chemin ni outil du poste de l’auteur dans ce que la Team Stratégie Contenu installe."""
    MOTIFS = ('/Users/', '~/Code', '~/.claude', 'seo-kb', 'organikk-next', '$HOME', 'launchd',
              'verificateur-livrable', 'ton-de-voix-tim', 'team-site', 'preuves-feedback', '_teams/etat.py')

    def test_aucun_motif_du_poste(self):
        dossiers = [RACINE / 'distribution/skills' / n for n in ('team-strategie-contenu', 'strategie-autorite', 'geo-research', 'directory-data',
                                                              'seo-page-etude-originale')]
        fichiers = [f for d in dossiers for f in d.rglob('*') if f.is_file()]
        fichiers += [RACINE / 'distribution/agents' / f'{a}.md' for a in AGENTS]
        fautes = []
        for f in fichiers:
            texte = f.read_text(encoding='utf-8')
            fautes += [f'{f.relative_to(RACINE)} : {m}' for m in self.MOTIFS if m in texte]
        self.assertEqual(fautes, [])

    def test_agents_sans_lien_symbolique_et_avec_frontmatter(self):
        for a in AGENTS:
            f = RACINE / 'distribution/agents' / f'{a}.md'
            self.assertFalse(f.is_symlink(), a)
            self.assertTrue(f.read_text(encoding='utf-8').startswith(f'---\nname: {a}\n'), a)


if __name__ == '__main__':
    unittest.main()
