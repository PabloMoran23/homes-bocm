import json
import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.sant_pere_pescador import SantPerePescadorAdapter, capture_board, parse_rss


def rss(items, total, start):
    entries = "".join(
        f"<item><title>{title}</title><link>https://tauler.seu-e.cat/detall?idEns=1717880001&amp;idEdicte={rid}</link>"
        f"<description>{description}</description><guid>https://tauler.seu-e.cat/detall?idEns=1717880001&amp;idEdicte={rid}</guid>"
        f"<dc:date>2026-02-03T10:00:00Z</dc:date></item>"
        for rid, title, description in items
    )
    return (f'<rss xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><channel>'
            f'<opensearch:totalResults>{total}</opensearch:totalResults><opensearch:startIndex>{start}</opensearch:startIndex>'
            f'{entries}</channel></rss>').encode()


class SantPerePescadorTests(unittest.TestCase):
    def test_rss_keeps_non_urbanism_notice_and_date(self):
        rows, total, start = parse_rss(rss([
            ("1717880001_1", "Convocatòria de personal", "Bases del procés selectiu")
        ], 1, 1))
        self.assertEqual((total, start), (1, 1))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatòria de personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-03")
        self.assertIn("Convocatòria", rows[0]["titulo"])

    def test_capture_visits_all_rss_pages_and_deduplicates(self):
        first = [(f"1717880001_{i}", f"Avís {i}", "Contingut") for i in range(100)]
        second = [("1717880001_100", "Edicte de via pública", "Ocupació de via pública")]
        calls = []

        def fake_fetch(url, **kwargs):
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path == "/api/rss":
                page = int(parse_qs(parsed.query)["page"][0])
                return rss(first, 101, 1) if page == 1 else rss(second, 101, 2)
            if parsed.path.endswith("/evidencia"):
                return b'<Evidencia><Parametre nom="EXPEDIENT">X2026000001</Parametre><Parametre nom="FITXER">anunci.pdf</Parametre></Evidencia>'
            record_id = parsed.path.rsplit("/", 1)[-1]
            detail = {
                "titol": "Edicte de via pública" if record_id.endswith("_100") else "Avís",
                "descripcio": "Ocupació de via pública",
                "data_publicacio": "03/02/2026",
                "data_retirada": "10/02/2026",
                "classificacions": [{"concepte": "Matèries", "categoria": "Via pública", "subcategoria": "Ocupació de la via pública"}],
                "documents": [], "adjunts": [],
            }
            return json.dumps(detail).encode()

        result = capture_board(fetch=fake_fetch, delay_s=0)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 101)
        self.assertEqual(sum(1 for url in calls if "/api/rss?" in url), 2)
        final = next(row for row in result.anuncios if row["documento_id"] == "1717880001_100")
        self.assertEqual(final["fecha_publicacion"], "2026-02-03")
        self.assertEqual(final["fecha_fin"], "2026-02-10")
        self.assertEqual(final["categoria"], "Via pública")
        self.assertEqual(final["expediente"], "X2026000001")
        self.assertEqual(final["archivo_publicado"], "anunci.pdf")
        self.assertTrue(final["id"].startswith("seue-tauler-"))

    def test_planning_record_keeps_source_date_without_assigning_date_semantics(self):
        rows, total = SantPerePescadorAdapter.parse_planning_page({
            "totals": 1,
            "llistat": [{
                "codi": "123", "municipi": "Sant Pere Pescador",
                "nomComplet": "2024 / 0123 / G", "instrumentca": "Pla especial",
                "tema": "Pla especial de prova", "vigencia": "SI",
                "data": "2024-01-18 00:00:00.0", "dataAprovacio": None,
                "dataPublicacio": None,
            }],
        })
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["data_registro"], "2024-01-18")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertIsNone(rows[0]["fecha_aprob"])
        self.assertIsNone(rows[0]["geometry"])
        self.assertTrue(rows[0]["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
