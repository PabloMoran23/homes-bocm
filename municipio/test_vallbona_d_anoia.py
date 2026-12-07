from __future__ import annotations

import json
import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.vallbona_d_anoia import (
    API, BOARD, ENS, parse_notice, parse_planning, read_board,
)


class VallbonaNoticeTests(unittest.TestCase):
    def test_notice_keeps_non_urbanism_category_and_metadata(self):
        item = {
            "id_edicte": "9001", "titol": "Convocatòria de subvencions", "descripcio": "Bases per a ajuts",
            "data_publicacio": "2026-03-04", "data_retirada": "2026-03-30", "tags": ["HISTORIC"],
            "classificacions": [{"concepte": "Matèries", "categoria": "Subvencions", "subcategoria": "Ajuts"}],
        }
        row = parse_notice(item)
        self.assertEqual(row["id"], f"etauler-{ENS}-9001")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertEqual(row["fecha_fin"], "2026-03-30")
        self.assertEqual(row["categoria"][0]["categoria"], "Subvencions")
        self.assertEqual(row["procedimiento"], "Ajuts")
        self.assertIn("9001", row["url"])

    def test_reader_visits_all_pages_and_deduplicates(self):
        entries = [
            {"id_edicte": "1", "titol": "Ordenança", "data_publicacio": "2026-01-02", "classificacions": []},
            {"id_edicte": "2", "titol": "Oferta laboral", "data_publicacio": "2026-01-03", "classificacions": []},
            {"id_edicte": "3", "titol": "Ajut escolar", "data_publicacio": "2026-01-04", "classificacions": []},
        ]
        calls = []

        def fake_fetch(url, data):
            calls.append(url)
            parsed = urlparse(url)
            if "/api/edictes?" in url:
                query = parse_qs(parsed.query)
                page = int(query["page"][0])
                chunk = entries[page * 2:(page + 1) * 2]
                return json.dumps({"totalEdictes": 3, "totalPages": 2, "currentPage": page, "edictes": chunk}).encode()
            if "/evidencia?" in url:
                return b"<Evidencia><Parametre nom='EXPEDIENT'>EXP-1</Parametre><Parametre nom='FITXER'>document.pdf</Parametre></Evidencia>"
            notice_id = parsed.path.rsplit("/", 1)[-1]
            entry = next(row for row in entries if row["id_edicte"] == notice_id)
            detail = {**entry, "classificacions": [{"concepte": "Matèries", "categoria": "Altres"}],
                      "documents": [{"uuidEdicte": f"uuid-{notice_id}"}], "adjunts": [], "tags": ["HISTORIC"]}
            return json.dumps(detail).encode()

        result = read_board(BOARD, fetch=fake_fetch, page_size=2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["expediente"], "EXP-1")
        self.assertEqual(result.anuncios[0]["archivo"], "document.pdf")
        self.assertTrue(any("page=1" in call for call in calls))
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)

    def test_empty_board_only_complete_when_api_confirms_empty(self):
        def fake_fetch(url, data):
            return b'{"totalEdictes":0,"totalPages":0,"currentPage":0,"edictes":[]}'
        result = read_board(BOARD, fetch=fake_fetch)
        self.assertEqual(result.anuncios, [])
        self.assertFalse(result.truncated)


class VallbonaPlanningTests(unittest.TestCase):
    def test_planning_records_are_distinct_and_have_stable_ids(self):
        rows = parse_planning({"totals": 1, "llistat": [{
            "codi": "123", "municipi": "Vallbona d'Anoia", "instrumentca": "Normes subsidiàries",
            "tema": "Modificació puntual", "vigencia": "SI", "data": "2020-05-06 00:00:00.0",
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "vallbona-rpuc-123")
        self.assertEqual(rows[0]["fecha"], "2020-05-06")
        self.assertEqual(rows[0]["codigo_ine"], "08292")


if __name__ == "__main__":
    unittest.main()
