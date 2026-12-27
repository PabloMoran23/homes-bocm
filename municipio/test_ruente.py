from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from municipio.adapters.ruente import RuenteAyuntamientoAdapter
from municipio.gestiona_board import board_url_for
from municipio.manifest import load_yaml


POSTS = [
    {
        "id": 1,
        "date": "2026-02-16T10:00:00",
        "link": "https://ruente.es/base-de-datos-de-areas-degradadas-del-municipio-de-ruente/",
        "title": {"rendered": "Base de datos de áreas degradadas del municipio de Ruente"},
        "content": {"rendered": "<p>Ordenación territorial y urbanismo.</p>"},
    },
    {
        "id": 2,
        "date": "2025-07-15T10:00:00",
        "link": "https://ruente.es/obras-nuevas-y-de-mejora-de-las-infraestructuras-agrarias-2025/",
        "title": {"rendered": "Obras nuevas y de mejora de las infraestructuras agrarias 2024-2025"},
        "content": {"rendered": "<p>Proyecto de infraestructuras.</p>"},
    },
    {
        "id": 3,
        "date": "2024-01-10T10:00:00",
        "link": "https://ruente.es/fiestas/",
        "title": {"rendered": "Programa de fiestas"},
        "content": {"rendered": "<p>Gymkana y fiestas.</p>"},
    },
]


class RuenteAdapterTests(unittest.TestCase):
    def _adapter(self) -> RuenteAyuntamientoAdapter:
        return RuenteAyuntamientoAdapter("ruente", {"request_delay_s": 0})

    def test_collect_wp_posts_uses_one_listing(self) -> None:
        adapter = self._adapter()
        urls: list[str] = []

        def fake_fetch_json(url: str):
            urls.append(url)
            query = parse_qs(urlparse(url).query)
            self.assertNotIn("categories", query)
            self.assertNotIn("search", query)
            self.assertEqual(query.get("_fields"), ["id,date,link,title,content"])
            return POSTS

        with patch.object(adapter, "_fetch_json", side_effect=fake_fetch_json):
            first = adapter._collect_wp_posts()
            second = adapter._collect_wp_posts()

        self.assertEqual(len(urls), 1)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 3)
        self.assertEqual(first[0]["titulo"], POSTS[0]["title"]["rendered"])

    def test_wp_timeout_does_not_abort_collection(self) -> None:
        adapter = self._adapter()
        with patch.object(adapter, "_fetch_json", side_effect=TimeoutError("timed out")):
            self.assertEqual(adapter._collect_wp_posts(), [])

    def test_wfs_timeout_returns_no_sectors(self) -> None:
        adapter = self._adapter()
        with patch.object(adapter, "_fetch", side_effect=TimeoutError("timed out")):
            self.assertEqual(adapter._collect_wfs_proyectos(), [])

    def test_proyectos_keep_urban_posts_when_wp_responds(self) -> None:
        adapter = self._adapter()
        with tempfile.TemporaryDirectory() as tmp, patch.object(
            adapter, "_fetch_json", return_value=POSTS
        ), patch.object(adapter, "_collect_wfs_proyectos", return_value=[]):
            out = Path(tmp) / "proyectos.jsonl"
            stats = adapter.backfill_proyectos(out)
            rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]

        titles = {row["titulo"] for row in rows}
        self.assertGreaterEqual(stats["rows"], 2)
        self.assertIn("Base de datos de áreas degradadas del municipio de Ruente", titles)
        self.assertNotIn("Programa de fiestas", titles)
        self.assertTrue(any(row.get("origen") == "aucan_planeamiento" for row in rows))

    def test_manifest_skips_unreachable_sede_board(self) -> None:
        raw = load_yaml(Path("data/municipios/ruente/manifest.yaml"))
        self.assertIs(raw.get("anuncios", {}).get("enabled"), False)
        self.assertIsNone(board_url_for(raw))


if __name__ == "__main__":
    unittest.main()
