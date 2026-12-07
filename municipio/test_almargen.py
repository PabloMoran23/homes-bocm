from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://almargen.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str, description: str = "") -> str:
    return f"""<tr>
      <td class="class_name"><a href="https://almargen.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{doc_id[:8]}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>"""


class AlmargenBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_pagination(self) -> None:
        first_id = "89dbc187-0725-41ed-8db1-bd9e2e4ac320"
        second_id = "87c4a917-0b87-4a03-9a09-a2fd1010aafa"
        first = row(first_id, "Bases Concurso Belenes 2026", "02/12/2026")
        first += '<a class="more_results" onclick="wicketAjaxGet(\'/next?page=2\')">Más</a>'
        second = row(second_id, "Cobranza de tasas de vados 2026", "10/11/2026", "Tributos municipales")
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested[0], BOARD)
        self.assertIn("/next?page=2", requested[1])
        notice = next(item for item in result.anuncios if item["titulo"].startswith("Cobranza"))
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["descripcion"], "Tributos municipales")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-10")
        self.assertTrue(notice["url"].startswith("https://almargen.sedelectronica.es/preview-document/"))

    def test_parses_representative_non_urbanism_notice(self) -> None:
        # A representative official board row: tax collection is not urbanism.
        html = row(
            "87c4a917-0b87-4a03-9a09-a2fd1010aafa",
            "Anuncio Cobranza en Voluntaria Tasas Entrada de Vehículos y Vados 2026",
            "10/11/2026",
            "Anuncio Cobranza en Voluntaria Tasas Entrada de Vehículos y Vados 2026",
        )
        result = read_board(BOARD, fetch=lambda _: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-10")


if __name__ == "__main__":
    unittest.main()
