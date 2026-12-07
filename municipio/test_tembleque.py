from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="https://tembleque.sedelectronica.es/preview-document/{doc_id}"
    title="{title}">{title}</a></td><td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td><td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de prueba</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class TemblequeBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self) -> None:
        first = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Exposición lista definitiva candidato a jurado",
            "Public announcements", "Procedimiento Genérico", "14/01/2025",
        ) + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\',null)">Mostrar más</a>'
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222",
            "Acta pleno 20110621", "Governing Bodies",
            "Expediente de Convocatoria de Sesión del Pleno", "27/06/2011",
        ) + '</table>'
        pages = [first, second]
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return pages.pop(0)

        result = read_board(
            "https://tembleque.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        non_urbanism = by_title["Exposición lista definitiva candidato a jurado"]
        self.assertEqual(non_urbanism["categoria"], "Public announcements")
        self.assertEqual(non_urbanism["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2025-01-14")
        self.assertEqual(
            by_title["Acta pleno 20110621"]["fecha_publicacion"], "2011-06-27"
        )
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
