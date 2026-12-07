import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.aitona import (
    AitonaAyuntamientoAdapter,
    BOARD_URL,
    ENS_ID,
    _parse_evidence,
    parse_notice,
)


class AitonaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        source = {
            "id_edicte": f"{ENS_ID}_98765",
            "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases de selección de personal.",
            "data_publicacio": "03/11/2026",
            "data_retirada": "20/11/2026",
            "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}],
            "tags": ["ACTIU"],
        }
        row = parse_notice(source)
        self.assertEqual(row["id"], f"etauler-{ENS_ID}-{ENS_ID}_98765")
        self.assertEqual(row["categoria"], "Personal")
        self.assertEqual(row["fecha_publicacion"], "2026-11-03")
        self.assertEqual(row["fecha_fin"], "2026-11-20")
        self.assertEqual(row["descripcion"], "Bases de selección de personal.")
        self.assertEqual(row["estado"], "ACTIU")

    def test_evidence_keeps_expediente_and_filename(self):
        xml = b'''<Evidencia xmlns="urn:test"><Parametre nom="EXPEDIENT">X2026000123</Parametre>
        <Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'''
        self.assertEqual(_parse_evidence(xml), {"expediente": "X2026000123", "fichero": "bases.pdf"})

    def test_reader_visits_each_listing_page_and_deduplicates(self):
        pages = {
            0: [{"id_edicte": f"{ENS_ID}_1", "titol": "Bando", "data_publicacio": "2026-10-01",
                 "classificacions": [], "tags": ["ACTIU"]}],
            1: [{"id_edicte": f"{ENS_ID}_2", "titol": "Bases de subvenció", "data_publicacio": "2026-09-01",
                 "classificacions": [{"concepte": "Matèries", "categoria": "Subvencions"}], "tags": ["HISTORIC"]}],
        }
        visited = []

        def fake_fetch(url):
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                visited.append(page)
                return json.dumps({"totalEdictes": 2, "edictes": pages[page]}).encode()
            if "/evidencia?" in url:
                return b"<Evidencia/>"
            if "/edictes/" in parsed.path:
                return json.dumps({"documents": [], "adjunts": [], "referencies": []}).encode()
            raise AssertionError(url)

        adapter = AitonaAyuntamientoAdapter("aitona", {"fetch_bytes": fake_fetch, "anuncios_page_size": 1})
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(visited, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {f"{ENS_ID}_1", f"{ENS_ID}_2"})
        self.assertEqual(next(row for row in result.anuncios if row["documento_id"].endswith("_2"))["categoria"], "Subvencions")


if __name__ == "__main__":
    unittest.main()
