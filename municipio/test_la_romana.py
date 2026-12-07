"""Deterministic tests for La Romana's official source configuration."""
import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.la_romana import parse_planning_inventory


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://laromana.sedelectronica.es/preview-document/{doc_id}">{title}</a>'
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/02/2025</td></tr>'
    )


class LaRomanaAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_attachment_links(self):
        html = """
        <html><h1>Plan General</h1><a href="/wp-content/uploads/2025/03/plan.pdf">Archivo aquí</a></html>
        """
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "03114")
        self.assertEqual(rows[0]["documentos"][0]["url"],
                         "https://aytolaromana.es/wp-content/uploads/2025/03/plan.pdf")

    def test_non_urbanism_notice_is_kept_across_pages(self):
        first = (
            '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Edicto electoral", "Padrón")
            + '</tbody></table><a class="more_results" href="/next" '
              'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            '<table><tbody>' + _row("22222222-2222-4222-8222-222222222222", "Bases empleo", "Ocupación pública")
            + '</tbody></table>]]></component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://laromana.sedelectronica.es/board/", fetch=fetch,
                            delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        electoral = next(row for row in result.anuncios if row["titulo"] == "Edicto electoral")
        self.assertEqual(electoral["categoria"], "Padrón")
        self.assertEqual(electoral["fecha_publicacion"], "2025-02-01")


if __name__ == "__main__":
    unittest.main()
