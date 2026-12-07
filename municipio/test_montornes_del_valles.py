from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from municipio.adapters.montornes_del_valles import MontornesDelVallesAdapter, parse_notice


class NoticeParsingTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        record = {
            "id_edicte": "813630008_77",
            "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases del procés selectiu",
            "data_publicacio": "2026-04-02",
            "data_retirada": "16/04/2026",
            "tags": ["ACTIU"],
            "classificacions": [
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Recursos Humans"},
                {"concepte": "Matèries", "categoria": "Ocupació pública", "subcategoria": None},
            ],
        }
        parsed = parse_notice(record)
        self.assertEqual(parsed["fecha_publicacion"], "2026-04-02")
        self.assertEqual(parsed["fecha_fin"], "2026-04-16")
        self.assertEqual(parsed["categoria"], "Ocupació pública")
        self.assertIsNone(parsed["procedimiento"])
        self.assertEqual(parsed["documento_id"], "813630008_77")
        self.assertEqual(parsed["estado_original"], ["ACTIU"])

    def test_undocumented_dates_are_empty(self):
        parsed = parse_notice({"id_edicte": "x", "titol": "Edicte"})
        self.assertIsNone(parsed["fecha_publicacion"])
        self.assertIsNone(parsed["fecha_fin"])


class PaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_deduplicates(self):
        pages = {
            0: {"totalPages": 3, "totalEdictes": 3, "edictes": [
                {"id_edicte": "a", "titol": "Bases de subvenció"},
                {"id_edicte": "b", "titol": "Resultat esportiu"},
            ]},
            1: {"totalPages": 3, "totalEdictes": 3, "edictes": [
                {"id_edicte": "b", "titol": "Resultat esportiu"},
            ]},
            2: {"totalPages": 3, "totalEdictes": 3, "edictes": [
                {"id_edicte": "c", "titol": "Ordenança fiscal"},
            ]},
        }
        adapter = MontornesDelVallesAdapter("montornes-del-valles")
        with patch.object(adapter, "_fetch_page", side_effect=lambda page: pages[page]):
            result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=813630008")
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["a", "b", "c"])

    def test_failed_page_marks_capture_truncated(self):
        adapter = MontornesDelVallesAdapter("montornes-del-valles")
        response = {"totalPages": 2, "totalEdictes": 2, "edictes": [{"id_edicte": "a", "titol": "Edicte"}]}
        with patch.object(adapter, "_fetch_page", side_effect=[response, OSError("offline")]):
            result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=813630008")
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
