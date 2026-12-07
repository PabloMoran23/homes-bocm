import unittest

from municipio.adapters.camprodon import PLANNING_URL, RPUC_URL, parse_planning
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncis") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://camprodon.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procediment genèric</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">02/12/2026</td>
    </tr>'''


class CamprodonAdapterTests(unittest.TestCase):
    def test_planning_record_uses_verified_dossier_and_no_inferred_date(self):
        html = f'<a href="{RPUC_URL}">PGOU Text refós modificacions fins desembre 2014</a>'
        rows = parse_planning(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], PLANNING_URL)
        self.assertEqual(rows[0]["url_documento"], RPUC_URL)
        self.assertIsNone(rows[0]["fecha"])
        self.assertIsNone(rows[0]["geometry"])

    def test_planning_parser_rejects_missing_official_dossier(self):
        with self.assertRaises(ValueError):
            parse_planning('<a href="https://example.org">PGOU</a>')

    def test_non_urbanism_notice_preserves_source_fields(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Convocatòria extraordinària del Ple")
        rows = parse_rows(html, "https://camprodon.eadministracio.cat/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["procedimiento"], "Procediment genèric")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_shared_reader_collects_all_rows_across_multiple_pages(self):
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Resolució municipal")
            + '</tbody></table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Més</a>'
        )
        second = '<table><tbody>' + _row(
            "22222222-2222-4222-8222-222222222222", "Convocatòria de subvenció"
        ) + "</tbody></table>"
        responses = iter([first, second])
        result = read_board(
            "https://camprodon.eadministracio.cat/board/",
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Resolució municipal", "Convocatòria de subvenció"})


if __name__ == "__main__":
    unittest.main()
