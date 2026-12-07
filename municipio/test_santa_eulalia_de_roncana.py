from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.santa_eulalia_de_roncana import (
    BOARD_URL,
    SantaEulaliaDeRoncanaAdapter,
    parse_notice,
)


class SantaEulaliaDeRoncanaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_and_iso_date(self):
        record = {
            "id_edicte": "101", "titol": "Convocatòria de plaça d'enginyer/a",
            "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-11-30",
            "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal", "tipus": 2}],
        }
        parsed = parse_notice(record)
        self.assertEqual("2026-11-30", parsed["fecha_publicacion"])
        self.assertEqual("Recursos Humans", parsed["categoria"][0]["categoria"])
        self.assertIsNone(parsed["procedimiento"])
        self.assertEqual("etauler-824820002-101", parsed["id"])

    def test_reader_visits_all_pages_and_deduplicates_nothing(self):
        pages = {
            0: {"totalEdictes": 2, "totalPages": 2, "edictes": [{"id_edicte": "101", "titol": "Empleo", "data_publicacio": "2026-11-30"}]},
            1: {"totalEdictes": 2, "totalPages": 2, "edictes": [{"id_edicte": "102", "titol": "Bando", "data_publicacio": "2026-11-29"}]},
        }
        def fake_json(url):
            if "/api/edictes?" in url:
                import urllib.parse
                page = int(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["page"][0])
                return pages[page]
            notice_id = url.rsplit("/", 1)[-1].split("?", 1)[0]
            return {"id_edicte": notice_id}
        evidence_xml = '<Evidencia><Parametre nom="EXPEDIENT">TEST-1</Parametre></Evidencia>'

        with tempfile.TemporaryDirectory() as temp, patch(
            "municipio.adapters.santa_eulalia_de_roncana._json_request", side_effect=fake_json
        ), patch("municipio.adapters.santa_eulalia_de_roncana._text_request", return_value=evidence_xml):
            adapter = SantaEulaliaDeRoncanaAdapter("santa-eulalia-de-roncana", {"evidence_dir": temp})
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(["etauler-824820002-101", "etauler-824820002-102"], [x["id"] for x in result.anuncios])
        self.assertEqual("TEST-1", result.anuncios[0]["expediente"])


if __name__ == "__main__":
    unittest.main()
