from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://torrecillasdelatiesa.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, description: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">14/04/2026</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class TorrecillasGestionaReaderTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        doc_id = "d880e111-d2e5-4642-a85a-a9c075c67366"
        parsed = parse_rows(
            row(doc_id, "EDICTO", "Bandos", "BANDO SOBRE PROHIBICIÓN APARCAMIENTO EN VADOS"),
            BOARD,
        )
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["categoria"], "Bandos")
        self.assertEqual(parsed[0]["descripcion"], "BANDO SOBRE PROHIBICIÓN APARCAMIENTO EN VADOS")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-04-14")
        self.assertEqual(
            parsed[0]["url"],
            f"https://torrecillasdelatiesa.sedelectronica.es/preview-document/{doc_id}",
        )

    def test_reader_visits_next_page_and_deduplicates_result(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first_page = (
            '<table>' + row(first_id, "Bando local", "Bandos", "Aviso municipal") + '</table>'
            '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        last_page = (
            row(second_id, "Anuncio de empleo", "Empleo", "Lista de personas admitidas")
            +
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        responses = iter((first_page, last_page))
        requested = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("/next", requested[1])
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Bandos", "Empleo"})


if __name__ == "__main__":
    unittest.main()
