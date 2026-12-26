"""Contrat des consignes de brief, sans modèle ni données privées."""
import unittest
from pathlib import Path

DIST = Path(__file__).resolve().parents[2] / 'distribution'


def skill(name):
    return (DIST / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')


class BriefSources(unittest.TestCase):
    def test_evidence_before_headings(self):
        brief = skill('seo-brief-contenu')
        self.assertLess(brief.index('1 bis. **Reconstituer'), brief.index('4. **Construire'))
        template = brief.split('## Output obligatoire', 1)[1]
        self.assertLess(template.index('## Reconstitution avant le plan'), template.index('## Structure Hn'))
        for field in ('Source, date et passage', 'Limite ou contradiction', 'Manque déterminant'):
            self.assertIn(field, template)

    def test_methods_facts_and_confidentiality(self):
        rule = skill('seo-brief-contenu').split('## Avant le plan', 1)[1].split('## Doctrine', 1)[0]
        for term in ('pratique observée', 'les faits utiles', 'sujet mixte',
                     'sépare les clients', 'suspends le plan', 'À la reprise'):
            self.assertIn(term, rule)

    def test_handoff_and_direct_request(self):
        for name in ('team-redaction', 'seo-workflow-article', 'seo-structure-hn-v2'):
            self.assertIn('« Avant le plan »', skill(name))
        for role in ('mots-cles-brief', 'contenu-redaction'):
            text = (DIST / 'agents' / (role + '.md')).read_text(encoding='utf-8')
            self.assertIn('relevé', text)
            self.assertIn('seo-brief-contenu', text)
