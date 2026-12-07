"""Deterministic contract tests for the Cortegada notice board."""

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cortegada.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
      <td class="class_folderCode">149/2026</td>
      <td class="class_folderName">Seleccións de Persoal e Provisións de Postos</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Convocatoria pública municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def page(record: str, callback: str = "") -> str:
    more = f'''<div class="more_results" id="id26"><a onclick="wicketAjaxGet('{callback}')">Mostrar más</a></div>''' if callback else ""
    return f"<html><table>{record}</table>{more}</html>"


class CortegadaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_fields(self):
        record = row("2eb8b648-1f93-4cdf-88e6-e1a61bb8d1d1", "Convocatoria de emprego", "Anuncios", "13/11/2026")
        [notice] = parse_rows(page(record), BOARD)
        self.assertEqual(notice["titulo"], "Convocatoria de emprego")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Seleccións de Persoal e Provisións de Postos")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-13")
        self.assertEqual(notice["expediente"], "149/2026")
        self.assertEqual(notice["url"], "https://cortegada.sedelectronica.es/preview-document/2eb8b648-1f93-4cdf-88e6-e1a61bb8d1d1")

    def test_reader_follows_show_more_and_returns_both_pages(self):
        first = page(row("2eb8b648-1f93-4cdf-88e6-e1a61bb8d1d1", "Primeira", "Anuncios", "13/11/2026"), "/ajax/page/2")
        second = "<ajax-response>" + row(
            "83277b86-e360-4a2d-b10b-6e4313d405e5", "Certificado de acordo", "Orzamento", "01/12/2026"
        ) + "</ajax-response>"
        responses = iter((first, second))
        requests = []

        def fake_fetch(request):
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(requests[1].get_header("Wicket-ajax"))
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Anuncios", "Orzamento"})


if __name__ == "__main__":
    unittest.main()
