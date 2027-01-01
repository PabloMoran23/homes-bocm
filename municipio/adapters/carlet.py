"""Carlet's public planning folders; one record per documented instrument."""
from __future__ import annotations

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from municipio.adapters.portal import AyuntamientoAdapter

ORIGIN = 'https://carlet.sedelectronica.es'
PLANNING = ORIGIN + '/transparency/589a7057-d378-4c62-af6c-dad93cd7d7ed/'
PAI = ORIGIN + '/transparency/8787db3a-7f67-4cd4-8086-6b2ce4e90270/'
INSTRUMENT = re.compile(r'^(?:Expedient de modificació puntual del Pla General número \d+|Catàleg de Proteccions|PP AUSIAS MARCH|7\.10 PAI AUSIAS MARCH)', re.I)

WEB = 'https://www.carlet.es'
WEB_SEED = WEB + '/va/pagina/pla-general-dordenacio'
WEB_HOSTS = {'www.carlet.es', 'carlet.es'}
WEB_PATH = re.compile(
    r'(documents-eficacia-normativa|documents-sense-eficacia-normativa|'
    r'documentos-eficacia-normativa|documentos-sin-eficacia-normativa|'
    r'modificacio-puntual|modificacion-puntual|pla-general-dordenacio|'
    r'pgo-plan-general)',
    re.I,
)
AUSIAS = re.compile(r'ausias\s*march', re.I)
GVA_ROOT = (
    'https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/'
    '4%20VALENCIA/46085%20CARLET/'
)
GVA_HOSTS = {'mediambient.gva.es', 'politicaterritorial.gva.es'}
USER_AGENT = 'municipio-carlet/1.0 (public planning inventory)'


def action_url(element, base):
    """Read public Wicket navigation as data, never execute JavaScript."""
    match = re.search(r"wicketAjaxGet\('([^']+)'", element.get('onclick', ''))
    if not match:
        raise ValueError('Missing public folder/pagination navigation')
    url = urljoin(base, match[1])
    if urlparse(url).netloc != urlparse(ORIGIN).netloc:
        raise ValueError('Unexpected navigation host')
    return url


def parse_entries(soup, base):
    table = soup.select_one('table.TransparencyListPanel')
    if table is None:
        raise ValueError('Missing municipal transparency inventory')
    entries = []
    for a in table.select('a.exp, a[href]'):
        title = re.sub(r'\s*\(\s*\d+\s*\)\s*$', '', a.get_text(' ', strip=True))
        if not title:
            continue
        if 'exp' in a.get('class', []):
            entries.append({'kind': 'folder', 'titulo': title, 'url': action_url(a, base)})
        elif a.get('href') not in {'', '#'}:
            target = urljoin(base, a['href'])
            kind = 'document' if target.startswith(ORIGIN + '/preview-document/') else 'external'
            entries.append({'kind': kind, 'titulo': title, 'url': target})
    # Nested anchors in the source must not create duplicate documents.
    return list({(e['kind'], e['url']): e for e in entries}.values())


def merge_components(soup, xml):
    """Apply only HTML components from load-more responses; ignore script blocks."""
    root = ET.fromstring(xml)
    if root.tag != 'ajax-response':
        raise ValueError('Unexpected pagination response')
    changed = False
    for component in root.findall('component'):
        fragment = BeautifulSoup(component.text or '', 'html.parser')
        node = fragment.find()
        if node is None:
            continue
        old = soup.find(id=component.get('id'))
        if old is not None:
            old.replace_with(node)
        elif node.name == 'tr':
            body = soup.select_one('table.TransparencyListPanel tbody')
            if body is None:
                raise ValueError('Pagination lost table body')
            body.append(node)
        else:
            raise ValueError('Unrecognized pagination component')
        changed = True
    if not changed:
        raise ValueError('Empty pagination response')


def make_record(title, url, documents):
    if not INSTRUMENT.match(title) or not documents:
        raise ValueError('Instrument requires a specific title and source documents')
    docs = list({d['url']: {'titulo': d['titulo'], 'url': d['url']} for d in documents}.values())
    return {
        'id': 'carlet-plan-' + hashlib.sha256(url.encode()).hexdigest()[:16],
        'municipio': 'Carlet', 'codigo_ine': '46085', 'provincia': 'Valencia',
        'titulo': title, 'tipo': 'programa_actuacion_integrada' if url == PAI else 'instrumento_planeamiento', 'url': url,
        'source': 'ayuntamiento', 'origen': 'inventario_documental_urbanismo',
        'inventory_url': PLANNING if url != PAI else PAI,
        'documentos': docs, 'publication_ready': False, 'geometry_status': 'unavailable',
    }


def _site_unreachable(exc: BaseException) -> bool:
    if isinstance(exc, requests.HTTPError):
        return False
    text = f'{type(exc).__name__} {exc}'.lower()
    return any(
        marker in text
        for marker in (
            'timed out',
            'timeout',
            'ssl',
            'eof',
            'connection',
            'unreachable',
            'name or service',
            'network is unreachable',
        )
    )


def _canonical_web_url(url):
    parsed = urlparse(url)
    host = (parsed.hostname or '').lower()
    if host not in WEB_HOSTS:
        raise ValueError('Unexpected municipal web host')
    path = parsed.path or '/'
    return f'https://www.carlet.es{path}'


def _document_title(anchor):
    text = anchor.get_text(' ', strip=True)
    if text and text.lower() not in {'pdf', 'link', 'descarregar', 'descargar'}:
        return text
    item = anchor.find_parent('li')
    if item is not None:
        own = []
        for child in item.children:
            if getattr(child, 'name', None) in {'ol', 'ul'}:
                continue
            own.append(child.get_text(' ', strip=True) if hasattr(child, 'get_text') else str(child).strip())
        cleaned = re.sub(r'\(\s*pdf\s*\)', '', ' '.join(part for part in own if part), flags=re.I)
        cleaned = ' '.join(cleaned.split())
        if cleaned:
            return cleaned
    name = unquote(Path(urlparse(anchor.get('href') or '').path).name)
    return name or text or 'document'


def parse_web_page(html, page_url):
    """Extract planning links and PDF documents from one municipal page."""
    soup = BeautifulSoup(html, 'html.parser')
    node = soup.select_one('.node--view-mode-full')
    heading = ''
    documents = []
    node_id = None
    if node is not None:
        node_id = next((cls for cls in node.get('class', []) if cls.startswith('node--id-')), None)
        heading_node = node.find(['h1', 'h2'])
        heading = heading_node.get_text(' ', strip=True) if heading_node else ''
        seen = set()
        for anchor in node.select('a[href]'):
            href = anchor.get('href') or ''
            if '.pdf' not in href.lower():
                continue
            target = _canonical_web_url(urljoin(page_url, href))
            if target in seen:
                continue
            seen.add(target)
            documents.append({'titulo': _document_title(anchor), 'url': target})
    links = []
    for anchor in soup.select('a[href]'):
        href = urljoin(page_url, anchor['href'])
        parsed = urlparse(href)
        if (parsed.hostname or '').lower() not in WEB_HOSTS:
            continue
        if not WEB_PATH.search(parsed.path or ''):
            continue
        links.append(_canonical_web_url(href.split('#')[0]))
    return {
        'url': _canonical_web_url(page_url.split('#')[0]),
        'node_id': node_id,
        'titulo': heading,
        'documentos': documents,
        'links': list(dict.fromkeys(links)),
    }


def municipal_records(pages):
    """Turn municipal PGO pages into one record per documented instrument."""
    pgo_docs = []
    pgo_url = WEB_SEED
    instruments = {}
    for page in pages:
        docs = page.get('documentos') or []
        if not docs:
            continue
        path = urlparse(page['url']).path.lower()
        title = page.get('titulo') or ''
        if 'documents-eficacia' in path or 'documents-sense-eficacia' in path or 'documentos-eficacia' in path or 'documentos-sin-eficacia' in path:
            for doc in docs:
                blob = unquote(f"{doc['titulo']} {doc['url']}")
                if AUSIAS.search(blob):
                    key = 'pp-ii' if re.search(r'\bii\b', blob, re.I) else 'pp-i'
                    record = instruments.setdefault(key, {
                        'titulo': 'PP AUSIAS MARCH II' if key == 'pp-ii' else 'PP AUSIAS MARCH I',
                        'url': doc['url'],
                        'tipo': 'instrumento_planeamiento',
                        'documentos': [],
                        'origen': 'web_municipal_pgo',
                    })
                    record['documentos'].append(doc)
                else:
                    pgo_docs.append(doc)
                    pgo_url = page['url']
            continue
        if 'modificacio-puntual' in path or 'modificacion-puntual' in path:
            key = page.get('node_id') or page['url']
            record = instruments.setdefault(key, {
                'titulo': title or page['url'],
                'url': page['url'],
                'tipo': 'instrumento_planeamiento',
                'documentos': [],
                'origen': 'web_municipal_pgo',
            })
            record['documentos'].extend(docs)
    rows = []
    if pgo_docs:
        rows.append(_fallback_record(
            "Pla General d'Ordenació",
            pgo_url,
            pgo_docs,
            'instrumento_planeamiento',
            'web_municipal_pgo',
            WEB_SEED,
        ))
    for record in instruments.values():
        rows.append(_fallback_record(
            record['titulo'], record['url'], record['documentos'],
            record['tipo'], record['origen'], WEB_SEED,
        ))
    if not rows:
        raise ValueError('La web municipal no devolvió documentos de planeamiento de Carlet')
    return rows


def parse_gva_listing(html, base_url):
    entries = []
    for match in re.finditer(r'<a href="([^"]+)">([^<]+)</a>', html):
        href, label = match.group(1), unescape(match.group(2)).strip()
        if href.startswith('?') or label in {'Name', 'Nombre / Nom', '..'}:
            continue
        target = urljoin(base_url, href)
        if urlparse(target).hostname not in GVA_HOSTS:
            raise ValueError('Unexpected GVA listing host')
        entries.append({'titulo': label.rstrip('/'), 'url': target, 'folder': href.endswith('/')})
    return entries


def gva_records(instruments):
    rows = []
    for item in instruments:
        if not item.get('documentos'):
            continue
        rows.append(_fallback_record(
            item['titulo'], item['url'], item['documentos'],
            'instrumento_planeamiento', 'gva_reg_planeamiento', GVA_ROOT,
        ))
    if not rows:
        raise ValueError('El registro GVA no devolvió instrumentos de Carlet (INE 46085)')
    return rows


def _fallback_record(title, url, documents, tipo, origen, inventory_url):
    docs = list({d['url']: {'titulo': d['titulo'], 'url': d['url']} for d in documents}.values())
    if not title or not docs:
        raise ValueError('Fallback instrument requires a title and source documents')
    source = 'gva' if origen == 'gva_reg_planeamiento' else 'ayuntamiento'
    return {
        'id': 'carlet-plan-' + hashlib.sha256(url.encode()).hexdigest()[:16],
        'municipio': 'Carlet', 'codigo_ine': '46085', 'provincia': 'Valencia',
        'titulo': title, 'tipo': tipo, 'url': url,
        'source': source, 'origen': origen, 'inventory_url': inventory_url,
        'documentos': docs, 'publication_ready': False, 'geometry_status': 'unavailable',
    }


class CarletAyuntamientoAdapter(AyuntamientoAdapter):
    """Full refresh of two explicitly scoped current public inventories.

    config.capture_dir optionally stores the fetched HTML/XML for local review.
    Licences, other transparency branches and unavailable PGOU are not covered.
    If the electronic office cannot complete TLS or times out, the municipal
    PGO pages and the GVA planning registry are used instead.
    """

    def _fetch(self, session, url):
        response = session.get(url, timeout=40)
        response.raise_for_status()
        if urlparse(response.url).netloc != urlparse(ORIGIN).netloc:
            raise ValueError('Unexpected source redirect')
        if self.config.get('capture_dir'):
            capture = Path(self.config['capture_dir'])
            capture.mkdir(parents=True, exist_ok=True)
            name = hashlib.sha256(url.encode()).hexdigest()[:20] + '.html'
            (capture / name).write_text(response.text, encoding='utf-8')
        self.source_urls.add(response.url)
        return response

    def _folder(self, session, url):
        response = self._fetch(session, url)
        canonical = response.url
        if not re.fullmatch(r'/transparency/[\da-f-]{36}/', urlparse(canonical).path):
            raise ValueError('Folder did not resolve to a stable municipal URL')
        soup = BeautifulSoup(response.text, 'html.parser')
        entries = { (e['kind'], e['url']): e for e in parse_entries(soup, canonical) }
        # Gestíona uses a load-more button, not ordinary page-number links.
        for _ in range(100):
            more = soup.select_one('.more_results button')
            if more is None:
                break
            next_response = self._fetch(session, action_url(more, canonical))
            before = len(entries)
            if next_response.text.lstrip().startswith('<?xml'):
                merge_components(soup, next_response.text)
            else:
                soup = BeautifulSoup(next_response.text, 'html.parser')
            # New AJAX controls are relative to the root; resolve both forms
            # against the stable folder URL (../../ and ?x work at root too).
            for e in parse_entries(soup, canonical):
                entries[(e['kind'], e['url'])] = e
            if len(entries) == before and soup.select_one('.more_results button'):
                raise ValueError('Pagination made no progress')
        else:
            raise ValueError('Pagination exceeded safety bound; no partial output')
        if soup.select_one('a[rel=next], .pagination a[href], .paging a[href]'):
            raise ValueError('Unrecognized pagination; review before accepting partial coverage')
        return canonical, list(entries.values())

    def _sede_rows(self):
        self.source_urls = set()
        rows = []
        visited = set()
        excluded = []
        with requests.Session() as session:
            session.headers['User-Agent'] = USER_AGENT

            def walk(url, title=None, owner=None):
                canonical, entries = self._folder(session, url)
                if canonical in visited:
                    raise ValueError('Duplicate/cyclic inventory folder')
                visited.add(canonical)
                if len(visited) > 200:
                    raise ValueError('Inventory grew beyond reviewed scope')
                instrument = owner
                if title and INSTRUMENT.match(title) and owner is None:
                    instrument = {'title': title, 'url': canonical, 'documents': []}
                for entry in entries:
                    if entry['kind'] == 'folder':
                        walk(entry['url'], entry['titulo'], instrument)
                    elif entry['kind'] == 'document' and instrument:
                        instrument['documents'].append(entry)
                    else:
                        excluded.append(entry)
                if instrument is not None and owner is None:
                    if instrument['documents']:
                        rows.append(make_record(instrument['title'], canonical, instrument['documents']))
                    else:
                        excluded.append({'titulo': title, 'url': canonical, 'reason': 'empty instrument folder'})

            walk(PLANNING)
            walk(PAI, '7.10 PAI AUSIAS MARCH II UE-2')
        if not rows:
            raise ValueError('No documented planning instruments found')
        return rows, excluded

    def _get_web(self, session, url):
        response = session.get(url, timeout=40)
        response.raise_for_status()
        if (urlparse(response.url).hostname or '').lower() not in WEB_HOSTS:
            raise ValueError('Unexpected municipal web redirect')
        self.source_urls.add(response.url)
        return response

    def _municipal_web_rows(self, session):
        pending = [WEB_SEED]
        visited = set()
        pages = []
        seen_nodes = set()
        while pending:
            url = pending.pop(0)
            if url in visited:
                continue
            visited.add(url)
            if len(visited) > 40:
                raise ValueError('Municipal planning crawl exceeded safety bound')
            try:
                response = self._get_web(session, url)
            except requests.HTTPError as exc:
                status = getattr(exc.response, 'status_code', None)
                if status in {404, 410} and url != WEB_SEED:
                    continue
                raise
            parsed = parse_web_page(response.text, url)
            node_key = parsed['node_id'] or parsed['url']
            if parsed['documentos'] and node_key not in seen_nodes:
                seen_nodes.add(node_key)
                pages.append(parsed)
            for link in parsed['links']:
                if link not in visited:
                    pending.append(link)
        return municipal_records(pages)

    def _get_gva(self, session, url):
        response = session.get(url, timeout=40)
        response.raise_for_status()
        if (urlparse(response.url).hostname or '').lower() not in GVA_HOSTS:
            raise ValueError('Unexpected GVA redirect')
        self.source_urls.add(response.url)
        return response.content.decode('latin-1')

    def _gva_rows(self, session):
        root_html = self._get_gva(session, GVA_ROOT)
        instruments = []
        for entry in parse_gva_listing(root_html, GVA_ROOT):
            if entry['folder']:
                instruments.extend(self._gva_instruments(session, entry['url']))
        return gva_records(instruments)

    def _gva_instruments(self, session, url, prefix=''):
        html = self._get_gva(session, url)
        entries = parse_gva_listing(html, url)
        folders = [entry for entry in entries if entry['folder']]
        files = [entry for entry in entries if not entry['folder'] and entry['url'].lower().endswith('.pdf')]
        # Instrument folders are the named planning files under P. GENERAL.
        if prefix == '' and folders and not files and all(re.match(r'46085-\d+', folder['titulo']) for folder in folders):
            rows = []
            for folder in folders:
                rows.extend(self._gva_instruments(session, folder['url'], folder['titulo']))
            return rows
        documents = [{'titulo': item['titulo'], 'url': item['url']} for item in files]
        for folder in folders:
            documents.extend(self._gva_documents(session, folder['url']))
        title = prefix or url.rstrip('/').rsplit('/', 1)[-1]
        return [{'titulo': title, 'url': url, 'documentos': documents}]

    def _gva_documents(self, session, url):
        html = self._get_gva(session, url)
        documents = []
        for entry in parse_gva_listing(html, url):
            if entry['folder']:
                documents.extend(self._gva_documents(session, entry['url']))
            elif entry['url'].lower().endswith('.pdf'):
                documents.append({'titulo': entry['titulo'], 'url': entry['url']})
        return documents

    def _fallback_rows(self, exc):
        self.source_urls = set()
        rows = []
        errors = []
        with requests.Session() as session:
            session.headers['User-Agent'] = USER_AGENT
            try:
                rows.extend(self._municipal_web_rows(session))
            except (requests.RequestException, ValueError, TimeoutError, OSError) as web_exc:
                errors.append(f'web:{type(web_exc).__name__}: {web_exc}')
            try:
                rows.extend(self._gva_rows(session))
            except (requests.RequestException, ValueError, TimeoutError, OSError) as gva_exc:
                errors.append(f'gva:{type(gva_exc).__name__}: {gva_exc}')
        if not rows:
            raise ValueError(
                'Sede inalcanzable y sin fallback documentado de Carlet: ' + '; '.join(errors)
            ) from exc
        return rows, errors

    def backfill_proyectos(self, out_jsonl: Path):
        self.source_urls = set()
        fallback = None
        excluded = []
        try:
            rows, excluded = self._sede_rows()
            coverage = 'current_planning_and_pai_document_folders'
        except requests.HTTPError:
            raise
        except (requests.RequestException, TimeoutError, OSError) as exc:
            if not _site_unreachable(exc):
                raise
            rows, errors = self._fallback_rows(exc)
            fallback = {
                'fallback': 'municipal_tls',
                'municipal_error': f'{type(exc).__name__}: {exc}'[:300],
                'fallback_errors': errors,
            }
            coverage = (
                'web municipal del PGO y registro GVA INE 46085; '
                'la sede no completó TLS o agotó el timeout'
            )
        output = Path(out_jsonl)
        output.parent.mkdir(parents=True, exist_ok=True)
        temp = output.with_suffix(output.suffix + '.tmp')
        temp.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        temp.replace(output)
        result = {
            'count': len(rows), 'written': len(rows), 'rows': len(rows),
            'source_urls': sorted(self.source_urls),
            'excluded': excluded, 'coverage': coverage,
            'publication_ready': False,
        }
        if fallback:
            result.update(fallback)
        return result

    def update_proyectos(self, out_jsonl: Path, state_path: Path):
        return self.backfill_proyectos(out_jsonl)

    def backfill_licencias(self, out_jsonl: Path):
        raise NotImplementedError('Licences disabled: no verified grants inventory')

    def update_licencias(self, out_jsonl: Path, state_path: Path):
        return self.backfill_licencias(out_jsonl)
