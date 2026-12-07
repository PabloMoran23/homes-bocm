import json
import tempfile
import unittest
from pathlib import Path

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.liendo import parse_planning_inventory


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción de ' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class LiendoAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row("12345678-1234-1234-1234-123456789012", "Bando de prueba", "Bandos", "06/12/2026")
        rows = parse_rows(page, "https://liendo.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["url"], "https://liendo.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789012")

    def test_managed_board_reader_traverses_multiple_pages(self):
        first = _row("12345678-1234-1234-1234-123456789012", "Bando", "Bandos", "06/12/2026")
        first += '<a class="more_results" wicketAjaxGet("/next");>Mostrar más</a>'
        second = _row("22345678-1234-1234-1234-123456789012", "Anuncio de padrón", "Anuncios", "05/12/2026")
        second += '<a class="more_results" wicketAjaxGet("/last");>Mostrar más</a>'
        last = _row("32345678-1234-1234-1234-123456789012", "Convocatoria", "Empleo Público", "04/12/2026")
        pages = iter([first, second, last])
        result = read_board("https://liendo.sedelectronica.es/board/", fetch=lambda request: next(pages),
                            delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)

    def test_planning_inventory_keeps_official_pdf_links(self):
        page = '''<h1>Plan General</h1>
        <a href="/wp-content/uploads/2024/02/T3_NORMATIVA_p.pdf">3. Normativa</a>
        <a href="/wp-content/uploads/2024/02/o1.1-clasificacion.pdf">Clasificación</a>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "39036")
        self.assertEqual(len(rows[0]["documentos"]), 2)
        self.assertTrue(all(doc["url"].startswith("https://aytoliendo.org/") for doc in rows[0]["documentos"]))


if __name__ == "__main__":
    unittest.main()
