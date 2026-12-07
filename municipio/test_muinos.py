"""Deterministic tests for the shared Gestiona reader used by Muíños."""
from __future__ import annotations

import unittest

from municipio.adapters.muinos import build_project_rows, parse_notice_archive_page, parse_notice_gallery
from municipio.gestiona_board import read_board


BOARD = "https://concellomuinos.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, category: str, day: int) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-{doc_id}</td>
<td class="class_folderName">Exposición pública</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Aviso municipal</td>
<td class="class_dateFrom">{day:02d}/03/2026</td>
<td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class MuinosBoardReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        # A finance notice is deliberately unrelated to urbanism: the board
        # capture must not filter it by subject or category.
        page = _row("11111111-1111-4111-8111-111111111111", "Padrón de auga", "Facenda pública", 5)
        html = f'<table>{page}</table>'

        from municipio.gestiona_board import parse_rows
        records = parse_rows(html, BOARD)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Padrón de auga")
        self.assertEqual(records[0]["categoria"], "Facenda pública")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-03-05")
        self.assertEqual(records[0]["expediente"], "EXP-11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages_and_deduplicates(self):
        first = f'''<table>{_row("11111111-1111-4111-8111-111111111111", "Padrón de auga", "Facenda pública", 5)}</table>
<a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar máis</a>'''
        second = f'''<ajax-response><component id="id">{_row("22222222-2222-4222-8222-222222222222", "Bases dunha bolsa", "Emprego", 6)}</component></ajax-response>'''
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(requests, [BOARD, "https://concellomuinos.sedelectronica.gal/next-page"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Padrón de auga", "Bases dunha bolsa"})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)

    def test_archive_parser_keeps_non_urbanism_document(self):
        page = '''<div data-testid="mesh-container-content">
<div><p>Facenda pública</p></div>
<div><h6>Aprobación do padrón municipal da auga</h6></div>
<div><a href="/_files/ugd/30b4d6_notice.pdf" title="20240305_Outros_Anuncio.pdf">PDF</a></div>
</div>'''
        rows = parse_notice_archive_page(page, "https://www.concellomuinos.com/avisos")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "20240305_Outros_Anuncio.pdf")
        self.assertEqual(rows[0]["procedimiento"], "Facenda pública")
        self.assertEqual(rows[0]["categoria"], "Outros")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-05")
        self.assertEqual(rows[0]["url_documento"], "https://www.concellomuinos.com/_files/ugd/30b4d6_notice.pdf")

    def test_gallery_parser_uses_official_heading_and_flags_unloaded_slides(self):
        page = '''<div data-testid="mesh-container-content">
<h6>Bandos | Anuncios</h6>
<div data-testid="slide-show-gallery">press to zoom 1/2
<img src="https://static.wixstatic.com/media/notice-a.png/v1/fill/w_20,h_20.png" />
</div></div>'''
        rows, incomplete = parse_notice_gallery(page, "https://www.concellomuinos.com/noticias")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos | Anuncios")
        self.assertEqual(rows[0]["url_documento"], "https://static.wixstatic.com/media/notice-a.png")
        self.assertTrue(incomplete)

    def test_planning_inventory_preserves_explicit_dates_and_filters_scope(self):
        territorial = [{
            "id": "357", "nome": "Directrices", "figura": "Directrices de ordenación",
            "estado": "vixente", "data_ad": "2011-02-10", "data_ad_dog": "2011-02-22",
            "ambitos": ["32051 Muíños"],
        }, {"id": "999", "nome": "Other municipality", "ambitos": ["32050 Monterrei"]}]
        municipal = [{
            "id": "27645", "docnome": "Plan Xeral", "figura": "Plan Xeral",
            "fechaaddef": "2012-06-15", "fechadog": "2012-06-29",
        }]
        details = {"27645": {"datos_xerais": {"filesroot": "documentos/urbanismo/", "folder": "MUINOS"},
                              "elementos": [{"componentes": [{"pathesperado": "plan.pdf", "descripcion": "Plan PDF"}]}]}}

        rows = build_project_rows(territorial, municipal, details)

        self.assertEqual({row["id"] for row in rows}, {"muinos-siotuga-iot-357", "muinos-siotuga-doc-27645"})
        plan = next(row for row in rows if row["siotuga_id"] == "27645")
        self.assertEqual(plan["fecha_aprob"], "2012-06-15")
        self.assertEqual(plan["fecha_publicacion"], "2012-06-29")
        self.assertIsNone(plan["lat"])
        self.assertEqual(plan["adjuntos"][0]["url"], "https://siotuga.xunta.gal/siotuga/documentos/urbanismo/MUINOS/documents/plan.pdf")


if __name__ == "__main__":
    unittest.main()
