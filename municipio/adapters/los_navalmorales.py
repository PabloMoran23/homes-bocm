"""Union del tablón Gestiona y los listados oficiales municipales legados."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board

LEGACY_LISTS = (
    "https://www.losnavalmorales.es/index.php?option=com_content&view=article&id=13&Itemid=122",
    "https://www.losnavalmorales.es/index.php?option=com_content&view=article&id=18&Itemid=127",
)
USER_AGENT = "homes-municipio-los-navalmorales/1.0"


def _legacy_records(page: str, page_url: str) -> list[dict[str, Any]]:
    """Extract every linked document exposed in the article body, without topic filters."""
    soup = BeautifulSoup(page, "html.parser")
    body = soup.select_one(".com-content-article__body")
    if body is None:
        raise ValueError(f"Municipal list has no article body: {page_url}")
    records: dict[str, dict[str, Any]] = {}
    for link in body.select("a[href]"):
        target = urljoin(page_url, link["href"])
        parsed = urlparse(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != "www.losnavalmorales.es":
            continue
        if not parsed.path.lower().endswith((".pdf", ".doc", ".docx", ".odt")):
            continue
        label = link.get_text(" ", strip=True)
        parent = link.find_parent("p") or link.parent
        context = parent.get_text(" ", strip=True) if parent else label
        # An anchor named “Aquí” points to the bases; retain its full published
        # paragraph. If the paragraph only says “Aquí”, use the preceding heading.
        title = " ".join(context.replace("\xa0", " ").split())
        if title.lower() in {"aquí", "aquí."} and parent:
            previous = parent.find_previous_sibling()
            while previous and not previous.get_text(" ", strip=True):
                previous = previous.find_previous_sibling()
            if previous:
                title = " ".join(previous.get_text(" ", strip=True).split())
        origin = "bandos" if "Itemid=127" in page_url else "tablon_legado"
        canonical = target.split("#", 1)[0]
        normalized = title.casefold()
        repeated_notice = next((name for name in ("taquilleros", "socorristas") if name in normalized), None)
        identity = repeated_notice or canonical
        key = "losnavalmorales-legacy-" + hashlib.sha256(identity.encode()).hexdigest()[:20]
        records.setdefault(key, {
            "id": key,
            "fuente": "ayuntamiento_legado",
            "origen_fuente": origin,
            "url": canonical,
            "url_fuente": page_url,
            "fuentes": [page_url],
            "titulo": title,
            "descripcion": context,
            "adjuntos": [{"titulo": label or title, "url": canonical}],
        })
    # A legitimate empty list must still have its expected article body and title.
    return list(records.values())


class LosNavalmoralesAyuntamientoAdapter(AyuntamientoAdapter):
    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://losnavalmorales.sedelectronica.es")

    def read_anuncios(self, board_url: str) -> BoardResult:
        # Keep Gestiona's session-aware pagination implementation as the primary reader.
        current = read_board(board_url, delay_s=float(self.config.get("request_delay_s", 0.4)))
        rows = {row["id"]: row for row in current.anuncios}
        truncated = current.truncated
        session = requests.Session()
        headers = {"User-Agent": USER_AGENT}
        for page_url in LEGACY_LISTS:
            try:
                response = session.get(page_url, headers=headers, timeout=30)
                response.raise_for_status()
                if urlparse(response.url).hostname != "www.losnavalmorales.es":
                    raise ValueError("Unexpected redirect from official municipal list")
                for row in _legacy_records(response.text, response.url):
                    existing = rows.get(row["id"])
                    if existing is None:
                        rows[row["id"]] = row
                    else:
                        for attachment in row.get("adjuntos", []):
                            if attachment["url"] not in {item["url"] for item in existing.get("adjuntos", [])}:
                                existing.setdefault("adjuntos", []).append(attachment)
                        existing["fuentes"] = list(dict.fromkeys(existing.get("fuentes", []) + row.get("fuentes", [])))
                        existing["origen_fuente"] = "tablón_legado_y_bandos"
            except (requests.RequestException, ValueError):
                truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=current.clicks, truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public feed"}

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        return self._write(out_jsonl, [])

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)
