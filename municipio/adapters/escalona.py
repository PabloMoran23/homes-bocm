"""Public notice board reader for the Escalona electronic municipal office."""
from __future__ import annotations

import hashlib
import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_URL = "https://sede.escalona.es/eAdmin/Tablon.do?action=verAnuncios"
BASE_URL = "https://sede.escalona.es/eAdmin/"
USER_AGENT = "homes-municipio-escalona/1.0 (public notice capture)"
MAX_LIST_PAGES = 50
_ISO_OR_DMY = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
_JS_DOCUMENT = re.compile(r"javascript:(abrirOriginal|abrir)\(['\"]([^'\"]+)['\"]\)")


def _decode(data: bytes, content_type: str = "") -> str:
    match = re.search(r"charset=([\w.-]+)", content_type, re.I)
    for encoding in (match.group(1) if match else "", "utf-8", "cp1252", "latin-1"):
        if not encoding:
            continue
        try:
            return data.decode(encoding)
        except (LookupError, UnicodeDecodeError):
            pass
    return data.decode("utf-8", errors="replace")


def _iso(value: str | None) -> str | None:
    if not value:
        return None
    match = _ISO_OR_DMY.search(value)
    if not match:
        return None
    day, month, year = map(int, match.groups())
    try:
        return datetime(year, month, day).date().isoformat()
    except ValueError:
        return None


def _rows(page: str, page_url: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(page, "html.parser")
    table = soup.select_one(".card-header")
    if table is None or "anuncios" not in table.get_text(" ", strip=True).casefold():
        raise ValueError(f"Not an Escalona notice list: {page_url}")
    result: dict[str, dict[str, Any]] = {}
    for row in soup.select(".card-body table tr"):
        info = row.select_one('a[href*="action=verAnuncio"]')
        if info is None:
            continue
        parsed = urllib.parse.urlparse(urllib.parse.urljoin(page_url, info["href"]))
        query = urllib.parse.parse_qs(parsed.query)
        board_id = (query.get("id") or [None])[0]
        if not board_id:
            continue
        cells = row.find_all("td", recursive=False)
        if len(cells) < 3:
            continue
        title = " ".join(cells[1].get_text(" ", strip=True).split())
        if not title:
            continue
        period_text = cells[2].get_text(" ", strip=True)
        dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", period_text)
        attachments = []
        for link in cells[0].select("a[href]"):
            match = _JS_DOCUMENT.search(link.get("href", ""))
            if match:
                mode = "ori" if match.group(1) == "abrirOriginal" else "fir"
                attachment_url = urllib.parse.urljoin(
                    page_url,
                    "ValidarDocumento.do?" + urllib.parse.urlencode({
                        "id_Documento": match.group(2), "tipo": "doc", "mode": mode,
                    }),
                )
                attachments.append({"url": attachment_url, "tipo": mode})
        result[board_id] = {
            "id": f"escalona-tablon-{board_id.lower()}",
            "documento_id": board_id,
            "titulo": title,
            "url": urllib.parse.urlunparse(parsed),
            "fuente_url": page_url,
            "categoria": "Anuncios",
            "fecha_publicacion": _iso(dates[0]) if dates else None,
            "fecha_fin": _iso(dates[1]) if len(dates) > 1 else None,
            "adjuntos": attachments,
        }
    return list(result.values())


def _detail_fields(page: str) -> dict[str, str]:
    soup = BeautifulSoup(page, "html.parser")
    fields: dict[str, str] = {}
    for row in soup.select("table.table-bordered tr"):
        cells = row.find_all(["td", "th"], recursive=False)
        if len(cells) < 2:
            continue
        key = " ".join(cells[0].get_text(" ", strip=True).split()).rstrip(":")
        value = " ".join(cells[1].get_text(" ", strip=True).split())
        if key and value:
            fields[key.casefold()] = value
    return fields


def _detail_attachments(page: str, detail_url: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(page, "html.parser")
    items: dict[str, dict[str, str]] = {}
    for link in soup.select("table.table-bordered a[href]"):
        match = _JS_DOCUMENT.search(link.get("href", ""))
        if not match:
            continue
        kind = match.group(1)
        mode = "ori" if kind == "abrirOriginal" else "fir"
        target = urllib.parse.urljoin(
            detail_url,
            "ValidarDocumento.do?" + urllib.parse.urlencode({
                "id_Documento": match.group(2), "tipo": "doc", "mode": mode,
            }),
        )
        items[target] = {"url": target, "tipo": mode}
    return list(items.values())


def _pagination_links(page: str, page_url: str) -> list[str]:
    """Find explicit same-list page links; the live board currently has none."""
    soup = BeautifulSoup(page, "html.parser")
    current = urllib.parse.urlparse(page_url)
    candidates = []
    for link in soup.select("a[href]"):
        target = urllib.parse.urljoin(page_url, link["href"])
        parsed = urllib.parse.urlparse(target)
        query = urllib.parse.parse_qs(parsed.query)
        label = " ".join(link.get_text(" ", strip=True).split()).casefold()
        page_param = any(k.casefold() in {"page", "pagina", "p", "offset", "start"} for k in query)
        next_marker = link.get("rel") == ["next"] or label in {"siguiente", "next", "›", "»", ">"}
        is_list = parsed.path == current.path and query.get("action", [None])[0] == "verAnuncios"
        if is_list and (page_param or next_marker):
            candidates.append(target)
    return list(dict.fromkeys(candidates))


class EscalonaAyuntamientoAdapter(AyuntamientoAdapter):
    """Capture every record exposed by the official Escalona notice board."""

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://sede.escalona.es")
        self._fetcher: Callable[[str], tuple[str, str]] | None = None

    def _fetch(self, url: str) -> tuple[str, str]:
        if self._fetcher:
            return self._fetcher(url)
        request = urllib.request.Request(url, headers={"User-Agent": self.config.get("user_agent", USER_AGENT)})
        context = ssl.create_default_context()
        if self.config.get("insecure_ssl") is True:
            context = ssl._create_unverified_context()
        with urllib.request.urlopen(request, timeout=45, context=context) as response:
            if urllib.parse.urlparse(response.geturl()).hostname not in {"sede.escalona.es", "transparencia.escalona.es"}:
                raise ValueError(f"Unexpected redirect to {response.geturl()}")
            payload = response.read(8_000_001)
            if len(payload) > 8_000_000:
                raise ValueError("Response exceeds 8 MB bound")
            return _decode(payload, response.headers.get("Content-Type", "")), response.headers.get("Content-Type", "")

    def _save_evidence(self, url: str, page: str) -> None:
        directory = self.config.get("evidence_dir")
        if not directory:
            return
        path = Path(directory)
        path.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(url.encode()).hexdigest()[:16]
        (path / f"escalona-source-{digest}.html").write_text(page, encoding="utf-8")
        (path / "sources.jsonl").open("a", encoding="utf-8").write(
            json.dumps({"url": url, "sha256": hashlib.sha256(page.encode()).hexdigest()}, ensure_ascii=False) + "\n"
        )

    def read_anuncios(self, board_url: str) -> BoardResult:
        if urllib.parse.urlparse(board_url).hostname != "sede.escalona.es":
            raise ValueError(f"Unexpected Escalona board host: {board_url}")
        by_id: dict[str, dict[str, Any]] = {}
        todo = [board_url]
        seen: set[str] = set()
        truncated = False
        list_page_count = 0
        clicks = 0
        while todo:
            if list_page_count >= MAX_LIST_PAGES:
                truncated = True
                break
            url = todo.pop(0)
            if url in seen:
                truncated = True
                break
            seen.add(url)
            try:
                page, _ = self._fetch(url)
            except Exception:
                if list_page_count == 0:
                    raise
                truncated = True
                break
            self._save_evidence(url, page)
            list_page_count += 1
            if list_page_count > 1:
                clicks += 1
            rows = _rows(page, url)
            for record in rows:
                by_id.setdefault(record["documento_id"], record)
            next_pages = _pagination_links(page, url)
            todo.extend(target for target in next_pages if target not in seen and target not in todo)

        for board_id, record in list(by_id.items()):
            clicks += 1
            try:
                detail, _ = self._fetch(record["url"])
                self._save_evidence(record["url"], detail)
            except Exception:
                truncated = True
                continue
            fields = _detail_fields(detail)
            explicit_id = fields.get("identificador")
            if explicit_id and re.fullmatch(r"\d+", explicit_id):
                record["id"] = f"escalona-anuncio-{explicit_id}"
                record["identificador"] = explicit_id
            description = fields.get("descripción")
            content = fields.get("contenido")
            if description:
                record["descripcion"] = description
            if content:
                record["contenido"] = content
            published = fields.get("fecha inicio publicación")
            end = fields.get("fecha fin publicación")
            visible = fields.get("estará visible hasta")
            if published:
                record["fecha_publicacion"] = _iso(published)
            if end:
                record["fecha_fin"] = _iso(end)
            if visible:
                record["fecha_visible_hasta"] = _iso(visible)
            if fields.get("grupo"):
                record["categoria"] = fields["grupo"]
            record["adjuntos"] = _detail_attachments(detail, record["url"]) or record["adjuntos"]
            record["metadatos"] = {
                "identificador": explicit_id,
                "grupo": fields.get("grupo"),
            }
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=clicks, truncated=truncated)

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified municipal planning record feed; transparency pages expose headings without linked records."}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        Path(out_jsonl).parent.mkdir(parents=True, exist_ok=True)
        Path(out_jsonl).write_text("", encoding="utf-8")
        return {"status": "disabled", "rows": 0, "reason": "No verified public licence register."}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
