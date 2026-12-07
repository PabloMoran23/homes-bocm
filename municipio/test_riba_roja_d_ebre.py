import unittest
from unittest.mock import patch

from municipio.adapters.riba_roja_d_ebre import (
    BOARD_API,
    BOARD_URL,
    ENS_ID,
    RibaRojaDEbreAyuntamientoAdapter,
    _evidence_params,
)


class RibaRojaDEbreAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = RibaRojaDEbreAyuntamientoAdapter("riba-roja-d-ebre")

    def test_notice_parser_preserves_non_urbanism_category_and_metadata(self):
        item = {
            "id_edicte": "5001", "titol": "Borsa de treball", "descripcio": "Convocatòria pública",
            "data_publicacio": "2025-01-02", "data_retirada": "2025-02-02", "tags": ["HISTORIC"],
            "classificacions": [{"concepte": "Matèries", "categoria": "Personal", "subcategoria": None}],
        }
        detail = {
            **item,
            "documents": [], "adjunts": [], "referencies": [],
            "classificacions": [{"concepte": "Matèries", "categoria": "Personal", "subcategoria": None}],
        }
        with patch("urllib.request.urlopen") as open_url:
            open_url.return_value.read.return_value = (
                b'<Evidencia><Parametre nom="EXPEDIENT">RRHH 4/2025</Parametre>'
                b'<Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
            )
            row = self.adapter._parse_notice(item, detail)
        self.assertEqual(row["id"], f"etauler-{ENS_ID}-5001")
        self.assertEqual(row["categoria"], "Personal")
        self.assertEqual(row["fecha_publicacion"], "2025-01-02")
        self.assertEqual(row["fecha_fin"], "2025-02-02")
        self.assertEqual(row["expediente"], "RRHH 4/2025")
        self.assertEqual(row["archivo"], "bases.pdf")
        self.assertEqual(row["tags_originales"], ["HISTORIC"])

    def test_reader_visits_all_pages_and_includes_archived_non_urbanism_notice(self):
        notices = [
            {"id_edicte": "1", "titol": "Aprovació planejament", "descripcio": "", "data_publicacio": "2025-01-01",
             "data_retirada": None, "tags": ["ACTIU"], "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme"}]},
            {"id_edicte": "2", "titol": "Convocatòria borsa treball", "descripcio": "Bases", "data_publicacio": "2024-12-01",
             "data_retirada": "2025-01-01", "tags": ["HISTORIC"], "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}]},
        ]
        list_calls = []

        def fake_json(url, payload=None):
            if url.startswith(BOARD_API + "/edictes?"):
                page = int(url.split("page=", 1)[1].split("&", 1)[0])
                list_calls.append(page)
                return {"totalEdictes": 2, "edictes": [notices[page]] if page < 2 else []}
            if "/edictes/" in url:
                return notices[int(url.split("/edictes/", 1)[1].split("?", 1)[0]) - 1]
            self.fail(f"Unexpected API request: {url}")

        # Use a one row page fixture by overriding the page size used by this test.
        with patch("municipio.adapters.riba_roja_d_ebre.PAGE_SIZE", 1), patch.object(
            self.adapter, "_json_request", side_effect=fake_json
        ), patch("urllib.request.urlopen") as open_url:
            open_url.return_value.read.return_value = b"<Evidencia/>"
            result = self.adapter.read_anuncios(BOARD_URL)
        self.assertEqual(list_calls, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Personal")
        self.assertEqual(result.anuncios[1]["tags_originales"], ["HISTORIC"])
        self.assertFalse(result.truncated)

    def test_planning_inventory_keeps_only_exact_municipality_records(self):
        rows = self.adapter.parse_planning({"llistat": [
            {"codi": "304541", "municipi": "Riba-roja d'Ebre", "instrumentca": "Modificació normes subsidiàries",
             "tema": "Modificació puntual núm. 6", "dataPublicacio": "2025-04-16 00:00:00.0"},
            {"codi": "299425", "municipi": "Juneda", "instrumentca": "Criteris", "tema": "Other"},
        ]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["rpuc_id"], "304541")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-04-16")

    def test_evidence_xml_extracts_text_values(self):
        self.assertEqual(_evidence_params(
            '<Evidencia><Parametre nom="EXPEDIENT">URB 4/25</Parametre></Evidencia>'
        ), {"EXPEDIENT": "URB 4/25"})


if __name__ == "__main__":
    unittest.main()
