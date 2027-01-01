#!/usr/bin/env python3
"""Portes éditoriales de la Team Rédaction. Python 3.10+, bibliothèque standard."""
import argparse
import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
CONFIG = "config/editorial.yaml"
ROLES = ("pilote", "recherche", "redacteur", "verificateur", "auditeur-omissions", "juge-contenu")
READER = "lecteur-comprehension"
COMPREHENSION = "comprehension"
# Jointe à chaque mandat, hors empreinte : la modifier ne bloque pas les missions ouvertes.
SENTENCE_RULE = "phrases-completes.md"
OPERATIONS = ("creation", "reecriture", "optimisation", "mise-a-jour")
VERDICTS = ("CONFORME", "À CORRIGER", "CRITIQUE", "INDÉTERMINÉ")
GATES = ("data", "final")
# « omissions-donnees » : l'auditeur d'omissions contrôle les données sous les Hn avant leur validation,
# « omissions » : il contrôle le texte final. Les deux contrôles sont exigés pour les missions juridiques
# ouvertes depuis le changement du 14/12/2026 à 23 h 50, qui portent le champ « omissions_donnees ».
OMISSIONS = ("omissions-donnees", "omissions")
REVIEW_STAGES = (*GATES, *OMISSIONS, COMPREHENSION)
FINAL_STAGES = ("final", "omissions", COMPREHENSION)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    require(path.is_file() and not path.is_symlink(), f"Fichier absent ou non autorisé : {path}")
    data = path.read_bytes()
    require(data.strip(), f"Fichier vide : {path}")
    return data


def local(root, name):
    require(name, "Chemin requis")
    path = root / name
    require(path.resolve().is_relative_to(root) and path.resolve() == path,
            f"Chemin hors coffre ou lien symbolique : {name}")
    return path


def profile(root):
    # Schéma YAML plat fermé. Rejette clés doubles, ancres, tags et valeurs implicites.
    raw = read(local(root, CONFIG))
    fields = {}
    for i, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = re.fullmatch(r"""(version|profile): +(["']?)([a-z0-9_]+)\2(?: +#.*)? *""", line)
        require(match, f"{CONFIG} ligne {i} invalide")
        key, quote, value = match.groups()
        require(key not in fields, f"{CONFIG} clé dupliquée : {key}")
        require(key != "version" or not quote, "La version doit être entière")
        fields[key] = value
    require(fields.get("version") == "1" and "profile" in fields, f"{CONFIG} exige version: 1 et profile")
    code = fields["profile"]
    registry = read(HOME / "references/profiles.json")
    spec = json.loads(registry).get(code)
    require(spec and spec.get("mode") in ("standard", "double_review"), "Profil inconnu ou incomplet : " + code)
    rules = {}
    for entry in spec["files"]:
        path = local(HOME, "references/profiles/" + code + "/" + entry["name"])
        source = read(path)
        require(digest(source) == entry["sha256"], "Spécification modifiée : " + path.name)
        rules[path.name] = source.decode()
    if spec["mode"] == "double_review":
        require(len(rules) >= 2 and all(spec["roles"].get(r) for r in ROLES),
                "Spécifications ou consignes de rôle manquantes")
    if spec.get("comprehension"):
        require(spec["mode"] == "double_review" and spec["roles"].get(READER)
                and spec.get("introduction_isolee"), "Consignes de compréhension manquantes")
    signature = digest(raw + json.dumps(spec, sort_keys=True).encode())
    return code, spec, rules, signature



def reference_articles(code, catalogue):
    """Joint au mandat les copies contrôlées citées par le catalogue du profil."""
    directory = HOME / "references/profiles" / code
    articles = {}
    for section in catalogue.split("\n## "):
        link = re.search(r"\[Copie validée\]\((articles-recours/[^)]+)\)", section)
        if link:
            name = link.group(1)
            expected = re.search(r"SHA-256 `([a-f0-9]{64})`", section)
            content = read(local(directory, name))
            require(expected and digest(content) == expected.group(1),
                    "Copie de référence différente de la version validée : " + name)
            articles[name] = content.decode()
    require(articles, "Aucune copie validée dans le catalogue")
    return articles


class RenderedText(HTMLParser):
    """Extrait le texte du corps HTML pour rapprocher une citation de son support."""

    invisible = {"head", "script", "style", "svg", "template"}

    def __init__(self):
        super().__init__()
        self.skipped = []
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag in self.invisible:
            self.skipped.append(tag)

    def handle_endtag(self, tag):
        if self.skipped and self.skipped[-1] == tag:
            self.skipped.pop()
        if not self.skipped and tag in {"p", "div", "li", "h1", "h2", "h3", "br", "td", "th", "summary"}:
            self.chunks.append(" ")

    def handle_data(self, data):
        if not self.skipped:
            self.chunks.append(data)


def verify_comprehension(root, render, trace, verdict):
    """Vérifie la présence et l'ancrage des réponses, puis laisse juger leur pertinence."""
    try:
        evidence = json.loads(trace)
    except json.JSONDecodeError as exc:
        raise ValueError("Trace de compréhension JSON requise") from exc
    phases = ("introduction", "page")
    topics = ("compris", "verification", "condition", "limite")
    require(isinstance(evidence, dict) and set(evidence) == set(phases),
            "Deux lectures distinctes sont requises")
    source = local(root, render["path"])
    content = read(source).decode()
    if source.suffix.lower() in {".html", ".htm", ".xhtml"}:
        parsed = RenderedText()
        parsed.feed(content)
        content = "".join(parsed.chunks)
    normalized = " ".join(content.split())
    if not normalized:  # Un rendu matériellement vide ne porte jamais un avis favorable.
        require(verdict != "CONFORME", "Rendu sans texte contrôlable")
    grades = []
    for phase in phases:
        readout = evidence[phase]
        require(isinstance(readout, dict) and readout.get("verdict") in VERDICTS,
                "Verdict de lecture manquant : " + phase)
        grade = readout["verdict"]
        grades.append(grade)
        if grade == "CONFORME":
            answers = readout.get("reponses")
            require(isinstance(answers, dict) and set(answers) == set(topics),
                    "Quatre réponses de compréhension sont requises : " + phase)
            for topic, item in answers.items():
                require(isinstance(item, dict) and all(isinstance(item.get(k), str)
                        and any(c.isalnum() for c in item[k]) for k in ("question", "reponse", "passage")),
                        "Question, réponse et passage requis : " + phase + "/" + topic)
                reply = " ".join(item["reponse"].split())
                quote = " ".join(item["passage"].split())
                require(reply.casefold() not in {quote.casefold(), "conforme", "oui", "non", "n/a"},
                        "Reformulation de la réponse requise : " + phase + "/" + topic)
                require(quote in normalized, "Passage non retrouvé dans le rendu : " + phase + "/" + topic)
            questions = {" ".join(item["question"].lower().split()) for item in answers.values()}
            replies = {" ".join(item["reponse"].lower().split()) for item in answers.values()}
            require(len(questions) == len(replies) == len(topics), "Réponses distinctes requises : " + phase)
        else:
            require(isinstance(readout.get("motif"), str) and readout["motif"].strip(),
                    "Motif de lecture requis : " + phase)
    require(verdict == "CONFORME" if all(grade == "CONFORME" for grade in grades) else verdict != "CONFORME",
            "Avis global incompatible avec les deux lectures")


def artifact(root, filename):
    path = local(root, filename)
    return {"path": path.relative_to(root).as_posix(), "sha256": digest(read(path))}


def verify(root, obj):
    if obj:
        require(artifact(root, obj["path"]) == obj, "Version modifiée, reprise obligatoire : " + obj["path"])


def put(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(content)
        tmp = Path(stream.name)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def locked(folder):
    lock = folder / "lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ValueError("Mission en cours d’écriture, vérifier le verrou avant reprise") from exc
    os.close(fd)
    try:
        yield
    finally:
        lock.unlink()


def record(folder, event):
    path = folder / "journal.jsonl"
    require(not path.is_symlink(), "Journal non autorisé")
    with path.open("a", encoding="utf-8") as out:
        out.write(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), **event},
                             ensure_ascii=False, sort_keys=True) + "\n")


def run(root, mission, action, **kw):
    root = Path(root).resolve(strict=True)
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", mission), "Identifiant de mission invalide")
    folder = local(root, ".editorial/missions/" + mission)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    event = {"mission": mission, "action": action, "profil": None}
    with locked(folder):
        try:
            result = execute(root, folder, action, kw, event)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            record(folder, {**event, "etat": "BLOQUÉ", "motif": str(exc)})
            raise
        record(folder, {**event, "etat": result["etat"]})
        return result


def execute(root, folder, action, kw, event):
    code, spec, rules, signature = profile(root)
    strict = spec["mode"] == "double_review"
    comprehension = bool(spec.get("comprehension"))
    event.update(profil=code, configuration=signature, specs={n:digest(v.encode()) for n,v in rules.items()})
    statefile = folder / "etat.json"
    state = json.loads(read(statefile)) if statefile.exists() else {}
    role = kw.get("role") or "pilote"
    stage = kw.get("stage")
    require(role in ROLES or (comprehension and role == READER), "Rôle non déclaré")
    result = {"profile": code, "etat": "OK", "mission": folder.name}
    if action == "start":
        require(not state, "Mission déjà ouverte, utiliser resume ou un nouvel identifiant")
        op = kw.get("operation")
        require(op in OPERATIONS, "Opération inconnue")
        state = {"root":str(root), "id":folder.name, "operation":op, "configuration":signature,
                 "audit":{}, "tickets":{}, "agents":{}, "pending":{}, "original":None}
        if strict:
            state["omissions_donnees"] = True
            if kw.get("original"):
                original = local(root, kw["original"])
                dest = folder / "original"
                put(dest, read(original))
                state["original"] = artifact(root, dest)
            elif op != "creation":
                require((kw.get("original_absent") or "").strip(),
                        "Joindre l’original ou documenter son indisponibilité")
                state["limite"] = "Équivalence avant/après non vérifiable. " + kw["original_absent"]
        event.update(original=state["original"], limite=state.get("limite"))
    else:
        require(state and state["root"] == str(root) and state["id"] == folder.name,
                "Démarrage de cette mission requis dans ce coffre")
        require(state["configuration"] == signature, "Profil ou règles modifiés, ouvrir une nouvelle mission")
    result.update(operation=state["operation"], original=state["original"], limite=state.get("limite"))
    if strict:
        result["portes"] = {
            "data": ["verificateur"] + (["auditeur-omissions (omissions-donnees)"] if state.get("omissions_donnees") else []),
            "final": ["verificateur", "auditeur-omissions (omissions)"]}
        if comprehension:
            result["portes"]["final"].append(READER)
    event["operation"] = state["operation"]
    verify(root, state["original"])

    def approved(phase):
        require(not state["pending"].get(phase), "Contrôle en attente : " + phase)
        report = state["audit"].get(phase)
        require(report and report["verdict"] == "CONFORME", "Avis conforme manquant : " + phase)
        for item in report["files"].values():
            verify(root, item)
        return report

    def compare(phase):
        report = approved(phase)
        require(report["files"]["objet"] == artifact(root, kw.get("file")), "Version distincte du contrôle")
        return report

    if action in ("start", "resume", "assign"):
        require(action == "assign" or role == "pilote", "Le pilote ouvre la mission")
        require(action != "assign" or role != "pilote", "Choisir un agent")
        result.update(role=role, consigne=spec["roles"][role], specifications=rules, controles_requis=strict)
        if role != READER:
            result["regle_phrases_completes"] = read(HOME / "references" / SENTENCE_RULE).decode()
        catalogue = rules.get("03-YMYL-references-recours.md")
        if role == "redacteur" and catalogue:
            result["articles_reference"] = reference_articles(code, catalogue)
        event["role"] = role
        if action == "assign":
            agent = (kw.get("agent") or "").strip()
            require(agent, "Identifiant de session de l’agent requis")
            if strict:
                authors = state["agents"].get("redacteur", [])
                reviewers = state["agents"].get("verificateur", []) + state["agents"].get("auditeur-omissions", [])
                if comprehension:
                    distinct = {"redacteur", "verificateur", "auditeur-omissions", "juge-contenu", "recherche"}
                    if role == READER:
                        require(stage == COMPREHENSION, "Phase de compréhension requise")
                        require(agent not in state["agents"].get(READER, []),
                                "Nouvelle session de première lecture requise")
                        require(all(agent not in state["agents"].get(r, []) for r in distinct),
                                "Le lecteur doit découvrir la page indépendamment")
                    elif role in distinct:
                        require(agent not in state["agents"].get(READER, []),
                                "Session déjà affectée au lecteur de compréhension")
                if role in ("auditeur-omissions", "verificateur"):
                    other = "verificateur" if role == "auditeur-omissions" else "auditeur-omissions"
                    require(agent not in state["agents"].get(other, []), "Les deux contrôles doivent être indépendants")
                if role == "redacteur":
                    require(agent not in reviewers, "Le rédacteur et le contrôleur doivent être indépendants")
                if role in ("verificateur","auditeur-omissions"):
                    require(agent not in authors, "Contrôleur indépendant requis")
            if role == "juge-contenu":
                require(all(agent not in ids for other, ids in state["agents"].items() if other != role),
                        "Session indépendante requise pour le Juge contenu")
                # Consigne de lancement, pas une attestation d'exécution du modèle.
                result["lancement"] = event["lancement"] = {
                    "claude": {"subagent_type": role, "model": "sonnet"},
                    "codex": {"agent_type": role, "model": "gpt-6.1-sol",
                              "model_reasoning_effort": "low", "fork_turns": "none"},
                    "si_indisponible": "Signaler le blocage et laisser le jugement en attente sans changer de modèle.",
                }
            else:
                require(agent not in state["agents"].get("juge-contenu", []),
                        "Session déjà affectée au Juge contenu")
            state["agents"].setdefault(role, []).append(agent)
            result["agent"] = event["agent"] = agent
            if stage:
                expected_role = {
                    **dict.fromkeys(OMISSIONS, "auditeur-omissions"),
                    COMPREHENSION: READER,
                }.get(stage, "verificateur")
                require(strict and stage in REVIEW_STAGES and role == expected_role, "Rôle incorrect pour cette phase")
                files = {"objet":artifact(root, kw.get("file"))}
                if stage == COMPREHENSION:
                    require(not kw.get("sources"), "Le lecteur reçoit seulement le rendu visible")
                    files["rendu"] = artifact(root, kw.get("render"))
                elif stage in FINAL_STAGES:
                    require(state.get("data_ok"), "Validation des données requise")
                    files["donnees"] = approved("data")["files"]["objet"]
                    require(state.get("rewrite") == files["objet"], "Réécriture à confirmer sur cette version")
                    if comprehension or kw.get("render"):
                        files["rendu"] = artifact(root, kw.get("render"))
                    if comprehension:
                        require(files["rendu"] == state.get("rewrite_render"),
                                "Rendu distinct de la passe de français clair")
                else:
                    for key in ("data_ok", "rewrite", "rewrite_render", "rewrite_trace"):
                        state.pop(key, None)
                    for phase in FINAL_STAGES:
                        state["audit"].pop(phase, None)
                        state["pending"].pop(phase, None)
                if stage != COMPREHENSION:
                    files["sources"] = artifact(root, kw.get("sources"))
                state["audit"].pop(stage, None)
                ticket = {"phase":stage,"agent":agent,"files":files,"token":secrets.token_hex(16)}
                state["pending"][stage] = ticket
                result["attendu"] = "Avis juridique indépendant sur cette version. Transmettre les preuves séparément."
                if stage == COMPREHENSION:
                    # Le pilote conserve le paquet complet. Le lecteur reçoit le sous-ensemble aveugle.
                    result["paquet_lecteur"] = {
                        "rendu": files["rendu"], "consigne": spec["roles"][READER],
                        "introduction": spec["introduction_isolee"],
                    }
                    result["attendu"] = "Transmettre uniquement paquet_lecteur et le rendu visible."
                elif stage == "omissions":
                    result["attendu"] = ("Vérifier les démarches dans les originaux. Reconstituer chaque acteur, destinataire, "
                        "copie, forme, temporalité et condition, et rapprocher chaque élément de la formulation du texte. "
                        "Comparer les formulaires primaires et leurs réserves aux synthèses. Une condition facultative "
                        "devenue obligatoire change le sens. Localiser le passage, la conséquence et la preuve. "
                        "Consigner les rapprochements dans la trace séparée. En cas de preuve décisive manquante : INDÉTERMINÉ.")
                elif stage == "omissions-donnees":
                    result["attendu"] = ("Relever chaque démarche que la page fera faire au lecteur et la rechercher dans les "
                        "originaux, indépendamment du scénario de l'article. Reconstituer pour chacune les conditions, "
                        "exceptions, coûts, pièces, délais et conséquences d'un manquement, puis vérifier leur présence "
                        "sous le bon titre des données. Une condition applicable absente des données est une omission. "
                        "Localiser le titre concerné, la conséquence et la preuve. Consigner les rapprochements dans la "
                        "trace séparée. En cas de preuve décisive manquante : INDÉTERMINÉ.")
                if stage != COMPREHENSION:
                    result["attendu"] += " Aucun changement direct. Renvoyer les corrections au rédacteur pour une nouvelle passe 01."
                result.update(ticket)
                event.update(ticket)
        if action == "resume":
            result.update(audits=state["audit"], en_attente=state["pending"])
    elif action == "rewrite":
        require(strict and state.get("data_ok"), "Données validées requises")
        approved("data")
        require(kw.get("agent") in state["agents"].get("redacteur", []), "Mission du rédacteur requise")
        if not state["original"] and not state.get("limite"):
            before = read(local(root, kw.get("original")))
            put(folder / "original", before)
            state["original"] = artifact(root, folder / "original")
            result["original"] = event["original"] = state["original"]
        state["rewrite"] = artifact(root, kw.get("file"))
        if comprehension:
            render = artifact(root, kw.get("render"))
            trace = local(root, kw.get("trace"))
            require(trace not in (root / state["rewrite"]["path"], root / render["path"]),
                    "Séparer la trace de réécriture du texte et du rendu")
            frozen_trace = folder / ("rewrite-" + secrets.token_hex(16) + "-trace")
            put(frozen_trace, read(trace))
            state.update(rewrite_render=render, rewrite_trace=artifact(root, frozen_trace))
            event.update(rendu=render, trace=state["rewrite_trace"])
        for phase in FINAL_STAGES:
            state["audit"].pop(phase, None)
            state["pending"].pop(phase, None)
        event.update(agent=kw["agent"], version=state["rewrite"])
    elif action == "review":
        require(strict and stage in REVIEW_STAGES, "Contrôle hors profil")
        ticket = state["pending"].get(stage)
        require(ticket and ticket["token"] == kw.get("token") and ticket["agent"] == kw.get("agent"),
                "Mission indépendante non retrouvée ou déjà utilisée")
        for item in ticket["files"].values():
            verify(root, item)
        if stage in FINAL_STAGES and stage != COMPREHENSION:
            approved("data")
        answer = read(local(root, kw.get("answer"))).decode().strip()
        require(answer, "Avis vide")
        verdict = answer.splitlines()[0]
        require(verdict in VERDICTS, "Verdict absent ou inconnu")
        require(verdict != "CONFORME" or answer == verdict, "CONFORME doit être la réponse entière")
        trace = artifact(root, kw.get("trace"))
        require(trace["path"] != artifact(root, kw["answer"])["path"], "Séparer trace et réponse")
        if stage == COMPREHENSION:
            verify_comprehension(root, ticket["files"]["rendu"],
                                 read(local(root, kw["trace"])).decode(), verdict)
        for label, name in (("trace",kw["trace"]), ("avis",kw["answer"])):
            dest = folder / (ticket["token"] + "-" + label)
            put(dest, read(local(root, name)))
            ticket["files"][label] = artifact(root, dest)
        ticket["verdict"] = verdict
        state["audit"][stage] = state["pending"].pop(stage)
        event.update(ticket)
        result.update(etat=verdict, phase=stage)
    elif action == "validate":
        require(stage in GATES, "Phase requise")
        event.update(phase=stage, version=artifact(root, kw.get("file")))
        require(state["agents"], "Aucune délégation enregistrée")
        if strict:
            if stage == "final":
                require(state.get("data_ok"), "Contrôle des données manquant")
                approved("data")
                require(state.get("rewrite") == event["version"], "Nouvelle réécriture à vérifier")
            report = compare(stage)
            if stage == "final":
                omission = compare("omissions")
                for item in ("sources", "rendu", "donnees"):
                    require(omission["files"].get(item) == report["files"].get(item), "Pièces différentes entre contrôles : " + item)
                event["controle_omissions"] = omission["token"]
                if comprehension:
                    reader = compare(COMPREHENSION)
                    require(reader["files"]["rendu"] == report["files"]["rendu"] == state["rewrite_render"],
                            "Rendu différent entre la réécriture et les trois contrôles")
                    require(artifact(root, kw.get("render")) == state["rewrite_render"], "Rendu final non contrôlé")
                    verify(root, state["rewrite_trace"])
                    event["controle_comprehension"] = reader["token"]
            if stage == "data" and state.get("omissions_donnees"):
                omission = compare("omissions-donnees")
                require(omission["files"].get("sources") == report["files"].get("sources"),
                        "Pièces différentes entre contrôles : sources")
                event["controle_omissions_donnees"] = omission["token"]
            if kw.get("render"):
                require(artifact(root, kw["render"]) == report["files"].get("rendu"), "Rendu non contrôlé")
            if stage == "data":
                state["data_ok"] = True
            event["controle"] = report["token"]
        result["etat"] = "PROFIL VÉRIFIÉ"
        result["suite"] = "Maintenir les validations habituelles de la Team Rédaction. Aucune publication."
    else:
        raise ValueError("Action inconnue")
    put(statefile, json.dumps(state, ensure_ascii=False, indent=2).encode())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start","resume","assign","rewrite","review","validate","check"))
    parser.add_argument("--project", required=True, type=Path)
    for name in ("mission","operation","original","original-absent","role","agent","stage","file",
                 "render","sources","answer","trace","token"):
        parser.add_argument("--" + name)
    args = vars(parser.parse_args())
    root, action, mission = args.pop("project"), args.pop("action"), args.pop("mission")
    try:
        if action == "check":
            code, _, rules, signature = profile(root.resolve(strict=True))
            result = {"profile":code, "specifications":list(rules), "empreinte":signature}
        else:
            require(mission, "Identifiant de mission requis")
            result = run(root, mission, action, **args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 3 if result.get("etat") in VERDICTS[1:] else 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print("BLOQUÉ — " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
