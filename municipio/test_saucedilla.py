import unittest
from urllib.request import Request
from unittest.mock import patch

from municipio.adapters.saucedilla import (
    MIRROR_URL,
    SaucedillaAyuntamientoAdapter,
    parse_mirror_detail,
    parse_mirror_listing,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_description">Descripción</td>'
        f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>'
    )


class SaucedillaAdapterTests(unittest.TestCase):
    def test_notice_archive_keeps_non_urbanism_notices_and_follows_pages(self):
        first = '''<html><div class="card"><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/101">Ayudas al estudio</a></div>
        <a rel="next" href="/tablon-de-anuncios?p=2">Siguiente</a></html>'''
        second = '''<html><div class="card"><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/102">Convocatoria de empleo público</a></div></html>'''
        rows1, next_url = parse_mirror_listing(first)
        rows2, no_next = parse_mirror_listing(second, next_url)
        self.assertEqual(next_url, MIRROR_URL + "?p=2")
        self.assertIsNone(no_next)
        self.assertEqual([r["titulo"] for r in rows1 + rows2], ["Ayudas al estudio", "Convocatoria de empleo público"])

    def test_gestiona_shared_reader_visits_second_ajax_page(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Concesión de ayudas") + '</table>'
            '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        )
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Aviso de corte de agua") + '</table>'
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board("https://saucedilla.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso de corte de agua")
        self.assertEqual(len(seen), 2)

    def test_mirror_detail_extracts_documented_date_and_attachment(self):
        page = '''<div class="asset-full-content"><h1>BOP-2026-5568 Ayudas</h1>
        <p>29 noviembre 2026</p><p>Bases de ayudas al estudio.</p>
        <a href="https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-5568">PDF</a></div>'''
        record = parse_mirror_detail(page, "https://www.saucedilla.es/item", title="BOP-2026-5568 Ayudas", document_id="7")
        self.assertEqual(record["fecha_publicacion"], "2026-11-29")
        self.assertEqual(record["referencia_externa"], "BOP-2026-5568")
        self.assertEqual(record["adjuntos"][0]["url"], "https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-5568")

    def test_adapter_unions_active_board_and_mirror(self):
        from municipio.gestiona_board import BoardResult

        board = BoardResult("https://saucedilla.sedelectronica.es/board/", [{
            "id": "gestiona-id", "titulo": "Anuncio en el tablón municipal",
            "descripcion": "BOP-2026-5568 Convocatoria de ayudas al suministro eléctrico en viviendas 2026",
            "url": "https://saucedilla.sedelectronica.es/preview-document/1",
        }], clicks=1, truncated=False)
        adapter = SaucedillaAyuntamientoAdapter("saucedilla", {"http_get": lambda *a, **k: None})
        listing = '<a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/201">BOP-2026-5568 - EXTRACTO - Ayudas al suministro eléctrico en viviendas 2026</a>'
        detail = '<div class="asset-full-content">Ayudas al suministro eléctrico en viviendas 2026. 1 enero 2026 <a href="https://bop.dip-caceres.es/file.pdf">PDF</a></div>'

        class Response:
            def __init__(self, text, url):
                self.text, self.url = text, url
            def raise_for_status(self):
                pass

        def get(url, **kwargs):
            return Response(listing if url == MIRROR_URL else detail, url)

        adapter._get = get
        with patch("municipio.adapters.saucedilla.read_board", return_value=board):
            result = adapter.read_anuncios("https://saucedilla.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["espejo_url"], "https://www.saucedilla.es/tablon-de-anuncios/-/asset_publisher/x/content/id/201")
        self.assertTrue(result.anuncios[0]["adjuntos"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
