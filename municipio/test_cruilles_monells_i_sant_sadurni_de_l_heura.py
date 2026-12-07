import unittest

from municipio.adapters.cruilles_monells_i_sant_sadurni_de_l_heura import (
    BOARD_URL,
    CruillesMonellsSantSadurniAdapter,
    parse_planning_record,
    parse_notice_page,
)


class ETaulerReaderTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_classification(self):
        notices, total = parse_notice_page({
            "totalEdictes": 1,
            "edictes": [{
                "id_edicte": "1790110007_50001",
                "titol": "Convocatòria de plaça d'administratiu",
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}],
            }],
        })
        self.assertEqual(total, 1)
        self.assertEqual(notices[0]["titol"], "Convocatòria de plaça d'administratiu")

    def test_reader_visits_multiple_pages_and_returns_union(self):
        calls = []
        pages = {
            "page=0": {"totalEdictes": 2, "edictes": [{
                "id_edicte": "1790110007_1", "titol": "Borsa de treball", "descripcio": "Bases",
                "data_publicacio": "2026-03-04", "data_retirada": None, "tags": ["ACTIU"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}],
            }]},
            "page=1": {"totalEdictes": 2, "edictes": [{
                "id_edicte": "1790110007_2", "titol": "Aprovació d'un pla urbanístic", "descripcio": "Exposició pública",
                "data_publicacio": "2026-03-05", "data_retirada": "2026-04-05", "tags": ["HISTORIC"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme", "subcategoria": None}],
            }]},
        }

        def fake_get(url, payload=None):
            calls.append(url)
            if "/api/edictes/" in url:
                notice_id = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
                return next(row for page_data in pages.values() for row in page_data["edictes"] if row["id_edicte"] == notice_id)
            if "page=0" in url:
                return pages["page=0"]
            return pages["page=1"]

        adapter = CruillesMonellsSantSadurniAdapter("cruilles-monells-i-sant-sadurni-de-l-heura")
        adapter._get = fake_get
        adapter._get_text = lambda url: "<Evidencia><Parametre nom='EXPEDIENTE'>X2026000001</Parametre></Evidencia>"
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Recursos Humans", result.anuncios[0]["categoria"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-03-05")
        self.assertEqual(result.anuncios[0]["expediente"], "X2026000001")
        self.assertEqual(sum("/api/edictes?page=" in call for call in calls), 2)


class MunicipalPlanningTests(unittest.TestCase):
    def test_named_plan_keeps_explicit_date_document_and_missing_geometry(self):
        rows = parse_planning_record('''
          <h1>Pla parcial urbanístic del sector SUP CR3 de Cruïlles</h1>
          <p>Pla parcial urbanístic del sector SUP Cr3 de Cruïlles aprovat provisionalment pel Ple de la corporació en data 29 d'abril de 2021.</p>
          <a href="https://docs.hoobaweb.com/documents/plan-cr3.pdf">Projecte PP CR3 diligenciat i signat (PDF)</a>
        ''')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "2021-04-29")
        self.assertEqual(rows[0]["fase"], "aprobación provisional")
        self.assertEqual(rows[0]["url_documento"], "https://docs.hoobaweb.com/documents/plan-cr3.pdf")
        self.assertIsNone(rows[0]["geometry"])


if __name__ == "__main__":
    unittest.main()
