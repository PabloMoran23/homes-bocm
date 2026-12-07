from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.asco import _etaler_records
from municipio.gestiona_board import parse_rows


class AscoAdapterTests(unittest.TestCase):
    def test_gestiona_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = '''<table><tr><td class="class_name"><a href="https://asco.eadministracio.cat/preview-document/11111111-2222-3333-4444-555555555555">Convocatòria de plaça d'administratiu</a></td>
        <td class="class_folderCode">EXP-7/2026</td><td class="class_folderName">Selecció de personal</td>
        <td class="class_boardCategory">Ocupació</td><td class="class_description">Bases de la convocatòria laboral</td>
        <td class="class_dateFrom">05/12/2026</td><td class="class_endDate">20/12/2026</td></tr></table>'''
        rows = parse_rows(page, "https://asco.eadministracio.cat/board/")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(row["expediente"], "EXP-7/2026")
        self.assertEqual(row["procedimiento"], "Selecció de personal")
        self.assertEqual(row["categoria"], "Ocupació")
        self.assertEqual(row["fecha_publicacion"], "2026-12-05")
        self.assertEqual(row["fecha_fin"], "2026-12-20")

    def test_etaler_visits_all_archive_pages_and_keeps_stable_ids(self):
        calls = []

        def fake_json(url, *, data=None, timeout=30):
            calls.append((url, data))
            query = parse_qs(urlparse(url).query)
            if "/api/edictes?" in url:
                state = data["state"]
                page = int(query["page"][0])
                if state == "1":
                    return {"totalEdictes": 0, "totalPages": 0, "edictes": []}
                items = [
                    {"id_edicte": "501", "titol": "Exposició pública d'una ordenança", "descripcio": "Anunci municipal", "data_publicacio": "2026-10-04", "data_retirada": "2026-10-20", "classificacions": [{"concepte": "Procedència", "categoria": "Municipal"}], "tags": ["HISTORIC"]},
                    {"id_edicte": "502", "titol": "Llista d'admesos d'una convocatòria", "descripcio": "Procés selectiu", "data_publicacio": "05/10/2026", "data_retirada": None, "classificacions": [], "tags": []},
                ]
                return {"totalEdictes": 2, "totalPages": 2, "edictes": [items[page]]}
            if "/api/edictes/" in url:
                return {"referencies": [], "esmena": None, "documents": [], "adjunts": []}
            self.fail(f"Unexpected API URL: {url}")

        result = _etaler_records("https://tauler.seu-e.cat", "4301920002", request_json=fake_json)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # two archive pages and the empty current page
        self.assertEqual([x["id"] for x in result.anuncios], ["etauler-4301920002-501", "etauler-4301920002-502"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-10-04")
        self.assertEqual(result.anuncios[0]["categoria"], "Procedència/Municipal")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-10-05")
        self.assertEqual(sum("/api/edictes?" in url for url, _ in calls), 3)


if __name__ == "__main__":
    unittest.main()
