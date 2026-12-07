"""Deterministic tests for Hervás's shared Gestiona notice-board capture."""
import unittest

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, published: str) -> str:
    return f'''
    <tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Otros</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Aviso público</td>
    <td class="class_dateFrom">{published}</td>
    <td><a href="/preview-document/{document_id}">Documento</a></td></tr>
    '''


class HervasGestionaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        board_url = "https://hervas.sedelectronica.es/board/"
        ids = (
            "11111111-1111-4111-8111-111111111111",
            "22222222-2222-4222-8222-222222222222",
        )
        first = (
            '<table><tbody>'
            + _row(ids[0], "Lista de empleo", "Empleo Público", "08/10/2026")
            + '</tbody></table>'
            + '<a id="pager" class="more_results" '
              'onclick="wicketAjaxGet(\'/next-page\', this)">Más</a>'
        )
        second = (
            '<ajax-response>'
            '<component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component>'
            '<component id="rows"><![CDATA['
            + _row(ids[1], "Aprobación de padrón", "Anuncios", "07/10/2026")
            + ']]></component></ajax-response>'
        )
        pages = {board_url: first, "https://hervas.sedelectronica.es/next-page": second}
        visited = []

        def fake_fetch(request):
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board(board_url, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [board_url, "https://hervas.sedelectronica.es/next-page"])
        employment = next(row for row in result.anuncios if row["documento_id"] == ids[0])
        self.assertEqual(employment["categoria"], "Empleo Público")
        self.assertEqual(employment["fecha_publicacion"], "2026-10-08")
        self.assertTrue(employment["id"].startswith("gestiona-"))


if __name__ == "__main__":
    unittest.main()
