"""Deterministic tests for the Sarral e-TAULER and RPUC adapters."""
import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.sarral import SarralAyuntamientoAdapter


BOARD_URL = "https://tauler.seu.cat/inici.do?idens=4314230008"


class SarralBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_notice(self):
        adapter = SarralAyuntamientoAdapter("sarral")
        calls = []
        summaries = [
            {"id_edicte": "1001", "titol": "Convocatòria de plaça d'administratiu",
             "descripcio": "Bases de la convocatòria", "data_publicacio": "2026-03-04",
             "data_retirada": "2026-03-20", "tags": ["ACTIU"]},
            {"id_edicte": "1002", "titol": "Aprovació inicial del POUM",
             "descripcio": "Document urbanístic", "data_publicacio": "2026-03-05",
             "data_retirada": "2026-04-05", "tags": ["HISTORIC"]},
        ]

        def fake_fetch(url):
            calls.append(url)
            parsed = urlparse(url)
            path = parsed.path
            query = parse_qs(parsed.query)
            if path.endswith("/ens/4314230008"):
                return {"codiEns": "4314230008", "amagarHistoric": False}
            if path.endswith("/edictes"):
                page = int(query["page"][0])
                return {"totalPages": 2, "totalEdictes": 2,
                        "edictes": [summaries[page]]}
            if path.endswith("/edictes/1001"):
                return {**summaries[0], "classificacions": [
                    {"concepte": "Matèries", "categoria": "Personal"}],
                    "referencies": [{"url": "https://bop.example/1", "descripcio": "BOPT"}],
                    "documents": [{"uuidEdicte": "doc-1", "uuidDiligencia": None}],
                    "adjunts": []}
            if path.endswith("/edictes/1002"):
                return {**summaries[1], "classificacions": [
                    {"concepte": "Matèries", "categoria": "Urbanisme"}],
                    "referencias": [], "documents": [], "adjunts": []}
            if path.endswith("/documents/doc-1/info"):
                return {"url": "https://files.example/doc-1.pdf", "type": "application/pdf", "size": 12}
            raise AssertionError(f"Unexpected API request: {url}")

        adapter._fetch_json = fake_fetch
        result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(len([url for url in calls if urlparse(url).path.endswith("/edictes")]), 2)
        hiring = next(row for row in result.anuncios if row["documento_id"] == "1001")
        self.assertEqual(hiring["categoria"], "Matèries: Personal")
        self.assertEqual(hiring["fecha_publicacion"], "2026-03-04")
        self.assertEqual(hiring["adjuntos"][0]["url"], "https://files.example/doc-1.pdf")
        self.assertEqual(hiring["referencias"][0]["url"], "https://bop.example/1")
        self.assertEqual(hiring["url"], "https://tauler.seu.cat/detall?idEns=4314230008&idEdicte=1001")
        self.assertIn("Convocatòria", hiring["titulo"])

    def test_unavailable_second_page_is_truncated(self):
        adapter = SarralAyuntamientoAdapter("sarral")

        def fake_fetch(url):
            parsed = urlparse(url)
            if parsed.path.endswith("/ens/4314230008"):
                return {"codiEns": "4314230008"}
            query = parse_qs(parsed.query)
            if parsed.path.endswith("/edictes"):
                if query["page"][0] == "1":
                    raise OSError("temporary page failure")
                return {"totalPages": 2, "edictes": [{
                    "id_edicte": "1", "titol": "Anunci general", "tags": ["ACTIU"]}]}
            if parsed.path.endswith("/edictes/1"):
                return {"classificacions": [], "documents": [], "adjunts": [], "referencies": []}
            raise AssertionError(url)

        adapter._fetch_json = fake_fetch
        result = adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)

    def test_requires_the_official_sarral_board(self):
        adapter = SarralAyuntamientoAdapter("sarral")
        with self.assertRaises(ValueError):
            adapter.read_anuncios("https://example.test/board?idens=4314230008")


class SarralProjectTests(unittest.TestCase):
    def test_rpuc_source_records_keep_provenance_without_inferred_dates(self):
        rows = SarralAyuntamientoAdapter.parse_projects({"llistat": [{
            "codi": "123", "municipi": "Sarral", "nomComplet": "2025 / 000001 / T",
            "instrumentca": "Modificació normes subsidiàries", "tema": "Àmbit UA-18",
            "vigencia": "SI", "data": None, "dataPublicacio": None,
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "43142")
        self.assertIsNone(rows[0]["fecha"])
        self.assertIn("RPUC", rows[0]["origen"])


if __name__ == "__main__":
    unittest.main()
