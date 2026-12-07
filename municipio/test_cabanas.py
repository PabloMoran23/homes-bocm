"""Deterministic tests for Cabanas notice parsing and archive pagination."""
from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from municipio.adapters import cabanas
from municipio.gestiona_board import BoardResult


def _post(post_id, title, date_value, content="<p>Municipal notice</p>"):
    return {
        "id": post_id,
        "link": f"https://cabanas.gal/notice-{post_id}/",
        "date": date_value + "T10:00:00",
        "title": {"rendered": title},
        "content": {"rendered": content},
        "excerpt": {"rendered": ""},
    }


class CabanasNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        notice = cabanas.parse_bando(_post(77, "Bando sobre o peche da praia", "2021-06-02"))
        self.assertEqual(notice["titulo"], "Bando sobre o peche da praia")
        self.assertEqual(notice["fecha_publicacion"], "2021-06-02")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["url"], "https://cabanas.gal/notice-77/")

    def test_archive_pagination_collects_every_page(self):
        pages = []

        def fetch_page(page):
            pages.append(page)
            return ([_post(page, f"Bando {page}", f"2021-01-0{page}")], 2, 2)

        with patch.object(cabanas, "read_board", return_value=BoardResult("https://cabanas.sedelectronica.gal/board/", [], 0, False)):
            with patch.object(cabanas, "_fetch_page", side_effect=fetch_page):
                result = cabanas.CabanasAyuntamientoAdapter("cabanas").read_anuncios(
                    "https://cabanas.sedelectronica.gal/board/"
                )
        self.assertEqual(pages, [1, 2])
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
