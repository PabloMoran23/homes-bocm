"""Deterministic parser and pagination tests for Sant Cugat Sesgarrigues."""
import json
import unittest
from unittest.mock import patch

from municipio.adapters.sant_cugat_sesgarrigues import (
    BOARD_URL,
    SantCugatSesgarriguesAdapter,
    parse_notice,
    parse_planning_detail,
    parse_planning_index,
)


class _Response:
    def __init__(self, value, url="https://tauler.seu-e.cat/api"):
        self.value = value
        self.url = url
        self.text = value if isinstance(value, str) else json.dumps(value)

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class SantCugatSesgarriguesTests(unittest.TestCase):
    def test_planning_feed_parses_records_dates_and_official_documents(self):
        index = '''<ul class="articlelist"><li class="article-item"><a href="https://www.santcugatsesgarrigues.cat/ajuntament/163-informacio-oficial/aprovacio-dinstruments-de-planejament-urbanistic/projecte.html"><p class="subtitle">Modificació puntual del POUM</p></a></li></ul>'''
        records = parse_planning_index(index)
        self.assertEqual(1, len(records))
        detail = '''<h1>Modificació puntual del POUM</h1><div id="readspeakerPage"><p>En sessió de Ple de data 29 de juny de 2026 es va aprovar inicialment la modificació.</p></div><div id="page-documents"><a href="/media/projecte.pdf">Projecte aprovat</a></div>'''
        project = parse_planning_detail(detail, records[0]["url"])
        self.assertEqual("2026-06-29", project["fecha"])
        self.assertEqual("aprobación inicial", project["fase"])
        self.assertEqual("https://www.santcugatsesgarrigues.cat/media/projecte.pdf", project["url_documento"])
        self.assertIsNone(project["geometry"])

    def test_parse_preserves_non_urbanism_notice_and_original_fields(self):
        row = {
            "id_edicte": "4455",
            "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases de selecció de personal",
            "data_publicacio": "2026-03-05",
            "data_retirada": "2026-03-26",
            "tags": ["ACTIU"],
            "classificacions": [{
                "concepte": "Tipus de documents",
                "categoria": "Empleo público",
                "subcategoria": "Selecció",
            }],
        }
        detail = {
            **row,
            "documents": [{"uuidEdicte": "doc-uuid"}],
            "adjunts": [{"uuid": "attachment-uuid", "nom": "Bases.pdf"}],
        }
        evidence = (
            '<Evidencia xmlns="urn:test"><Parametre nom="EXPEDIENT">2026/42</Parametre>'
            '<Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
        )

        parsed = parse_notice(row, detail, evidence)

        self.assertEqual("etauler-820680001-4455", parsed["id"])
        self.assertEqual(row["titol"], parsed["titulo"])
        self.assertEqual("2026-03-05", parsed["fecha_publicacion"])
        self.assertEqual("2026-03-26", parsed["fecha_fin"])
        self.assertEqual("2026/42", parsed["expediente"])
        self.assertEqual("bases.pdf", parsed["archivo"])
        self.assertEqual("Empleo público", parsed["categoria"])
        self.assertEqual(2, len(parsed["adjuntos"]))
        self.assertTrue(parsed["url"].startswith("https://"))

    @patch("municipio.adapters.sant_cugat_sesgarrigues.requests.Session.get")
    def test_reads_all_pages_without_subject_filter(self, get):
        pages = {
            0: [{"id_edicte": "1", "titol": "Bases de selecció de personal",
                 "descripcio": "Convocatòria", "data_publicacio": "2026-01-02",
                 "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}]}],
            1: [{"id_edicte": "2", "titol": "Aprovació inicial del POUM",
                 "descripcio": "Planejament", "data_publicacio": "2026-01-03"}],
        }

        def fake_get(url, params=None, **kwargs):
            if url.endswith("/api/edictes"):
                page = int(params["page"])
                return _Response({"currentPage": page, "totalPages": 2,
                                  "totalEdictes": 2, "edictes": pages[page]}, url)
            if "/evidencia?" in url:
                return _Response("<Evidencia />", url)
            if "/api/edictes/" in url:
                notice_id = url.rsplit("/", 1)[-1]
                listing = pages[0 if notice_id == "1" else 1][0]
                return _Response({**listing, "documents": [], "adjunts": []}, url)
            self.fail(f"Unexpected URL {url}")

        get.side_effect = fake_get
        adapter = SantCugatSesgarriguesAdapter("sant-cugat-sesgarrigues", {})
        result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(1, result.clicks)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual({"1", "2"}, {row["documento_id"] for row in result.anuncios})
        self.assertIn("Convocatòria", {row["descripcion"] for row in result.anuncios})

    @patch("municipio.adapters.sant_cugat_sesgarrigues.requests.Session.get")
    def test_marks_failed_second_page_as_truncated(self, get):
        def fake_get(url, params=None, **kwargs):
            if params and params.get("page") == 0:
                return _Response({"currentPage": 0, "totalPages": 2, "totalEdictes": 2,
                                  "edictes": [{"id_edicte": "1", "titol": "Avís"}]}, url)
            if params and params.get("page") == 1:
                raise OSError("temporary failure")
            if "/api/edictes/1" in url:
                return _Response({"id_edicte": "1", "titol": "Avís"}, url)
            if "/evidencia?" in url:
                return _Response("<Evidencia />", url)
            self.fail(f"Unexpected URL {url}")

        get.side_effect = fake_get
        result = SantCugatSesgarriguesAdapter("sant-cugat-sesgarrigues").read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(1, len(result.anuncios))


if __name__ == "__main__":
    unittest.main()
