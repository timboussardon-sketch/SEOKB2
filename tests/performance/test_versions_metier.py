"""La rotation d'une référence de livraison ne transforme pas tout le portefeuille en modifications."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'distribution/skills/team-performance'/"scripts"))
from analyse import analyse
from decisions import decide

CFG={"domain":"catalogue.test","qualification_days":15}
U="https://catalogue.test/"


def month(m, rows, measurement=None, previous=None, only_url=None):
    last="30" if m.endswith("04") else "31"
    end=f"{m}-{last}"
    raw={"sources":{"cms":{"from":end,"through":end,"rows":rows},
                    "sitemap":{"from":end,"through":end,"rows":[{"url":r["url"]} for r in rows]}}}
    if measurement is not None:
        raw["sources"]["gsc"]={"from":m+"-01","through":end,"rows":[dict(r,date=end) for r in measurement]}
    return analyse(CFG,raw,previous or {},m,end,only_url=only_url)


def doc(name,outer=None,inner=None,**kw):
    r=dict(url=U+name,title=name,status=200,role="offre",content="Descriptif de l’offre.")
    if outer:
        r.update(version=outer,version_kind="html_sha256")
    if inner:
        r.update(content_fingerprint=inner)
    return dict(r,**kw)


class VersionsMetierTest(unittest.TestCase):
    def test_envelope_rollout_first_snapshot_and_real_revision(self):
        names=[str(i) for i in range(84)]
        before=[doc(n,"site-v1","body-"+n) for n in names]
        before.extend([doc("premier"),doc("sans-empreinte","html-a"),doc("reel","html-a","ancien")])
        a=month("2024-04",before)
        after=[doc(n,"site-v2","body-"+n) for n in names]
        after.extend([doc("premier","site-v2","body"),doc("sans-empreinte","html-b"),
                      doc("reel","html-b","nouveau"),doc("arrivee","html-b","body",first_published_at="2024-05-13"),
                      doc("test","html-b","body",test_due="2024-05-19")])
        b=month("2024-05",after,previous=a)
        by_url={p['url']:p for p in b['pages']}
        for n in names:
            self.assertEqual(by_url[U+n]['content_change'],'contenu métier inchangé')
            self.assertEqual(by_url[U+n]['priority_reasons'],[])
        self.assertIn("première",by_url[U+"premier"]["content_change"])
        self.assertNotIn("modification éditoriale établie",by_url[U+"premier"]["priority_reasons"])
        self.assertEqual(by_url[U+"sans-empreinte"]["content_change"],"changement éditorial non déterminé")
        self.assertEqual(by_url[U+"reel"]["priority_reasons"],["modification éditoriale établie"])
        self.assertEqual(by_url[U+"reel"]["history"]["2024-04"]["content_fingerprint"],"ancien")
        self.assertTrue(by_url[U+"reel"]["priority_review_pending"])
        self.assertIn("nouvelle publication business documentée",by_url[U+"arrivee"]["priority_reasons"])
        self.assertIn("test arrivé à échéance",by_url[U+"test"]["priority_reasons"])

    def test_zero_click_offer_relative_to_role_and_absent_data(self):
        rows=[doc(n,"v1","v1",role=role) for n,role in [
            ("a","offre"),("b","offre"),("c","offre"),("absent","offre"),("guide","guide")]]
        metrics=[dict(url=U+n,clicks=c,impressions=i) for n,c,i in [
            ("a",0,800),("b",6,100),("c",0,5),("guide",0,1500)]]
        a=month("2024-05",rows,metrics)
        pieces=[p for p in a["pages"] if p["offer_visibility"]]
        self.assertEqual([p["url"] for p in pieces],[U+"a"])
        self.assertEqual(pieces[0]["offer_visibility"]["role_median"],100)
        self.assertTrue(any("offre sans clic" in x for x in pieces[0]["priority_reasons"]))
        isolated=month("2024-05",rows,metrics,only_url=U+"a")["pages"][0]
        self.assertEqual(isolated["offer_visibility"],pieces[0]["offer_visibility"])
        d=decide(CFG,{},a,{},"2024-05","2024-05-31")
        self.assertEqual(next(t["urls"] for t in d["tickets"] if t["key"]=="offres-visibles-sans-clic"),[U+"a"])

    def test_loss_survives_unchanged_business_fingerprint(self):
        before=[doc("a","v1","unchanged"),doc("b","v1","same")]
        a=month("2024-04",before,[dict(url=U+"a",clicks=18,impressions=80),dict(url=U+"b",clicks=2,impressions=20)])
        b=month("2024-05",[dict(p,version="v2") for p in before],
                [dict(url=U+"a",clicks=3,impressions=80),dict(url=U+"b",clicks=2,impressions=20)],a)
        loss=b["pages"][0]
        self.assertTrue(any(x.startswith("perte de clics") for x in loss["priority_reasons"]))
        self.assertEqual(loss["content_change"],"contenu métier inchangé")

    def test_redirects_leave_offer_cohort_without_hiding_unverified_destinations(self):
        docs=[doc("ancienne",status=301,target_url="/nouvelle"),doc("nouvelle","b","page"),
              doc("offre-active","a","body"),doc("sans-cible",status=302),
              doc("boucle",status=308,target_url="/suite"),doc("suite",status=301,target_url="/boucle")]
        metrics=[dict(url=U+n,impressions=v,clicks=0) for n,v in [("ancienne",680),("nouvelle",40),("offre-active",230)]]
        result=month("2024-05",docs,metrics)
        pages={p["url"]:p for p in result["pages"]}
        old=pages[U+"ancienne"]
        self.assertEqual(old["redirect_check"]["target"],U+"nouvelle")
        self.assertEqual(len(old["redirect_check"]["evidence"]),2)
        self.assertEqual(old["review_level"],"redirection contrôlée")
        self.assertFalse(old["priority_review_pending"])
        self.assertFalse(old["offer_visibility"])
        self.assertEqual(old["metrics"]["impressions"],680)
        self.assertIn("Technique",old["next_check"])
        self.assertNotIn(U+"ancienne",[task["url"] for task in result["review_queue"]])
        self.assertEqual(pages[U+"offre-active"]["offer_visibility"]["role_pages"],2)
        self.assertTrue(pages[U+"offre-active"]["priority_review_pending"])
        for n in ("sans-cible","boucle","suite"):
            self.assertFalse(pages[U+n]["redirect_check"]["verified"])
            self.assertTrue(pages[U+n]["priority_review_pending"])
        self.assertIn("boucle",pages[U+"boucle"]["redirect_check"]["status"])
        self.assertTrue(result["validation_blockers"])
        d=decide(CFG,{},result,{},"2024-05","2024-05-31")
        tech=next(t for t in d["tickets"] if U+"ancienne" in t["urls"] and t["key"]=="redirection-sitemap")
        self.assertEqual(tech["owner"],"Technique")
        self.assertNotIn(tech["id"],d["arbitrages"])
