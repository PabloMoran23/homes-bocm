import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.font_rubi import BOARD_URL, ENS_ID, read_board


class FontRubiBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notices_and_all_pages(self):
        calls = []
        pages = {
            0: {
                "totalEdictes": 2, "totalPages": 2, "currentPage": 0,
                "edictes": [{
                    "id_edicte": "100", "titol": "Número d'electors del C.E.R.",
                    "descripcio": "Anunci del padró electoral", "tags": ["ACTIU"],
                    "data_publicacio": "2025-03-04", "data_retirada": "2025-03-20",
                    "classificacions": [{"concepte": "Matèries", "categoria": "Població", "subcategoria": "Eleccions"}],
                }],
            },
            1: {
                "totalEdictes": 2, "totalPages": 2, "currentPage": 1,
                "edictes": [{
                    "id_edicte": "101", "titol": "Aprovació inicial de modificació del POUM",
                    "descripcio": "Informació pública", "tags": ["HISTORIC"],
                    "data_publicacio": "2024-12-01", "data_retirada": "2024-12-30",
                    "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme", "subcategoria": "Planejament"}],
                }],
            },
        }

        def fake_fetch(url):
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path.endswith("/api/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                return pages[page]
            if "/api/edictes/" in parsed.path:
                item_id = parsed.path.rsplit("/", 1)[-1]
                return {
                    "titol": "Detalle " + item_id,
                    "classificacions": [], "referencias": [], "adjunts": [],
                    "documents": [{"uuidEdicte": "doc-" + item_id, "uuidDiligencia": None}],
                }
            raise AssertionError(url)

        evidence = (
            '<Evidencia><Parametre nom="ENS" value="' + ENS_ID + '"/>'
            '<Parametre nom="EXPEDIENT" value="EXP-42"/>'
            '<Parametre nom="FITXER" value="anuncio.pdf"/></Evidencia>'
        )
        result = read_board(
            BOARD_URL, fetch_json=fake_fetch, fetch_evidence=lambda url: evidence, detail_workers=1,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], [
            "Número d'electors del C.E.R.", "Aprovació inicial de modificació del POUM",
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Població")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Eleccions")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2025-03-04")
        self.assertEqual(result.anuncios[0]["fecha_fin"], "2025-03-20")
        self.assertEqual(result.anuncios[0]["expediente"], "EXP-42")
        self.assertEqual(result.anuncios[0]["fichero_publicado"], "anuncio.pdf")
        self.assertIn("/api/documents/doc-100/info?ens=" + ENS_ID, result.anuncios[0]["documentos"][0]["url"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2024-12-01")
        self.assertEqual(sum("/api/edictes?" in url for url in calls), 2)

    def test_empty_board_is_complete_only_when_api_confirms_zero(self):
        result = read_board(
            BOARD_URL,
            fetch_json=lambda url: {"totalEdictes": 0, "totalPages": 0, "currentPage": 0, "edictes": []},
            fetch_evidence=lambda url: "",
        )
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios, [])
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
