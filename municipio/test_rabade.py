import unittest

from municipio.adapters.rabade import (
    BOARD_URL,
    PLANNING_ID,
    PLANNING_URL,
    RabadeAyuntamientoAdapter,
    parse_board_page,
)


def notice(title, uuid, next_link=""):
    pager = f'<a class="next" href="{next_link}">Seguinte</a>' if next_link else ""
    return f'''<html><table class="AdvertisementBoardListPanel"><tbody>
      <tr><td class="class_name"><a title="{title}" href="/preview-document/{uuid}">{title}</a></td>
      <td class="class_folderCode">99/2026</td><td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso municipal</td>
      <td class="class_dateFrom">02/12/2026</td></tr>
      </tbody></table>{pager}</html>'''


class RabadeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_official_link(self):
        doc_id = "196b8e75-08f5-488a-8f02-4be93df0e316"
        html = notice("Convocatoria de sesión plenaria", doc_id)
        rows, next_url, table_seen = parse_board_page(html, BOARD_URL)
        self.assertTrue(table_seen)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "rabade-sede-" + doc_id)
        self.assertEqual(row["titulo"], "Convocatoria de sesión plenaria")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["url"], "https://rabade.sedelectronica.gal/preview-document/" + doc_id)

    def test_follows_all_pages_and_deduplicates(self):
        first = notice("Edicto de exposición da conta xeral", "196b8e75-08f5-488a-8f02-4be93df0e316", "/board?page=2")
        second = notice("Anuncio de axudas", "87951577-5ee1-497a-8da9-25b889eccb6e")

        class FixtureAdapter(RabadeAyuntamientoAdapter):
            def __init__(self):
                super().__init__("rabade")
                self.visited = []

            def _fetch(self, url, opener):
                self.visited.append(url)
                if url == BOARD_URL:
                    return first
                if url == "https://rabade.sedelectronica.gal/board?page=2":
                    return second
                raise AssertionError("unexpected URL: " + url)

        adapter = FixtureAdapter()
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(adapter.visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], [
            "Edicto de exposición da conta xeral", "Anuncio de axudas",
        ])

    def test_planning_feed_record_keeps_unknown_dates_and_geometry_empty(self):
        feed = f'''<table><tr><td>{PLANNING_ID}</td><td>Plan xeral de ordenación municipal do concello de Rábade</td>
        <td>Plan Xeral de Ordenación Municipal</td><td><a href="{PLANNING_URL}?id=2568">Ver proxecto</a></td><td></td></tr></table>'''
        rows = RabadeAyuntamientoAdapter.parse_planning_feed(feed)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], PLANNING_ID)
        self.assertIsNone(rows[0]["fecha"])
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertIsNone(rows[0]["geometry"])


if __name__ == "__main__":
    unittest.main()
