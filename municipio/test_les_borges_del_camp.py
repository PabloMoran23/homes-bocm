import unittest

import requests

from municipio.adapters.les_borges_del_camp import (
    BOARD_URL,
    LesBorgesDelCampAyuntamientoAdapter,
    parse_evidence,
)


class LesBorgesDelCampAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = LesBorgesDelCampAyuntamientoAdapter("les-borges-del-camp")

    def test_notice_parser_preserves_non_urbanism_and_pagination(self):
        items = {
            "0": {
                "totalPages": 2, "currentPage": 0, "totalEdictes": 2,
                "edictes": [{
                    "id_edicte": "101", "titol": "Convocatòria de plaça d'administratiu",
                    "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-03-04",
                    "data_retirada": "2026-03-20", "tags": ["ACTIU"],
                    "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans",
                                         "subcategoria": "Dotació de personal"}],
                }],
            },
            "1": {
                "totalPages": 2, "currentPage": 1, "totalEdictes": 2,
                "edictes": [{
                    "id_edicte": "102", "titol": "Aprovació inicial del POUM",
                    "descripcio": "Anunci", "data_publicacio": "2026-03-02",
                    "data_retirada": "2026-03-18", "tags": ["ACTIU"], "classificacions": [],
                }],
            },
        }

        def fake_json(url, params):
            if url.endswith("/edictes"):
                return items[str(params["page"])]
            notice_id = url.rsplit("/", 1)[-1]
            return {
                "id_edicte": notice_id,
                "titol": items["0"]["edictes"][0]["titol"] if notice_id == "101" else items["1"]["edictes"][0]["titol"],
                "descripcio": "Descripció de detall",
                "data_publicacio": "04/03/2026" if notice_id == "101" else "02/03/2026",
                "data_retirada": "20/03/2026" if notice_id == "101" else "18/03/2026",
                "classificacions": items["0"]["edictes"][0]["classificacions"] if notice_id == "101" else [],
                "tags": ["ACTIU"],
                "documents": [{"uuidEdicte": "00000000-0000-0000-0000-000000000101"}],
                "adjunts": [], "referencies": [],
            }

        self.adapter._json = fake_json
        self.adapter._evidence = lambda api_root, ens, notice_id: {}
        result = self.adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(employment["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(employment["categoria"][0]["categoria"], "Recursos Humans")
        self.assertEqual(employment["fecha_publicacion"], "2026-03-04")
        self.assertEqual(employment["fecha_fin"], "2026-03-20")
        self.assertEqual(employment["id"], "les-borges-del-camp-tauler-101")
        self.assertTrue(employment["adjuntos"][0]["url"].startswith("https://"))

    def test_repeated_page_reports_truncated(self):
        listing = {
            "totalPages": 2, "currentPage": 0, "totalEdictes": 2,
            "edictes": [{"id_edicte": "101", "titol": "Notice"}],
        }

        def fake_json(url, params):
            if url.endswith("/edictes"):
                return listing
            raise requests.HTTPError("detail hidden")

        self.adapter._json = fake_json
        self.adapter._evidence = lambda api_root, ens, notice_id: {
            "EXPEDIENT": "4303110007-2026-0001", "FITXER": "notice.pdf",
        }
        result = self.adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(result.anuncios[0]["archivo"], "notice.pdf")
        self.assertEqual(result.anuncios[0]["expediente"], "4303110007-2026-0001")

    def test_evidence_parser_extracts_published_file_and_expediente(self):
        xml = '''<Evidencia xmlns="urn:test"><EvidenciaSignada>
        <Parametre nom="EXPEDIENT">4303110007-2026-0000001</Parametre>
        <Parametre nom="FITXER">anunci_publicat.pdf</Parametre>
        </EvidenciaSignada></Evidencia>'''
        self.assertEqual(parse_evidence(xml), {
            "EXPEDIENT": "4303110007-2026-0000001",
            "FITXER": "anunci_publicat.pdf",
        })


if __name__ == "__main__":
    unittest.main()
