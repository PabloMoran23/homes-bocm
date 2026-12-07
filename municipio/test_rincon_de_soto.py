from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://rincondesoto.sedelectronica.es/board/"


def _row(doc_id: str, title: str, expediente: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://rincondesoto.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


def _page(*rows: str, more: bool = False) -> str:
    pager = '''<div class="more_results" id="id1c"><button onclick="wicketAjaxGet('../?page=2',null,null)">Mostrar más</button></div>''' if more else ""
    return '<table>' + ''.join(rows) + '</table>' + pager


class RinconDeSotoBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_includes_non_urbanism_notices(self):
        first = _page(
            _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo temporal", "123/2026", "Empleo público", "02/12/2026"),
            more=True,
        )
        second = _page(
            _row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "124/2026", "Normativa", "03/12/2026"),
        )
        requests: list[str] = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo temporal")
        self.assertEqual(employment["categoria"], "Empleo público")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["expediente"], "123/2026")
        self.assertTrue(employment["url"].startswith("https://rincondesoto.sedelectronica.es/preview-document/"))
        self.assertTrue(employment["id"].startswith("gestiona-"))


if __name__ == "__main__":
    unittest.main()
