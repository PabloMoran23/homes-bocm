"""Mugardos municipal publication archive and SIOTUGA planning record."""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

MUNICIPAL_POSTS = "https://mugardos.gal/wp-json/wp/v2/posts"
MUNICIPAL_CATEGORIES = "https://mugardos.gal/wp-json/wp/v2/categories"
SIOTUGA = "https://siotuga.xunta.gal/siotuga/urb?lang=es_ES"
SIOTUGA_INVENTORY = "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=15051"
BOARD = "https://mugardos.sedelectronica.gal/info.0"


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[dict[str, str]] = []
        self.current: int | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "a":
            return
        data = dict(attrs)
        href = data.get("href")
        if href:
            self.links.append({"url": href, "titulo": ""})
            self.current = len(self.links) - 1

    def handle_data(self, data: str) -> None:
        if self.current is not None and not self.links[self.current]["titulo"]:
            self.links[self.current]["titulo"] = " ".join(data.split())

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a":
            self.current = None


def _request(url: str, timeout: int = 35):
    return urlopen(Request(url, headers={"User-Agent": "homes-municipio-mugardos/1.0"}), timeout=timeout)


def _post_record(post: dict[str, Any], category_names: dict[int, str]) -> dict[str, Any]:
    post_id = int(post["id"])
    title = html.unescape(str((post.get("title") or {}).get("rendered") or "")).strip()
    link = str(post.get("link") or "")
    if not title or urlparse(link).scheme not in ("http", "https"):
        raise ValueError(f"Invalid municipal post record {post_id}")
    published = str(post.get("date") or "")
    published_date = None
    if published:
        try:
            published_date = date.fromisoformat(published[:10]).isoformat()
        except ValueError:
            published_date = None
    content = (post.get("content") or {}).get("rendered") or ""
    links = _Links()
    links.feed(str(content))
    attachments = []
    seen = set()
    for entry in links.links:
        target = urljoin(link, html.unescape(entry["url"]))
        if urlparse(target).scheme in ("http", "https") and target not in seen:
            seen.add(target)
            attachments.append({"url": target, "titulo": entry["titulo"] or None})
    category_ids = post.get("categories") or []
    category_labels = [category_names[cid] for cid in category_ids if cid in category_names]
    excerpt_html = (post.get("excerpt") or {}).get("rendered") or ""
    full_text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", str(content))).split())
    description = full_text or " ".join(html.unescape(re.sub(r"<[^>]+>", " ", excerpt_html)).split())
    return {
        "id": f"mugardos-web-{post_id}",
        "fuente": "web_municipal",
        "municipio_slug": "mugardos",
        "url": link,
        "titulo": title,
        "fecha_publicacion": published_date,
        "categoria": " | ".join(category_labels) if category_labels else None,
        "descripcion": description or None,
        "adjuntos": attachments,
        "documento_id": str(post_id),
    }


def parse_plan_row(page: str) -> dict[str, Any]:
    """Require SIOTUGA's explicit INE row and preserve only its stated facts."""
    match = re.search(
        r"<tr[^>]*>\s*<td>15051</td>\s*<td>Mugardos</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>",
        page,
        re.I | re.S,
    )
    if not match:
        raise ValueError("SIOTUGA no longer exposes the Mugardos planning row")
    instrument, approval_date, status = (" ".join(html.unescape(re.sub(r"<[^>]+>", " ", v)).split()) for v in match.groups())
    try:
        approval_date = date.fromisoformat(approval_date).isoformat()
    except ValueError:
        approval_date = None
    return {
        "id": "mugardos-plan-15051",
        "municipio": "Mugardos",
        "codigo_ine": "15051",
        "titulo": f"{instrument} de Mugardos",
        "tipo": instrument,
        "fecha": approval_date,
        "fecha_aprob": approval_date,
        "url": SIOTUGA,
        "url_documento": SIOTUGA_INVENTORY,
        "source": "ayuntamiento",
        "origen": "siotuga_planeamiento_general",
        "descripcion": status,
        "lat": None,
        "lon": None,
        "geometry": None,
        "publication_ready": False,
        "geometry_status": "SIOTUGA inventory record; no municipal geometry verified by this adapter",
    }


class MugardosAyuntamientoAdapter(AyuntamientoAdapter):
    """Reads the public municipal website archive as a partial official mirror.

    The linked eSPublico notice board currently loops back to itself with HTTP
    302. The website archive is captured without topic/category/date filtering;
    ``truncated`` remains true until the official board becomes readable.
    """

    def __init__(self, slug: str, config: dict[str, Any] | None = None, base_url: str = ""):
        super().__init__(slug, config, base_url or "https://mugardos.gal")

    @staticmethod
    def _json(url: str) -> tuple[Any, Any]:
        with _request(url) as response:
            body = response.read(8_000_001)
            if len(body) > 8_000_000:
                raise ValueError("municipal archive response exceeded 8 MB")
            return json.loads(body.decode(response.headers.get_content_charset() or "utf-8")), response.headers

    def read_anuncios(self, board_url: str) -> BoardResult:
        category_url = MUNICIPAL_CATEGORIES + "?" + urlencode({"per_page": 100, "_fields": "id,name"})
        categories, _ = self._json(category_url)
        category_names = {int(row["id"]): str(row["name"]) for row in categories}
        rows: dict[str, dict[str, Any]] = {}
        truncated = True  # primary official eSPublico board is inaccessible
        page = 1
        last_page = None
        while last_page is None or page <= last_page:
            query = urlencode({"per_page": 100, "page": page, "_fields": "id,date,link,title,content,excerpt,categories"})
            try:
                posts, headers = self._json(MUNICIPAL_POSTS + "?" + query)
                if last_page is None:
                    last_page = int(headers.get("X-WP-TotalPages", "0"))
                    if last_page < 1:
                        raise ValueError("municipal posts archive did not report page count")
                if not isinstance(posts, list):
                    raise ValueError(f"municipal archive page {page} is not a list")
                for post in posts:
                    row = _post_record(post, category_names)
                    rows.setdefault(row["id"], row)
                if page < last_page and not posts:
                    break
            except Exception:
                break
            page += 1
        pages_visited = page - 1
        if last_page is not None and pages_visited == last_page:
            # Archive pages completed, but its completeness as a notice mirror
            # cannot replace the separately published electronic notice board.
            truncated = True
        return BoardResult(board_url=board_url, anuncios=list(rows.values()), clicks=max(0, pages_visited - 1), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return {"status": "ok", "rows": len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict[str, Any]:
        with _request(SIOTUGA) as response:
            body = response.read(5_000_001)
            if len(body) > 5_000_000:
                raise ValueError("SIOTUGA response exceeded 5 MB")
        row = parse_plan_row(body.decode("utf-8", "replace"))
        return {**self._write(out_jsonl, [row]), "source": SIOTUGA, "publication_ready": False}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict[str, Any]:
        return {**self._write(out_jsonl, []), "disabled": True, "reason": "No verified public licence register"}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict[str, Any]:
        return self.backfill_licencias(out_jsonl)
