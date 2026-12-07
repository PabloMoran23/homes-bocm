from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.sant_julia_del_llor_i_bonmati import (
    BOARD_ID,
    BOARD_HOME,
    SantJuliaDelLlorIBonmatiAdapter,
    parse_notice_page,
)


class _Response:
    def __init__(self, value=None, text=""):
        self.value = value
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


def _item(number: int, title: str, date: str):
    return {
        "id_edicte": f"{BOARD_ID}_{number}", "titol": title, "descripcio": title,
        "data_publicacio": date, "data_retirada": None, "tags": [],
        "classificacions": [
            {"concepte": "Matèries", "categoria": "Govern", "subcategoria": None, "tipus": 2},
            {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci", "tipus": 1},
        ],
    }


class _PagedSession:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.visited_pages = []

    def get(self, url, **kwargs):
        if url == BOARD_HOME:
            return _Response(text="public eTauler")
        if "/api/edictes?page=" in url:
            page = int(url.split("page=", 1)[1].split("&", 1)[0])
            self.visited_pages.append(page)
            return _Response({"totalEdictes": 3, "edictes": self.pages[page]})
        if "/api/edictes/" in url:
            edict_id = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
            item = next(item for rows in self.pages.values() for item in rows if item["id_edicte"] == edict_id)
            return _Response({**item, "documents": [], "adjunts": []})
        raise AssertionError(url)


class SantJuliaAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_date(self):
        item = _item(123, "Convocatòria de sessió ordinària del Ple", "2026-11-19")
        result = parse_notice_page({"edictes": [item]})
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["titulo"], "Convocatòria de sessió ordinària del Ple")
        self.assertEqual(result[0]["categoria"], "Govern")
        self.assertEqual(result[0]["procedimiento"], "Anunci")
        self.assertEqual(result[0]["fecha_publicacion"], "2026-11-19")
        self.assertIsNone(result[0]["fecha_fin"])
        self.assertTrue(result[0]["url"].startswith("https://"))

    def test_reader_visits_every_page_and_returns_union(self):
        items = [
            _item(1, "Acord de Junta de Govern", "2026-11-19"),
            _item(2, "Borsa de treball temporal", "2026-11-18"),
            _item(3, "Aprovació inicial d'una ordenança", "2026-11-17"),
        ]
        pages = {0: items[:2], 1: items[2:]}
        adapter = SantJuliaDelLlorIBonmatiAdapter("sant-julia-del-llor-i-bonmati")
        adapter.session = _PagedSession(pages)
        with patch("municipio.adapters.sant_julia_del_llor_i_bonmati.BOARD_PAGE_SIZE", 2):
            result = adapter.read_anuncios(BOARD_HOME)
        self.assertEqual(adapter.session.visited_pages, [0, 1])
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[-1]["documento_id"], f"{BOARD_ID}_3")
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)


if __name__ == "__main__":
    unittest.main()
