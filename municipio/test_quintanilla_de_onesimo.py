"""Deterministic parser and pagination checks for Quintanilla de Onésimo."""
import unittest
from urllib.request import Request

from municipio.adapters.quintanilla_de_onesimo import parse_plau_records, parse_preview_attachments
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, date: str, category: str = "Empleo") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Convocatoria</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class QuintanillaNoticeReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "02/12/2026")
        rows = parse_rows(page, "https://quintanilladeonesimo.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_shared_reader_follows_multiple_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        page1 = (
            _row(first_id, "Aprobación presupuestaria", "02/12/2026", "Presupuesto")
            + '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        page2 = '<ajax-response>' + _row(second_id, "Convocatoria de empleo", "26/11/2026") + '</ajax-response>'
        requested = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return page1 if len(requested) == 1 else page2

        result = read_board(
            "https://quintanilladeonesimo.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aprobación presupuestaria", "Convocatoria de empleo"})

    def test_plau_records_preserve_published_metadata(self):
        page = '''<h1>Listado de Documentos QUINTANILLA DE ONÉSIMO Código INE: 47129</h1>
        <table><tr><td>PU</td><td>ED</td><td>11/08/2023</td><td>01/08/2023</td>
        <td><img alt="Documento histórico"/>ESTUDIO DE DETALLE EN CALLE MATADERO Nº 13</td><td>
        <a href="/PlanPublica/ldoc_files.do?cDocId=299242">Ficheros</a></td></tr></table>'''
        rows = parse_plau_records(page)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["fecha_publicacion"], "2023-08-11")
        self.assertEqual(row["fecha_acuerdo"], "2023-08-01")
        self.assertEqual(row["procedimiento_original"], "ED")
        self.assertEqual(row["documento_id"], "299242")
        self.assertTrue(row["historico"])

    def test_preview_pdf_is_retained_as_attachment(self):
        page = '<iframe title="Documento publicado" src="/preview/pdf/token.pdf"></iframe>'
        files = parse_preview_attachments(page, "https://quintanilladeonesimo.sedelectronica.es/preview-document/id")
        self.assertEqual(files, [{
            "titulo": "Documento publicado",
            "url": "https://quintanilladeonesimo.sedelectronica.es/preview/pdf/token.pdf",
        }])


if __name__ == "__main__":
    unittest.main()
