from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-{document_id[:4]}</td>
<td class="class_folderName">Procedimiento de prueba</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Aviso publicado</td>
<td class="class_dateFrom">{date}</td>
<td><a href="https://yatova.sedelectronica.es/preview-document/{document_id}/">Documento</a></td></tr>'''


class YatovaGestionaBoardTests(unittest.TestCase):
    board_url = "https://yatova.sedelectronica.es/board/"

    def test_reads_non_urbanism_notice_and_next_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first_page = _row(first_id, "Bases convocatoria Auxiliar Administrativo", "Empleo", "03/12/2026") + '''
<a class="more_results" href="#" onclick="wicketAjaxGet('/board?3-1.0-1.1', null, null, null);return false">Más publicaciones</a>'''
        second_page = _row(second_id, "Aprobación inicial del presupuesto", "Hacienda", "02/12/2026")
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return first_page
            return second_page

        result = read_board(
            self.board_url,
            fetch=fake_fetch,
            sleep=lambda _: None,
            delay_s=0,
        )

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Bases convocatoria Auxiliar Administrativo")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación inicial del presupuesto")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://yatova.sedelectronica.es/preview-document/"))


if __name__ == "__main__":
    unittest.main()
