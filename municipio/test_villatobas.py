"""Deterministic tests for the Villatobas Gestiona notice board contract."""
from unittest import TestCase

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://villatobas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str, category: str, procedure: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">22/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicado en el tablón</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class VillatobasBoardTests(TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = _row(
            "f10a31dd-0123-4567-89ab-0123456789ab",
            "Convocatoria de empleo público",
            "04/12/2026",
            "Empleo",
            "Selección de personal",
        )
        [notice] = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["procedimiento"], "Selección de personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertTrue(notice["url"].startswith("https://villatobas.sedelectronica.es/"))

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first = (
            _row("f10a31dd-0123-4567-89ab-0123456789ab", "Bandos municipales",
                 "04/12/2026", "Bandos", "Bandos")
            + '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button></div>'''
        )
        second = (
            _row("a20b31dd-0123-4567-89ab-0123456789ab", "Convocatoria de empleo",
                 "03/12/2026", "Empleo", "Selección de personal")
            + _row("a20b31dd-0123-4567-89ab-0123456789ab", "Convocatoria de empleo",
                   "03/12/2026", "Empleo", "Selección de personal")
        )
        responses = iter((first, second))
        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo")

