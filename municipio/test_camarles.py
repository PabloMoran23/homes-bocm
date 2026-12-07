"""Deterministic parser and pagination regression for Camarles e-TAULER."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.camarles import BOARD_URL, CamarlesAyuntamientoAdapter


class _Response:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class CamarlesBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        # A jobs notice on the first page and a municipal subsidy notice on
        # page two guard against topic filtering and single-page regressions.
        listings = {
            0: [{"id_edicte": "100", "titol": "Bases de selecció de personal",
                 "descripcio": "Borsa de treball", "data_publicacio": "2026-12-01",
                 "data_retirada": "2027-01-01", "tags": ["ACTIU"]}],
            1: [{"id_edicte": "99", "titol": "Convocatòria de subvencions esportives",
                 "descripcio": "Ajuts a entitats esportives", "data_publicacio": "2026-11-20",
                 "data_retirada": "2026-12-20", "tags": ["HISTORIC"]}],
        }

        def fake_get(url, *, params=None, **kwargs):
            if url.endswith("/edictes"):
                page = int(params["page"])
                return _Response({"edictes": listings[page], "totalPages": 2, "totalEdictes": 2})
            if "/edictes/" in url:
                ident = url.rsplit("/", 1)[-1]
                row = next(items[0] for items in listings.values() if items[0]["id_edicte"] == ident)
                return _Response({**row, "classificacions": [], "referencies": [], "documents": [], "adjunts": []})
            raise AssertionError(f"Unexpected source request: {url}")

        adapter = CamarlesAyuntamientoAdapter("camarles", config={"max_pages": 5})
        with patch("municipio.adapters.camarles.requests.get", side_effect=fake_get) as get:
            result = adapter.read_anuncios(BOARD_URL)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(any("subvencions esportives" in row["titulo"] for row in result.anuncios))
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "aoc-etaule-4390390004-100", "aoc-etaule-4390390004-99",
        })
        self.assertEqual(get.call_count, 4)

    def test_notice_parser_preserves_explicit_dates_and_source_url(self):
        row = {
            "id_edicte": "7", "titol": "Aprovació inicial del POUM",
            "data_publicacio": "05/12/2026", "data_retirada": "20/12/2026",
            "tags": ["ACTIU"],
        }
        adapter = CamarlesAyuntamientoAdapter("camarles")
        with patch("municipio.adapters.camarles.requests.get") as get:
            get.side_effect = [
                _Response({"edictes": [row], "totalPages": 1, "totalEdictes": 1}),
                _Response({**row, "classificacions": [], "referencies": [], "documents": [], "adjunts": []}),
            ]
            result = adapter.read_anuncios(BOARD_URL)
        notice = result.anuncios[0]
        self.assertEqual(notice["fecha_publicacion"], "2026-12-05")
        self.assertEqual(notice["fecha_fin"], "2026-12-20")
        self.assertIn("idEdicte=7", notice["url"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
