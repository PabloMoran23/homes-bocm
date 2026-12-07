from __future__ import annotations

import unittest

from municipio.adapters.soba import SobaAyuntamientoAdapter, parse_municipal_archive, parse_sede_home
from municipio.gestiona_board import read_board


class SobaArchiveTests(unittest.TestCase):
    def test_archive_keeps_non_urbanism_notice_and_absolute_attachment(self):
        page = '''<table class="views-table"><tr class="views-row views-row-first">
          <td class="views-field-title"><a href="https://soba.sedelectronica.es/board">Ver Tablón de anuncios de la Sede Electrónica Municipal</a></td>
          <td class="views-field-field-adjunto"><a href="/sites/default/files/bandos/acceso.pdf">Acceso</a></td>
        </tr><tr class="views-row odd">
          <td class="views-field-title">CIERRE TEMPORAL DE LAS OFICINAS MUNICIPALES</td>
          <td class="views-field-field-adjunto"><a href="/sites/default/files/bandos/cierre.pdf">Bando PDF</a></td>
        </tr><tr class="even">
          <td class="views-field-title">Aviso de actividad municipal</td>
          <td class="views-field-field-adjunto"><a href="/sites/default/files/bandos/aviso.pdf">Aviso PDF</a></td>
        </tr></table>'''
        rows = parse_municipal_archive(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "CIERRE TEMPORAL DE LAS OFICINAS MUNICIPALES")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.soba.es/sites/default/files/bandos/cierre.pdf")
        self.assertTrue(rows[0]["id"].startswith("soba-web-"))

    def test_archive_preserves_dates_printed_in_source_pdfs(self):
        page = '''<table class="views-table"><tr class="even">
          <td class="views-field-title">BANDO</td>
          <td class="views-field-field-adjunto"><a href="/sites/default/files/bandos/BANDO%20CIERRE%20TEMPORAL%20OFICINAS-1.pdf">BANDO CIERRE TEMPORAL OFICINAS-1.pdf</a></td>
        </tr></table>'''
        row = parse_municipal_archive(page)[0]
        self.assertEqual(row["fecha_documento"], "2021-12-22")

    def test_planning_dates_are_only_from_feed_fields(self):
        rows = SobaAyuntamientoAdapter.parse_planning({"features": [{"attributes": {
            "CodINE": "39083", "FigUrbVig_Des": "Normas Subsidiarias", "Fecha_AD": 668995200000,
            "Fecha_BOC": 670550400000, "Org_Comp_AD": "CROTU",
        }}]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "1991-03-15")
        self.assertEqual(rows[0]["fecha_publicacion"], "1991-04-02")

    def test_sede_home_listing_uses_stable_document_identity(self):
        doc_id = "3eca3b1b-dbd7-47dc-a6bc-31209685dc17"
        page = f'<a title="Obra de camino" href="/preview-document/{doc_id}">Documento</a>'
        rows = parse_sede_home(page)
        self.assertEqual(rows[0]["documento_id"], doc_id)
        self.assertEqual(rows[0]["url"], f"https://soba.sedelectronica.es/preview-document/{doc_id}")


class GestionaPaginationTests(unittest.TestCase):
    @staticmethod
    def row(doc_id: str, title: str) -> str:
        return f'''<tr><td class="class_name"><a href="https://soba.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
        <td class="class_folderCode">A/{doc_id[:2]}</td><td class="class_folderName">General</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
        <td class="class_dateFrom">01/02/2026</td></tr>'''

    def test_reader_visits_second_page_and_unions_rows(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = ("<table>" + self.row(first_id, "Bando municipal") + "</table>"
                 "<a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('../?p=2')\">Más</a>")
        second = "<ajax-response><component id=\"id11\"><![CDATA[<table>" + self.row(second_id, "Anuncio de personal") + "</table>]]></component></ajax-response>"
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board("https://soba.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando municipal", "Anuncio de personal"})
        self.assertEqual({row["fecha_publicacion"] for row in result.anuncios}, {"2026-02-01"})


if __name__ == "__main__":
    unittest.main()
