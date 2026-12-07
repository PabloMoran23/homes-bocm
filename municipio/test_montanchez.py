from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td><td><a href="/preview-document/{doc_id}">ver</a></td>
<td class="class_folderName">{procedure}</td><td class="class_boardCategory">{category}</td>
<td class="class_dateFrom">{date}</td></tr>'''


class MontanchezGestionaTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_catalog_fields(self) -> None:
        doc_id = "a52ebf6e-f205-4fe4-8fe0-ac49ead8188c"
        page = _row(
            doc_id,
            "BANDO SOBRE CENSO ELECTORAL",
            "Elecciones",
            "Bandos",
            "23/09/2026",
        )
        result = read_board(
            "https://montanchez.sedelectronica.es/board/",
            fetch=lambda _request: page,
            sleep=lambda _seconds: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "BANDO SOBRE CENSO ELECTORAL")
        self.assertEqual(notice["procedimiento"], "Elecciones")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["fecha_publicacion"], "2026-09-23")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_second_page(self) -> None:
        first_id = "a52ebf6e-f205-4fe4-8fe0-ac49ead8188c"
        second_id = "b52ebf6e-f205-4fe4-8fe0-ac49ead8188c"
        first = (
            _row(first_id, "ANUNCIO DE PRESUPUESTO", "Presupuestos", "Presupuesto", "01/10/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = _row(second_id, "BANDO DE FIESTAS", "Bandos", "Bandos", "02/10/2026")
        responses = iter((first, second))
        requested: list[str] = []

        def fetch(request):
            requested.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://montanchez.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _seconds: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested[1], "https://montanchez.sedelectronica.es/next-page")
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
