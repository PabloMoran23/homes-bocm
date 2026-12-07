"""Municipal publications: shared Gestiona board plus the official eBando page."""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BANDO_PAGE = "https://www.moraderubielos.com/index.php/bando"
WIDGET_API = "https://widget.ebando.co/widget/bandos/{channel}?count=25"
EBANDO_LIMIT = 25


def parse_ebando(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize every item returned by the public eBando widget endpoint."""
    if payload.get("status") != "ok" or not isinstance(payload.get("bandos"), list):
        raise ValueError("Invalid public eBando response")
    rows = {}
    for item in payload["bandos"]:
        if not isinstance(item, dict):
            continue
        link = str(item.get("link") or "")
        parsed = urlparse(link)
        if parsed.scheme != "https" or parsed.hostname != "web.eagora.app":
            continue
        detail = re.search(r"/details/([^/]+)/", parsed.path)
        if not detail:
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        date = str(item.get("datePublish") or "")
        match = re.match(r"^(\d{4}-\d{2}-\d{2})T", date)
        modified = str(item.get("dateModified") or "")
        modified_match = re.match(r"^(\d{4}-\d{2}-\d{2})T", modified)
        body = str(item.get("body") or "")
        soup = BeautifulSoup(body, "html.parser")
        attachments = []
        for anchor in soup.select("a[href]"):
            href = html.unescape(anchor.get("href", "")).strip()
            if urlparse(href).scheme in {"http", "https"}:
                attachments.append({"titulo": anchor.get_text(" ", strip=True), "url": href})
        tags = item.get("tags") if isinstance(item.get("tags"), list) else []
        identity = detail.group(1)
        rec = {
            "id": "ebando-mora-de-rubielos-" + identity,
            "fuente": "ebando",
            "sede": "moraderubielos.com",
            "fuente_original": "ebando",
            "documento_id": identity,
            "url": link,
            "titulo": title,
            "descripcion": re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip(),
            "categoria": tags[0] if tags else None,
            "categorias_originales": tags,
            "fecha_publicacion": match.group(1) if match else None,
            "fecha_modificacion": modified_match.group(1) if modified_match else None,
            "adjuntos": attachments,
        }
        rows[rec["id"]] = rec
    return list(rows.values())


class MoraDeRubielosAyuntamientoAdapter(AyuntamientoAdapter):
    """No planning or granted-licence feed was verified for this municipality."""

    def read_anuncios(self, board_url: str) -> BoardResult:
        """Union the Gestiona board and all bandos exposed by its official widget."""
        notices = {}
        clicks = 0
        truncated = False
        try:
            board = read_board(board_url, delay_s=float(self.config.get("request_delay_s") or 0.4))
            notices.update((row["id"], {**row, "fuente_original": "gestiona"}) for row in board.anuncios)
            clicks += board.clicks
            truncated = board.truncated
        except Exception:
            truncated = True

        try:
            page = requests.get(BANDO_PAGE, timeout=30, headers={"User-Agent": "homes-municipio-mora-de-rubielos/1.0"})
            page.raise_for_status()
            if urlparse(page.url).hostname != "www.moraderubielos.com":
                raise ValueError("Unexpected official Bando page redirect")
            channel = re.search(r"channel\s*:\s*['\"](\d+)['\"]", page.text)
            if not channel:
                raise ValueError("Official Bando page has no eBando channel")
            payload = requests.get(WIDGET_API.format(channel=channel.group(1)), timeout=30).json()
            ebando = parse_ebando(payload)
            notices.update((row["id"], row) for row in ebando)
            # The public widget and API both cap output at 25 and expose no cursor.
            if len(payload.get("bandos", [])) >= EBANDO_LIMIT:
                truncated = True
        except Exception:
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(notices.values()), clicks=clicks, truncated=truncated)

    @staticmethod
    def _empty(path: Path, reason: str) -> dict:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("", encoding="utf-8")
        return {"count": 0, "disabled": True, "reason": reason}

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified public licence register")

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._empty(out_jsonl, "No verified official planning feed")

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)
