import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(document_id, title, procedure, category, date):
    return (
        '<table><tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + document_id + '">documento</a></td>'
        '</tr></table>'
    )


class ChellaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_catalog_fields(self):
        page = _row(
            "91d7f9d2-b5b6-464a-889d-c14bc71dced9",
            "anuncio BOP definitiva", "Modificaciones Presupuestarias", "Anuncios", "04/12/2026",
        )
        row = parse_rows(page, "https://chella.sedelectronica.es/board/")[0]
        self.assertEqual(row["titulo"], "anuncio BOP definitiva")
        self.assertEqual(row["procedimiento"], "Modificaciones Presupuestarias")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["url"], "https://chella.sedelectronica.es/preview-document/91d7f9d2-b5b6-464a-889d-c14bc71dced9")

    def test_reads_all_pages_from_gestona_more_publications_control(self):
        first = _row("91d7f9d2-b5b6-464a-889d-c14bc71dced9", "Aviso", "General", "Anuncios", "04/12/2026")
        first += '<div class="more_results" id="id15"><button onclick="wicketAjaxGet(\'?x=page2\')">Más publicaciones</button></div>'
        second = _row("aaa3b80d-7930-40a3-915e-f132b73e298b", "Edicto", "Elecciones", "Anuncios", "20/11/2026")
        seen = []

        def fetch(request: Request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board("https://chella.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("?x=page2", seen[1])


if __name__ == "__main__":
    unittest.main()
