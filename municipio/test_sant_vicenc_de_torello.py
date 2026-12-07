import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from municipio.adapters.sant_vicenc_de_torello import (
    AOC_BOARD,
    AOC_ENS,
    AOC_PAGE_SIZE,
    AOC_API,
    SantVicencDeTorelloAdapter,
    parse_project_page,
)


class _Response:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        return None

    def json(self):
        return self.data


class _Session:
    headers = {}

    def __init__(self):
        self.pages = []

    def get(self, url, timeout):
        parsed = urlparse(url)
        if parsed.path == "/api/edictes":
            query = parse_qs(parsed.query)
            page = int(query["page"][0])
            self.pages.append(page)
            records = [
                [{"id_edicte": "1001", "titol": "Convocatòria de plaça d'administratiu",
                  "descripcio": "Selecció de personal municipal", "data_publicacio": "2026-04-04",
                  "data_retirada": "2026-04-20", "tags": ["ACTIU"],
                  "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans",
                                       "subcategoria": "Dotació de personal", "tipus": 2}]}],
                [{"id_edicte": "1002", "titol": "Aprovació d'una ordenança",
                  "descripcio": "Anunci d'aprovació inicial", "data_publicacio": "04/03/2026",
                  "data_retirada": None, "tags": ["HISTORIC"], "classificacions": []}],
            ][page]
            return _Response({"totalEdictes": 2, "totalPages": 2, "currentPage": page, "edictes": records})
        if parsed.path.startswith("/api/edictes/"):
            record_id = parsed.path.rsplit("/", 1)[-1]
            return _Response({"id_edicte": record_id, "classificacions": [], "documents": [], "adjunts": []})
        raise AssertionError(f"Unexpected URL {url}")


class SantVicencDeTorelloTests(unittest.TestCase):
    def test_all_paginated_rows_include_non_urbanism_and_original_classification(self):
        adapter = SantVicencDeTorelloAdapter("sant-vicenc-de-torello")
        session = _Session()
        adapter.session = session

        rows, page_count, truncated = adapter._aoc_rows()

        self.assertEqual(session.pages, [0, 1])
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        employment = rows[0]
        self.assertEqual(employment["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(employment["fecha_publicacion"], "2026-04-04")
        self.assertEqual(employment["categoria"][0]["categoria"], "Recursos Humans")
        self.assertTrue(employment["url"].startswith("https://"))
        self.assertEqual(rows[1]["fecha_publicacion"], "2026-03-04")

    def test_project_record_requires_official_poum_dossier_and_has_explicit_date(self):
        page = """<h1>POUM</h1><p>El POUM es va aprovar definitivament per la Comissió
        Territorial d'Urbanisme, en sessió de 15 de març de 2021.</p>
        <a href="https://dtes.gencat.cat/rpucportal/#/consulta/detallExpedient/230710/documents">Consulta</a>"""
        row = parse_project_page(page)[0]
        self.assertEqual(row["rpuc_id"], "230710")
        self.assertEqual(row["fecha_aprob"], "2021-03-15")
        self.assertIsNone(row["geometry"])
        with self.assertRaises(ValueError):
            parse_project_page("<h1>POUM</h1><p>Informació general</p>")

    def test_read_anuncios_returns_union_and_deduplicates_two_official_boards(self):
        adapter = SantVicencDeTorelloAdapter("sant-vicenc-de-torello")
        aoc = [{"id": "aoc-etau-08265-1", "titulo": "Same notice",
                "descripcion": "same", "fecha_publicacion": "2026-01-02", "adjuntos": []}]
        shared = type("Result", (), {"anuncios": [
            {"id": "g-duplicate", "titulo": "Same notice", "descripcion": "same",
             "fecha_publicacion": "2026-01-02", "url": "https://example.test/a"},
            {"id": "g-other", "titulo": "Other notice", "descripcion": "employment",
             "fecha_publicacion": "2026-01-03", "url": "https://example.test/b"},
        ], "clicks": 1, "truncated": False})()
        with patch.object(adapter, "_aoc_rows", return_value=(aoc, 2, False)), \
             patch("municipio.adapters.sant_vicenc_de_torello.read_board", return_value=shared):
            result = adapter.read_anuncios(AOC_BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(result.anuncios[0]["fuentes_adicionales"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
