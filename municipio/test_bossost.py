import unittest

from municipio.adapters.bossost import collect_pages, parse_notice


class BossostBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category(self):
        listing = {
            "id_edicte": "101",
            "titol": "Convocatòria de sessió plenària",
            "descripcio": "Convocatòria de sessió plenària ordinària",
            "data_publicacio": "2026-10-29",
            "classificacions": [
                {"concepte": "Tipus de documents", "categoria": "Convocatòria", "subcategoria": None}
            ],
        }
        row = parse_notice(listing)
        self.assertEqual(row["id"], "bossost-etauler-2505950006-101")
        self.assertEqual(row["fecha_publicacion"], "2026-10-29")
        self.assertEqual(row["categoria"], listing["classificacions"])
        self.assertIn("Convocatòria", row["titulo"])

    def test_reads_every_unfiltered_page(self):
        calls = []

        def fake_fetch(url):
            calls.append(url)
            if "page=0" in url:
                return {
                    "totalEdictes": 11,
                    "edictes": [
                        {"id_edicte": str(number), "titol": "Anunci d'ocupació"}
                        for number in range(10)
                    ],
                }
            if "page=1" in url:
                return {
                    "totalEdictes": 11,
                    "edictes": [{"id_edicte": "10", "titol": "Edicte urbanístic"}],
                }
            raise AssertionError(f"Unexpected page URL: {url}")

        rows, pages, truncated = collect_pages(fake_fetch)
        self.assertEqual([row["id_edicte"] for row in rows], [str(number) for number in range(11)])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
