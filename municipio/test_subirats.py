from __future__ import annotations

import json
import unittest
from email.message import Message
from unittest.mock import patch

from municipio.adapters.subirats import (
    BOARD_URL,
    SubiratsAyuntamientoAdapter,
    parse_municipal_info_page,
    parse_tauler_page,
)


def notice(ident: str, title: str, state: str = "ACTIU") -> dict:
    return {
        "id_edicte": ident,
        "titol": title,
        "descripcio": "Publicació municipal",
        "data_publicacio": "2026-11-06",
        "data_retirada": "2026-12-11",
        "tags": [state],
        "classificacions": [{"concepte": "Matèries", "categoria": "Població",
                             "subcategoria": "Padró d'habitants", "tipus": 2}],
    }


class SubiratsParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_source_metadata(self):
        rows = parse_tauler_page({"edictes": [notice("12345", "Avís de padró municipal")]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "subirats-etauler-12345")
        self.assertIn("Padró d'habitants", rows[0]["categoria"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-06")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-11")

    def test_dedicated_municipal_mirror_retains_bop_link_and_date(self):
        page = ('<ul><li><article><h2>Expedient en informació pública</h2>'
                '<a href="https://bop.diba.cat/anunci/1234567">Edicte (06/11/2026)</a>'
                '</article></li></ul>')
        rows = parse_municipal_info_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-06")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://bop.diba.cat/anunci/1234567")

    def test_reads_all_reported_pages(self):
        calls = []

        def fake_json(url: str, *, data=None):
            calls.append(url)
            page = int(url.split("page=")[1].split("&")[0])
            rows = [notice("active-1", "Aprovació d'un padró")] if page == 0 else [
                notice("historic-2", "Bàndol municipal antic", "HISTORIC")
            ]
            return {"currentPage": page, "totalPages": 2, "totalEdictes": 2, "edictes": rows}

        class FakeResponse:
            headers = Message()
            def __enter__(self): return self
            def __exit__(self, *args): return None
            def read(self, size=-1): return b"<html><body>No hi ha altres edictes</body></html>"

        adapter = SubiratsAyuntamientoAdapter("subirats")
        with patch("municipio.adapters.subirats._read_json", side_effect=fake_json), \
             patch("municipio.adapters.subirats.urlopen", return_value=FakeResponse()):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertEqual(len(calls), 2)
        self.assertTrue(any("page=0" in url for url in calls))
        self.assertTrue(any("page=1" in url for url in calls))
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"active-1", "historic-2"})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)


if __name__ == "__main__":
    unittest.main()
