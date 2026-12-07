from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.trasmiras import parse_planning_inventory


def _row(document_id: str, title: str, category: str, published: str,
         procedure: str = "Procedemento Xenérico", description: str = "Publicación municipal") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://trasmiras.sedelectronica.gal/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">{document_id[:4]}/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class TrasmirasNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        document_id = "06ccf059-48bf-43cd-93e1-08f65875a9a0"
        html = _row(
            document_id,
            "Termalismo IMSERSO 2027",
            "Bandos",
            "09/11/2026",
            procedure="Certificados ou Informes",
            description="Bando termalismo social",
        )
        records = parse_rows(html, "https://trasmiras.sedelectronica.gal/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["documento_id"], document_id)
        self.assertEqual(records[0]["titulo"], "Termalismo IMSERSO 2027")
        self.assertEqual(records[0]["categoria"], "Bandos")
        self.assertEqual(records[0]["procedimiento"], "Certificados ou Informes")
        self.assertEqual(records[0]["descripcion"], "Bando termalismo social")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-09")

    def test_reader_follows_each_exposed_wicket_page(self) -> None:
        board_url = "https://trasmiras.sedelectronica.gal/board/"
        ids = [
            "11111111-1111-4111-8111-111111111111",
            "22222222-2222-4222-8222-222222222222",
            "33333333-3333-4333-8333-333333333333",
        ]
        pages = {
            board_url: _row(ids[0], "Aviso municipal", "Anuncios", "06/12/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/page/2\')">Máis</a>',
            "https://trasmiras.sedelectronica.gal/page/2": _row(ids[1], "Acta municipal", "Outros", "06/12/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/page/3\')">Máis</a>',
            "https://trasmiras.sedelectronica.gal/page/3": _row(ids[2], "Bando municipal", "Bandos", "06/12/2026"),
        }
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board(board_url, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len(visited), 3)


class TrasmirasPlanningTests(unittest.TestCase):
    def test_inventory_preserves_all_exposed_plan_classes_and_dates(self) -> None:
        rows = parse_planning_inventory(
            {
                14: [{"id": "28151", "docnome": "PXOM Trasmiras", "figura": "PXOM", "fechaaddef": "2019-01-08", "fechadog": "2019-02-01"}],
                13: [{"id": "28667", "docnome": "PEID Vilaseca", "figura": "Plan especial", "fechaaddef": "2024-06-27", "fechadog": "2024-07-16", "fechabop": "2024-09-04"}],
                16: [{"id": "22705", "docnome": "Delimitación histórica", "figura": "Histórico", "fechaaddef": "1985-04-16"}],
                18: [{"id": "27797", "docnome": "Núcleo rural Escornabois", "figura": "Delimitación rural"}],
            }
        )
        self.assertEqual([row["id"] for row in rows], [
            "siotuga-32082-28151", "siotuga-32082-28667", "siotuga-32082-22705", "siotuga-32082-27797"
        ])
        self.assertEqual(rows[1]["fecha_bop"], "2024-09-04")
        self.assertIsNone(rows[3]["fecha_aprobacion"])


if __name__ == "__main__":
    unittest.main()
