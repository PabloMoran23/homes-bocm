from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.vilar_de_barrio import parse_planning_rows


BOARD = "https://vilardebarrio.sedelectronica.gal/board"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">11/2026</td><td class="class_folderName">Procedemento Xenérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">{title}</td>
    <td class="class_dateFrom">16/11/2026</td></tr>'''


class VilarDeBarrioBoardTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_with_source_metadata(self):
        # This is a notice visible in the official board, and is intentionally
        # outside urbanism: a municipal tax collection notification.
        html = _row("a7fea95a-4151-43fa-a23f-262c289c60b7",
                    "Anuncio de notificación de título ejecutivo y providencia de apremio")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://vilardebarrio.sedelectronica.gal/preview-document/a7fea95a-4151-43fa-a23f-262c289c60b7")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(rows[0]["expediente"], "11/2026")

    def test_shared_reader_follows_more_results_pages(self):
        first = (_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo") +
                 '<a class="more_results" onclick="wicketAjaxGet(\'?page-token=2\')">Mostrar más</a>')
        second = _row("00000000-0000-0000-0000-000000000002", "Aprobación de ordenanza")
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios},
                         {"Convocatoria de empleo", "Aprobación de ordenanza"})

    def test_planning_inventory_preserves_types_and_only_documented_dates(self):
        rows = parse_planning_rows({
            14: [{"id": "26824", "docnome": "Plan municipal", "figura": "PXOM",
                 "fechaaddef": "2009-06-18", "fechabop": "2009-08-18", "fechadog": "2009-07-02"}],
            13: [{"id": "27917", "docnome": "Plan especial", "figura": "Plan Especial",
                 "fechaaddef": "2014-03-13", "fechabop": None, "fechadog": "2014-06-06"}],
            16: [], 18: None,
        })
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_aprob"], "2009-06-18")
        self.assertEqual(rows[0]["fecha_publicacion_dog"], "2009-07-02")
        self.assertEqual(rows[1]["fecha_publicacion"], "2014-06-06")
        self.assertIsNone(rows[1]["fecha_publicacion_bop"])


if __name__ == "__main__":
    unittest.main()
