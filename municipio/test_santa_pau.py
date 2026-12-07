import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.santa_pau import BOARD_API, SantaPauAyuntamientoAdapter


class SantaPauAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        pages = {
            0: {"totalPages": 2, "totalEdictes": 2, "edictes": [{
                "id_edicte": "1718480001_1", "titol": "Convocatòria de plaça administrativa",
                "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-03-02",
                "data_retirada": "2026-03-20", "tags": ["ACTIU"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos Humans",
                                     "subcategoria": "Dotació de personal"}],
            }]},
            1: {"totalPages": 2, "totalEdictes": 2, "edictes": [{
                "id_edicte": "1718480001_2", "titol": "Aprovació inicial del POUM",
                "descripcio": "Informació pública", "data_publicacio": "2026-03-03",
                "data_retirada": "2026-04-03", "tags": ["ACTIU"], "classificacions": [],
            }]},
        }

        def fake_fetch(url, **kwargs):
            if url.startswith(BOARD_API + "/edictes?"):
                page = int(parse_qs(urlparse(url).query)["page"][0])
                return json.dumps(pages[page]).encode()
            return b"<html><body>No BOP mirror records</body></html>"

        adapter = SantaPauAyuntamientoAdapter("santa-pau", {"fetch": fake_fetch, "skip_detail_enrichment": True})
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=1718480001")
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        staffing = next(row for row in result.anuncios if "administrativa" in row["titulo"])
        self.assertEqual(staffing["categoria"], "Recursos Humans")
        self.assertEqual(staffing["fecha_publicacion"], "2026-03-02")

    def test_failed_later_page_marks_partial_capture(self):
        calls = 0

        def fake_fetch(url, **kwargs):
            nonlocal calls
            if url.startswith(BOARD_API + "/edictes?"):
                page = int(parse_qs(urlparse(url).query)["page"][0])
                if page == 1:
                    raise OSError("temporary page failure")
                calls += 1
                return json.dumps({"totalPages": 2, "totalEdictes": 2, "edictes": [{
                    "id_edicte": "1718480001_1", "titol": "Anunci general",
                    "classificacions": [],
                }]}).encode()
            return b"<html></html>"

        result = SantaPauAyuntamientoAdapter("santa-pau", {"fetch": fake_fetch, "skip_detail_enrichment": True}).read_anuncios(
            "https://tauler.seu-e.cat/inici?idEns=1718480001")
        self.assertEqual(calls, 1)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
