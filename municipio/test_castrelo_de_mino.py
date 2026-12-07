from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.castrelo_de_mino import parse_board_page, parse_planning_json, read_board


def board_page(document_id: str, title: str, *, next_url: str | None = None) -> str:
    next_link = f'<a rel="next" href="{next_url}">Seguinte</a>' if next_url else ""
    return f'''<!doctype html><html><body>
      <table class="table AdvertisementBoardListPanel"><tbody>
        <tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
          <td class="class_folderCode">EXP-2026/4</td>
          <td class="class_folderName">Selección de persoal</td>
          <td class="class_boardCategory">Emprego Público</td>
          <td class="class_description">Aviso de convocatoria municipal</td>
          <td class="class_dateFrom">10/11/2026</td></tr>
      </tbody></table>{next_link}</body></html>'''


class CastreloBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self) -> None:
        page = board_page("69bbe5a9-6c8d-4a5d-b103-706b77f97181", "Convocatoria de emprego")
        rows, links, has_board, empty = parse_board_page(page)
        self.assertTrue(has_board)
        self.assertFalse(empty)
        self.assertEqual(links, [])
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Convocatoria de emprego")
        self.assertEqual(notice["categoria"], "Emprego Público")
        self.assertEqual(notice["procedimiento"], "Selección de persoal")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-10")
        self.assertEqual(notice["url"], "https://castrelo.sedelectronica.gal/preview-document/69bbe5a9-6c8d-4a5d-b103-706b77f97181")
        self.assertEqual(notice["adjuntos"][0]["url"], notice["url"])

    def test_follows_all_explicit_pages_and_deduplicates(self) -> None:
        first_id = "69bbe5a9-6c8d-4a5d-b103-706b77f97181"
        second_id = "fc28ec96-3692-4d8b-ae64-464a413a5dfe"
        pages = {
            "https://example.test/board/": board_page(first_id, "Employment notice", next_url="?page=2"),
            "https://example.test/board/?page=2": board_page(second_id, "Tax notice"),
        }
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            if "/preview-document/" not in request.full_url:
                visited.append(request.full_url)
            else:
                return "<html>document preview without an embedded attachment</html>"
            return pages[request.full_url]

        result = read_board("https://example.test/board/", fetch=fake_fetch)
        self.assertEqual(visited, list(pages))
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Employment notice", "Tax notice"])

    def test_parses_siOTUGA_dates_without_inventing_other_dates(self) -> None:
        payload = '[{"id":"28430","docnome":"PGOM","figura":"Plan Xeral","fechaaddef":"2022-01-27","fechabop":"2022-07-09","fechadog":null}]'
        rows = parse_planning_json(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "2022-01-27")
        self.assertEqual(rows[0]["fecha_publicacion"], "2022-07-09")
        self.assertIsNone(rows[0]["fecha_dog"])
        self.assertIsNone(rows[0]["lat"])
        self.assertIsNone(rows[0]["lon"])


if __name__ == "__main__":
    unittest.main()
