"""Deterministic parser and pagination tests for Fogars de la Selva."""
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.fogars_de_la_selva import (
    API_URL,
    ENS_CODE,
    crawl_pages,
    iso_date,
    parse_notice,
)


class FogarsNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_metadata(self):
        item = {
            "id_edicte": "9988",
            "titol": "Borsa de treball d'auxiliar administratiu",
            "descripcio": "Bases i convocatòria per a la borsa de treball.",
            "data_publicacio": "2026-03-02",
            "data_retirada": "2026-03-16",
        }
        detail = {
            **item,
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal", "tipus": 2},
                {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci", "tipus": 1},
            ],
            "documents": [{"uuidEdicte": "doc-uuid", "uuidDiligencia": "diligence-uuid"}],
        }
        row = parse_notice(item, detail)
        self.assertEqual(row["titulo"], item["titol"])
        self.assertEqual(row["fecha_publicacion"], "2026-03-02")
        self.assertEqual(row["fecha_fin"], "2026-03-16")
        self.assertEqual(row["categoria"], ["Recursos Humans / Dotació de personal"])
        self.assertEqual(len(row["clasificaciones_originales"]), 2)
        self.assertEqual(row["documentos"][0]["url"], f"{API_URL}/documents/doc-uuid/info?ens={ENS_CODE}")
        self.assertTrue(row["url"].startswith("https://tauler.seu-e.cat/detall?"))

    def test_crawl_visits_every_page_and_deduplicates(self):
        first_items = [
            {"id_edicte": "1", "titol": "Avis de tall d'aigua", "data_publicacio": "2026-01-03"},
        ]
        second_items = [
            {"id_edicte": "1", "titol": "Duplicate"},
            {"id_edicte": "2", "titol": "Aprovació inicial pressupost"},
        ]
        pages = {
            1: {"totalPages": 2, "totalEdictes": 2, "edictes": first_items},
            2: {"totalPages": 2, "totalEdictes": 2, "edictes": second_items},
        }
        visited_pages = []
        def fake_fetch(url, _body):
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                visited_pages.append(page)
                return pages[page]
            nid = parsed.path.rsplit("/", 1)[-1]
            return {"id_edicte": nid, "titol": "detail " + nid, "classificacions": []}

        result = crawl_pages(fake_fetch, api_url="https://unit.test/api", ens_code="test-ens")
        self.assertEqual(visited_pages, [1, 2])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2"})

    def test_date_parser_does_not_invent_invalid_dates(self):
        self.assertEqual(iso_date("2026-11-05"), "2026-11-05")
        self.assertEqual(iso_date("05/11/2026"), "2026-11-05")
        self.assertIsNone(iso_date("11/31/2026"))
        self.assertIsNone(iso_date(None))


if __name__ == "__main__":
    unittest.main()
