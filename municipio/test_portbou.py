import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.portbou import PortbouAyuntamientoAdapter, _evidence_fields, parse_notice


class PortbouAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_dates(self):
        row = {
            "id_edicte": "1713870005_10", "titol": "Convocatòria de personal",
            "descripcio": "Borsa de treball", "data_publicacio": "2026-03-02",
            "data_retirada": "2026-03-30", "tags": ["HISTORIC"],
        }
        detail = {"classificacions": [
            {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"},
            {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"},
        ], "documents": [], "adjunts": []}
        notice = parse_notice(row, detail, "X2026000010", "bases.pdf")
        self.assertEqual(notice["categoria"], "Recursos Humans")
        self.assertEqual(notice["procedimiento"], "Publicació")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-02")
        self.assertEqual(notice["fecha_fin"], "2026-03-30")
        self.assertEqual(notice["expediente"], "X2026000010")
        self.assertEqual(notice["archivo"], "bases.pdf")

    def test_signed_evidence_supplies_catalan_expediente_and_file(self):
        evidence = ('<Evidencia xmlns="urn:test"><Parametre nom="EXPEDIENT">X2026001234</Parametre>'
                    '<Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>')
        self.assertEqual(_evidence_fields(evidence), ("X2026001234", "bases.pdf"))

    def test_reads_all_pages_without_category_filter(self):
        pages = {
            0: {"totalEdictes": 2, "edictes": [{"id_edicte": "1713870005_1", "titol": "Borsa de treball",
                  "data_publicacio": "2026-01-02", "data_retirada": None, "tags": ["ACTIU"]}]},
            1: {"totalEdictes": 2, "edictes": [{"id_edicte": "1713870005_2", "titol": "Aprovació projecte urbanístic",
                  "data_publicacio": "2025-12-01", "data_retirada": "2025-12-31", "tags": ["HISTORIC"]}]},
        }
        visited = []

        def fake_json(url):
            parsed = urlparse(url)
            if parsed.path.endswith("/api/edictes"):
                params = parse_qs(parsed.query)
                page = int(params["page"][0])
                visited.append(page)
                return pages[page]
            if "/evidencia" in parsed.path:
                raise OSError("fixture has no signed evidence")
            notice_id = parsed.path.rsplit("/", 1)[-1]
            title = next(row["titol"] for page_data in pages.values() for row in page_data["edictes"]
                         if row["id_edicte"] == notice_id)
            return {"id_edicte": notice_id, "titol": title, "classificacions": [], "documents": [], "adjunts": []}

        adapter = PortbouAyuntamientoAdapter("portbou", {"request_timeout_s": 1})
        result = adapter.read_anuncios(
            "https://tauler.seu-e.cat/inici?idEns=1713870005", fetch_json=fake_json,
            fetch_text=lambda _url: (_ for _ in ()).throw(OSError("fixture has no signed evidence")),
        )
        self.assertEqual(visited, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)  # Fixture deliberately omits official evidence and the other board page.
        self.assertEqual({notice["documento_id"] for notice in result.anuncios},
                         {"1713870005_1", "1713870005_2"})
        self.assertIn("Borsa", result.anuncios[0]["titulo"])
        self.assertIn("urbanístic", result.anuncios[1]["titulo"])


if __name__ == "__main__":
    unittest.main()
