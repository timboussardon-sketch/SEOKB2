"""Lecture paginée de Search Console. Le client authentifié est fourni par l'appelant."""
from urllib.parse import quote

ROW_LIMIT = 25_000


def fetch(session, site, start, end, dimensions=None):
    url = f"https://searchconsole.googleapis.com/webmasters/v3/sites/{quote(site, safe='')}/searchAnalytics/query"
    body = {"startDate": start, "endDate": end, "type": "web"}
    if dimensions:
        body.update(dimensions=dimensions, rowLimit=ROW_LIMIT)
    rows = []
    while True:
        if dimensions:
            body["startRow"] = len(rows)
        response = session.post(url, json=body, timeout=90)
        if getattr(response, "status_code", 200) == 403:
            raise PermissionError(f"Search Console refuse la lecture de {site} (403). Ajouter le compte de lecture à cette propriété.")
        response.raise_for_status()
        batch = response.json().get("rows", [])
        rows.extend(batch)
        if not dimensions or len(batch) < ROW_LIMIT:
            return rows
        if len(rows) >= 50_000:
            raise RuntimeError("Plus de 50 000 lignes Search Console : relevé incomplet, arrêt.")
