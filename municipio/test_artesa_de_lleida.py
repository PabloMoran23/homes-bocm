from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from municipio.adapters.artesa_de_lleida import (
    ArtesaDeLleidaAdapter,
    parse_tauler_page,
)
from municipio.gestiona_board import BoardResult


class ArtesaDeLleidaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = ArtesaDeLleidaAdapter("artesa-de-lleida", config={"tauler_base_url": "https://tauler.seu-e.cat"})

    def test_parser_keeps_non_urbanism_notice_and_original_category(self):
        page = {
            "totalEdictes": 1,
            "edictes": [{
                "id_edicte": "1001",
                "titol": "Llistat provisional de candidats a jurat popular",
                "descripcio": "Publicació del llistat",
                "data_publicacio": "2026-11-09",
                "data_retirada": "27/11/2026",
                "classificacions": [{"concepte": "Tipus de documents", "categoria": "Altres", "subcategoria": None, "tipus": 1}],
                "tags": ["HISTORIC"],
            }],
        }
        row = parse_tauler_page(page)[0]
        self.assertEqual(row["titulo"], "Llistat provisional de candidats a jurat popular")
        self.assertEqual(row["categoria"], "Altres")
        self.assertEqual(row["procedimiento"], "Tipus de documents")
        self.assertEqual(row["fecha_publicacion"], "2026-11-09")
        self.assertEqual(row["fecha_fin"], "2026-11-27")
        self.assertTrue(row["url"].startswith("https://"))

    def test_reader_visits_all_pages_and_deduplicates_union(self):
        first_page = [
            {"id_edicte": str(1001 + index), "titol": f"Anunci general {index}", "classificacions": [], "tags": []}
            for index in range(10)
        ]
        first_page[0]["titol"] = "Oferta pública de feina"
        second_page = [
            {"id_edicte": "1011", "titol": "Convocatòria de ple", "classificacions": [], "tags": []},
            {"id_edicte": "1012", "titol": "Avís de sessió", "classificacions": [], "tags": []},
        ]
        payloads = {
            0: {"totalEdictes": 12, "edictes": first_page},
            1: {"totalEdictes": 12, "edictes": second_page},
        }
        visited = []

        def fetch_json(url):
            visited.append(url)
            if "/api/edictes/" in url:
                return {"referencies": [], "documents": [], "adjunts": []}
            page = int(url.split("page=")[1].split("&", 1)[0])
            return payloads[page]

        shared = BoardResult(
            board_url="https://artesadelleida.eadministracio.cat/board/",
            anuncios=[{"id": "from-gestiona", "titulo": "Oferta pública de feina"}],
            clicks=0,
            truncated=False,
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            result = self.adapter.read_anuncios(
                shared.board_url,
                fetch_json=fetch_json,
                shared_reader=lambda *_args, **_kwargs: shared,
                sleep=lambda _delay: None,
                evidence_dir=Path(temp_dir),
            )
            self.assertTrue((Path(temp_dir) / "tauler_pages.json").exists())
        self.assertEqual(sum("page=" in url for url in visited), 2)
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "from-gestiona", *{f"aoc-etau-2503340003-{1001 + i}" for i in range(10)},
            "aoc-etau-2503340003-1011", "aoc-etau-2503340003-1012",
        })
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
