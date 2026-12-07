import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.flaca import (
    BOARD_URL,
    ENS,
    FlacaAyuntamientoAdapter,
    parse_notice,
)


class FlacaBoardTests(unittest.TestCase):
    def test_notice_parser_preserves_non_urbanism_and_documented_dates(self):
        row = parse_notice({
            "id_edicte": "1706750006_12345",
            "titol": "Convocatòria de places per a la brigada municipal",
            "descripcio": "Bases i convocatòria del procés selectiu.",
            "data_publicacio": "2026-05-27",
            "data_retirada": "11/06/2026",
            "classificacions": [{
                "concepte": "Matèries", "categoria": "Recursos Humans",
                "subcategoria": None, "tipus": 2,
            }],
            "tags": ["HISTORIC"],
        })
        self.assertEqual(row["id"], "flaca-etauler-1706750006_12345")
        self.assertEqual(row["fecha_publicacion"], "2026-05-27")
        self.assertEqual(row["fecha_fin"], "2026-06-11")
        self.assertEqual(row["categoria"], "Recursos Humans")
        self.assertIn("brigada", row["titulo"])

    def test_reader_visits_all_pages_and_deduplicates(self):
        ids = [f"1706750006_{n:05d}" for n in range(1, 12)]
        requested_pages = []

        def fake_json(url):
            parsed = urlparse(url)
            query = parse_qs(parsed.query)
            if "/api/edictes?" in url:
                page = int(query["page"][0])
                requested_pages.append(page)
                start = page * 10
                batch = ids[start:start + 10]
                return {"totalEdictes": 11, "edictes": [
                    {
                        "id_edicte": item_id,
                        "titol": ("Convocatòria per ocupar una plaça de brigada"
                                  if item_id == ids[0] else f"Anunci municipal {item_id}"),
                        "descripcio": "Informació publicada al tauler.",
                        "data_publicacio": "2026-05-27",
                        "data_retirada": None,
                        "classificacions": [{"concepte": "Matèries",
                                             "categoria": "Recursos Humans",
                                             "subcategoria": None, "tipus": 2}],
                        "tags": ["HISTORIC"],
                    } for item_id in batch
                ]}
            item_id = parsed.path.rsplit("/", 1)[-1]
            return {"documents": [{"uuidEdicte": "doc-" + item_id}],
                    "adjunts": [], "classificacions": [], "tags": [],
                    "descripcio": "Informació publicada al tauler."}

        def fake_evidence(url):
            return ('<Evidencia><Parametre nom="EXPEDIENT">X2026/001</Parametre>'
                    '<Parametre nom="FITXER">edicte.pdf</Parametre></Evidencia>')

        adapter = FlacaAyuntamientoAdapter("flaca")
        result = adapter.read_anuncios(BOARD_URL, get_json=fake_json,
                                       get_evidence=fake_evidence,
                                       get_html=lambda _url: "<html></html>")
        self.assertEqual(requested_pages, [0, 1])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 12)
        self.assertEqual(result.anuncios[0]["expediente"], "X2026/001")
        self.assertEqual(result.anuncios[0]["archivo"], "edicte.pdf")
        self.assertTrue(result.anuncios[0]["adjuntos"][0]["url"].startswith("https://"))
        self.assertEqual(result.anuncios[-1]["url"],
                         "https://flaca.cat/media/sites/135/modificacioordenacio_edicte.pdf")
        self.assertEqual(ENS, "1706750006")


if __name__ == "__main__":
    unittest.main()
