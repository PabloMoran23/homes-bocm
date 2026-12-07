import tempfile
import unittest
from pathlib import Path
from urllib.request import Request

from municipio.adapters.torrente_de_cinca import TorrenteDeCincaAdapter
from municipio.gestiona_board import read_board

BOARD = "https://torrentedecinca.sedelectronica.es/board/"


def row(title, doc_id, category):
    return (f'<tr><td class="class_name">{title}</td>'
            f'<td class="class_boardCategory">{category}</td>'
            f'<td><a href="/preview-document/{doc_id}">Ver</a></td></tr>')


class TorrenteDeCincaAdapterTests(unittest.TestCase):
    def test_planning_record_and_disabled_licences_are_deterministic(self):
        first = TorrenteDeCincaAdapter.planning_rows()
        self.assertEqual(first, TorrenteDeCincaAdapter.planning_rows())
        self.assertEqual(first[0]["codigo_ine"], "22234")
        self.assertIn("archivoSIUa", first[0]["url"])
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "licencias.jsonl"
            result = TorrenteDeCincaAdapter("torrente-de-cinca").backfill_licencias(path)
            self.assertEqual(result["status"], "disabled")
            self.assertEqual(path.read_text(encoding="utf-8"), "")

    def test_shared_board_reader_collects_non_urbanism_and_next_page(self):
        ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"]
        pages = {
            BOARD: (f'<table>{row("Convocatoria de empleo público", ids[0], "Empleo Público")}</table>'
                    '<a class="more_results" href="javascript:wicketAjaxGet(\'/next\')">Más</a>'),
            "https://torrentedecinca.sedelectronica.es/next":
                f'<table>{row("Aprobación ordenanza", ids[1], "Normativa")}</table>',
        }
        visited = []
        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]
        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")


if __name__ == "__main__":
    unittest.main()
