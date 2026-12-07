from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.el_palau_d_anglesola import (
    ENS_CODE,
    _etauler_notice,
    read_etauler_archive,
)


def _entry(number: int) -> dict:
    return {
        "id_edicte": str(1000 + number),
        "titol": "Exposició pública del pressupost" if number == 0 else f"Anunci municipal {number}",
        "descripcio": "Exposició pública del pressupost municipal" if number == 0 else f"Descripció {number}",
        "data_publicacio": "2025-03-01",
        "data_retirada": "2025-03-20",
        "tags": ["HISTORIC"],
        "classificacions": [{"concepte": "Tipus de documents", "categoria": "Edicte"}],
    }


class ElPalauDAnglesolaTests(unittest.TestCase):
    def test_notice_keeps_non_urbanism_category_and_explicit_dates(self):
        item = _entry(0)
        detail = {
            **item,
            "classificacions": [
                {"concepte": "Tipus de documents", "categoria": "Edicte"},
                {"concepte": "Procedència", "categoria": "Interna - Àrea de gestió"},
            ],
            "documents": [{"uuidEdicte": "abc-123", "uuidDiligencia": "def-456"}],
            "adjunts": [],
            "referencies": [],
        }
        row = _etauler_notice(item, detail)
        self.assertEqual(row["categoria"], "Edicte")
        self.assertEqual(row["procedimiento"], "Interna - Àrea de gestió")
        self.assertEqual(row["fecha_publicacion"], "2025-03-01")
        self.assertEqual(row["fecha_fin"], "2025-03-20")
        self.assertEqual(len(row["adjuntos"]), 2)
        self.assertTrue(row["url"].startswith("https://"))

    def test_archive_visits_second_page_and_returns_stable_ids(self):
        calls = []

        def fake_get_json(url: str) -> dict:
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path.endswith("/api/edictes"):
                query = parse_qs(parsed.query)
                page = int(query["page"][0])
                start = page * 10
                return {"totalEdictes": 11, "edictes": [_entry(i) for i in range(start, min(start + 10, 11))]}
            edicte_id = parsed.path.rsplit("/", 1)[-1]
            item = _entry(int(edicte_id) - 1000)
            return {
                **item,
                "classificacions": item["classificacions"],
                "documents": [],
                "adjunts": [],
                "referencies": [],
            }

        first = read_etauler_archive(get_json=fake_get_json)
        second = read_etauler_archive(get_json=fake_get_json)
        self.assertEqual(len(first.anuncios), 11)
        self.assertFalse(first.truncated)
        self.assertEqual(first.clicks, 1)
        self.assertEqual([row["id"] for row in first.anuncios], [row["id"] for row in second.anuncios])
        self.assertEqual(first.anuncios[-1]["documento_id"], "1010")
        page_urls = [url for url in calls if urlparse(url).path.endswith("/api/edictes")]
        self.assertEqual(sum("page=1" in url for url in page_urls), 2)
        self.assertTrue(all(f"ens={ENS_CODE}" in url for url in page_urls))

    def test_missing_page_sets_truncated(self):
        def incomplete(url: str) -> dict:
            if urlparse(url).path.endswith("/api/edictes"):
                page = int(parse_qs(urlparse(url).query)["page"][0])
                return {"totalEdictes": 11, "edictes": [_entry(i) for i in range(10)] if page == 0 else []}
            item = _entry(0)
            return {**item, "documents": [], "adjunts": [], "referencies": []}

        result = read_etauler_archive(get_json=incomplete)
        self.assertEqual(len(result.anuncios), 10)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
