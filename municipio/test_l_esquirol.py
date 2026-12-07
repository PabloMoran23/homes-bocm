import json
import tempfile
import unittest
from pathlib import Path

from municipio.adapters.l_esquirol import (
    BOARD_URL,
    ENS_CODE,
    LEsquirolAyuntamientoAdapter,
    _is_same_compostage_notice,
    parse_municipal_board,
    parse_notice,
)


class LEsquirolAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = LEsquirolAyuntamientoAdapter("l-esquirol")

    def test_notice_keeps_source_classification_and_explicit_dates(self):
        record = parse_notice({
            "id_edicte": "1001",
            "titol": "Convocatòria per a una plaça d'auxiliar",
            "descripcio": "Bases de la convocatòria",
            "tags": ["ACTIU"],
            "data_publicacio": "2026-04-02",
            "data_retirada": "2026-04-20",
            "classificacions": [
                {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal", "tipus": 2},
                {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci", "tipus": 1},
            ],
        })
        self.assertEqual("esquirol-etauler-1001", record["id"])
        self.assertEqual("2026-04-02", record["fecha_publicacion"])
        self.assertEqual("2026-04-20", record["fecha_fin"])
        self.assertEqual("Recursos Humans / Dotació de personal", record["categoria"])
        self.assertEqual("Publicació / Anunci", record["tipo_documento"])
        self.assertIsNone(record["procedimiento"])
        self.assertIn("idEdicte=1001", record["url"])

    def test_reader_visits_all_pages_and_keeps_non_urbanism_notices(self):
        pages = {
            0: {
                "totalEdictes": 3,
                "totalPages": 2,
                "edictes": [
                    {"id_edicte": "1001", "titol": "Convocatòria auxiliar administratiu", "descripcio": "Bases", "tags": ["ACTIU"], "data_publicacio": "2026-04-02", "data_retirada": "2026-04-20", "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"}]},
                    {"id_edicte": "1002", "titol": "Aprovació inicial del POUM", "descripcio": "Informació pública", "tags": ["ACTIU"], "data_publicacio": "2026-04-01", "data_retirada": "2026-04-30", "classificacions": [{"concepte": "Matèries", "categoria": "Urbanisme", "subcategoria": "Planejament"}]},
                ],
            },
            1: {
                "totalEdictes": 3,
                "totalPages": 2,
                "edictes": [
                    {"id_edicte": "1003", "titol": "Aprovació de bases de subvencions", "descripcio": "Subvencions", "tags": ["HISTORIC"], "data_publicacio": "2025-12-01", "data_retirada": "2025-12-31", "classificacions": [{"concepte": "Matèries", "categoria": "Serveis Socials", "subcategoria": "Subvencions"}]},
                ],
            },
        }
        calls = []

        def fake_json(url):
            calls.append(url)
            if "/edictes/" in url:
                notice_id = url.split("/edictes/", 1)[1].split("?", 1)[0]
                return {"documents": [{"uuidEdicte": f"doc-{notice_id}"}], "adjunts": [], "tags": []}
            page_number = int(url.split("page=", 1)[1].split("&", 1)[0])
            return pages[page_number]

        self.adapter.fetch_json = fake_json
        self.adapter.fetch_text = lambda url: ""  # no second page content in this fixture
        result = self.adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(2, result.clicks)
        self.assertEqual(3, len(result.anuncios))
        self.assertEqual(1, sum("Urbanisme" in json.dumps(r["clasificacion_original"], ensure_ascii=False) for r in result.anuncios))
        self.assertIn("Convocatòria auxiliar administratiu", [r["titulo"] for r in result.anuncios])
        self.assertTrue(any("/documents/doc-1001/info?ens=" + ENS_CODE in a["url"] for r in result.anuncios for a in r["adjuntos"]))
        self.assertEqual(5, len(calls))  # two listing pages, then one detail per notice

    def test_static_municipal_board_parses_its_pdf_without_inventing_a_date(self):
        page = '''<div><hr class="double"><h3>PROJECTE D'ACTUACIÓ ESPECÍFICA</h3>
        <h3>D'UNA PLANTA DE COMPOSTATGE VINCULADA A CASÓ DE JUVANTENY</h3>
        <a class="btn-info btn" href="https://files.example.test/avis.pdf">Descarregar arxiu PDF</a></div>'''
        record = parse_municipal_board(page)
        self.assertIn("COMPOSTATGE", record["titulo"])
        self.assertEqual("https://files.example.test/avis.pdf", record["adjuntos"][0]["url"])
        self.assertIsNone(record["fecha_publicacion"])

    def test_static_municipal_record_deduplicates_only_its_matching_archive_item(self):
        municipal = {"titulo": "Projecte de compostatge a la finca Casó de Juvanteny"}
        matching = {"titulo": "Informació pública planta de compostatge", "descripcion": "Finca Juvanteny"}
        unrelated = {"titulo": "Acta tribunal secretaria", "descripcion": ""}
        self.assertTrue(_is_same_compostage_notice(matching, municipal))
        self.assertFalse(_is_same_compostage_notice(unrelated, municipal))


if __name__ == "__main__":
    unittest.main()
