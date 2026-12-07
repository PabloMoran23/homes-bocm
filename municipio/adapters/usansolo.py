"""Public notice-board reader for Usansolo's official SharePoint pages."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter
from municipio.gestiona_board import BoardResult

BOARD_ES = 'https://www.usansolo.eu/es-ES/ayuntamiento/tablon-anuncios/Paginas/default.aspx'
BOARD_EU = 'https://www.usansolo.eu/eu-ES/udala/iragarki-taula/Orriak/default.aspx'
HOST = 'www.usansolo.eu'
_DATE_PREFIX = re.compile(r'^(\d{8})[-_]')


def _records(page: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(page, 'html.parser')
    rows = []
    for anchor in soup.select('a[href]'):
        href = urljoin(page_url, anchor.get('href', ''))
        parsed = urlparse(href)
        if parsed.hostname != HOST or '/Documents/' not in parsed.path or not parsed.path.lower().endswith('.pdf'):
            continue
        title = anchor.get('title', '').replace('Abrir en una nueva ventana:', '').strip()
        title = title or anchor.get_text(' ', strip=True)
        title = re.sub(r'\s*\(PDF\s+[^)]*\)\s*$', '', title, flags=re.I).strip()
        if not title:
            continue
        filename = parsed.path.rsplit('/', 1)[-1]
        # The PDF filename is an official document identifier; it is not treated as a publication date.
        identity = filename.casefold()
        key = 'usansolo-aviso-' + hashlib.sha256(identity.encode()).hexdigest()[:20]
        rows.append({
            'id': key, 'fuente': 'usansolo_tablon', 'documento_id': filename,
            'titulo': title, 'url': href, 'url_adjunto': href,
            'fecha_publicacion': None, 'fecha_fin': None,
            'categoria': None, 'procedimiento': None,
            'pagina_fuente': page_url,
        })
    return rows


def _next_page(page: str, current: str) -> str | None:
    soup = BeautifulSoup(page, 'html.parser')
    for a in soup.select('a[href]'):
        label = ' '.join((a.get_text(' ', strip=True), a.get('title', ''))).lower()
        if a.get('rel') and 'next' in a.get('rel') or any(x in label for x in ('siguiente', 'hurrengoa', 'next')):
            target = urljoin(current, a['href'])
            if target != current and urlparse(target).hostname == HOST:
                return target
    return None


class UsansoloAyuntamientoAdapter(AyuntamientoAdapter):
    def read_anuncios(self, board_url: str) -> BoardResult:
        # Both language versions are municipal mirrors of the same official list.
        starts = [board_url]
        if board_url in (BOARD_ES, BOARD_EU):
            starts = [BOARD_ES, BOARD_EU]
        seen_pages: set[str] = set()
        by_id: dict[str, dict] = {}
        truncated = False
        pages = 0
        session = requests.Session()
        for start in starts:
            target = start
            while target:
                if target in seen_pages:
                    truncated = True
                    break
                if pages >= 100:
                    truncated = True
                    break
                seen_pages.add(target)
                response = session.get(target, timeout=30, headers={'User-Agent': 'homes-municipio-usansolo/1.0'})
                response.raise_for_status()
                if urlparse(response.url).hostname != HOST:
                    truncated = True
                    break
                rows = _records(response.text, response.url)
                # This page is complete only if the official content area is present.
                if not rows and 'Tablón de anuncios' not in response.text and 'Iragarki taula' not in response.text:
                    truncated = True
                    break
                for row in rows:
                    by_id.setdefault(row['id'], row)
                pages += 1
                target = _next_page(response.text, response.url)
        return BoardResult(board_url=board_url, anuncios=list(by_id.values()), clicks=max(0, pages - len(starts)), truncated=truncated)

    @staticmethod
    def _write(path: Path, rows: list[dict]) -> dict:
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return {'status': 'ok', 'rows': len(rows)}

    def backfill_proyectos(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, []) | {'disabled': True, 'reason': 'No reliable public municipal planning register was identified; the notice board is captured separately.'}

    def update_proyectos(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path) -> dict:
        return self._write(out_jsonl, []) | {'disabled': True, 'reason': 'No verified public licence register.'}

    def update_licencias(self, out_jsonl: Path, state_path: Path) -> dict:
        return self.backfill_licencias(out_jsonl)
