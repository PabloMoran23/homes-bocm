import unittest
from urllib.parse import parse_qs, urlsplit

from municipio.adapters.la_vall_de_bianya import (
    BOARD_URL,
    collect_notices,
    parse_evidence,
    parse_listing_page,
)


class ETaulerParserTests(unittest.TestCase):
    def test_listing_preserves_non_urbanism_notice_and_explicit_dates(self):
        payload = {
            "currentPage": 0,
            "totalPages": 1,
            "edictes": [{
                "id_edicte": "1720820002_123",
                "titol": "Convocatòria de plaça de secretaria-intervenció",
                "descripcio": "Bases de la convocatòria pública",
                "data_publicacio": "2026-03-04",
                "data_retirada": None,
                "tags": ["ACTIU"],
                "classificacions": [{"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Oferta pública"}],
            }],
        }
        rows, current, total = parse_listing_page(payload, BOARD_URL)
        self.assertEqual((current, total), (0, 1))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "etauler-1720820002-1720820002_123")
        self.assertEqual(rows[0]["titulo"], "Convocatòria de plaça de secretaria-intervenció")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertIsNone(rows[0]["fecha_fin"])

    def test_collect_reads_every_page_and_deduplicates(self):
        pages = {
            0: {"currentPage": 0, "totalPages": 2, "edictes": [self.item("a"), self.item("b")]},
            1: {"currentPage": 1, "totalPages": 2, "edictes": [self.item("b"), self.item("c")]},
        }
        visited = []

        def fake_json(url):
            parsed = urlsplit(url)
            query = parse_qs(parsed.query)
            visited.append(url)
            if parsed.path.endswith("/api/edictes"):
                return pages[int(query.get("page", ["0"])[0])]
            if "/api/edictes/" in parsed.path:
                ident = parsed.path.rsplit("/", 1)[-1]
                return {
                    "id_edicte": ident, "titol": "Notice " + ident,
                    "descripcio": "Detall original", "data_publicacio": "04/03/2026",
                    "data_retirada": None, "tags": ["HISTORIC"],
                    "classificacions": [{"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"}],
                    "documents": [], "adjunts": [],
                }
            self.fail("unexpected API URL: " + url)

        result = collect_notices(BOARD_URL, get_json=fake_json, get_text=lambda url: "<Evidencia />")
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"a", "b", "c"})
        self.assertEqual(sum("/api/edictes?" in url for url in visited), 2)

    def test_evidence_keeps_document_expediente_and_filename(self):
        xml = '''<Evidencia xmlns="urn:test"><Parametre nom="EXPEDIENT">X2026000123</Parametre>
        <Parametre nom="FITXER">bases.pdf</Parametre><Parametre nom="FITXER-RESUM">unused</Parametre></Evidencia>'''
        self.assertEqual(parse_evidence(xml), {"expediente": "X2026000123", "archivo": "bases.pdf"})

    def test_detail_denial_keeps_listing_metadata_and_marks_partial(self):
        payload = {
            "currentPage": 0,
            "totalPages": 1,
            "edictes": [{
                "id_edicte": "1720820002_old",
                "titol": "Aprovació d'una ordenança fiscal",
                "descripcio": "Anunci municipal",
                "data_publicacio": "2018-10-23",
                "tags": ["HISTORIC"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Econòmics"}],
            }],
        }

        def fake_json(url):
            if "/api/edictes?" in url:
                return payload
            raise OSError("official detail endpoint denied access")

        xml = '<Evidencia><Parametre nom="EXPEDIENT">OF-2018</Parametre><Parametre nom="FITXER">ordenanca.pdf</Parametre></Evidencia>'
        result = collect_notices(BOARD_URL, get_json=fake_json, get_text=lambda _url: xml)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        row = result.anuncios[0]
        self.assertEqual(row["categoria"], "Matèries: Recursos Econòmics")
        self.assertEqual(row["fecha_publicacion"], "2018-10-23")
        self.assertEqual(row["expediente"], "OF-2018")
        self.assertEqual(row["archivo"], "ordenanca.pdf")

    @staticmethod
    def item(ident):
        return {"id_edicte": ident, "titol": "Anunci " + ident, "descripcio": "", "data_publicacio": "2026-03-04", "tags": []}


if __name__ == "__main__":
    unittest.main()
