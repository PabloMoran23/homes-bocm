from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.verges import BOARD_URL, ENTITY_ID, VergesAyuntamientoAdapter


class VergesAnnouncementsTest(unittest.TestCase):
    def make_adapter(self):
        return VergesAyuntamientoAdapter("verges")

    def test_reads_active_and_archived_pages_and_keeps_non_urbanism_notice(self):
        adapter = self.make_adapter()
        visited: list[tuple[str, str]] = []
        listing = {
            "1": [[{
                "id_edicte": f"{ENTITY_ID}_active-1",
                "titol": "Convocatòria de plaça d'operari de brigada",
                "descripcio": "Procés selectiu municipal.",
                "data_publicacio": "04/12/2026", "data_retirada": "20/12/2026",
                "classificacions": [{"categoria": "Personal", "subcategoria": "Oferta de treball"}],
                "tags": ["ACTIU"],
            }]],
            "2": [
                [{"id_edicte": f"{ENTITY_ID}_old-1", "titol": "Aprovació d'una ordenança", "data_publicacio": "01/10/2026", "data_retirada": "01/11/2026", "classificacions": [{"categoria": "Normativa", "subcategoria": "Ordenança"}]}],
                [{"id_edicte": f"{ENTITY_ID}_old-2", "titol": "Convocatòria assemblea de regants", "data_publicacio": "02/10/2026", "classificacions": []}],
            ],
        }

        def fake_json(url, body):
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                query = parse_qs(parsed.query)
                state = body["state"]
                page = int(query["page"][0])
                visited.append((state, str(page)))
                return {"totalPages": len(listing[state]), "totalEdictes": sum(map(len, listing[state])), "edictes": listing[state][page]}
            if "/evidencia?" in url:
                raise AssertionError("Evidence uses the text endpoint")
            return {
                "titol": "Convocatòria de plaça d'operari de brigada" if "active-1" in url else "Notice",
                "descripcio": "Procés selectiu municipal.", "classificacions": [],
                "documents": [], "adjunts": [], "tags": ["ACTIU"],
            }

        adapter._fetch_json = fake_json
        adapter._fetch_text = lambda url: '<Evidencia><Parametre nom="EXPEDIENT">EXP-1</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
        result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(visited, [("1", "0"), ("2", "0"), ("2", "1")])
        non_urbanism = next(x for x in result.anuncios if "operari" in x["titulo"])
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-12-04")
        self.assertEqual(non_urbanism["expediente"], "EXP-1")
        self.assertEqual(non_urbanism["archivo"], "bases.pdf")
        self.assertTrue(non_urbanism["url"].startswith("https://"))

    def test_marks_failed_page_as_truncated_and_keeps_prior_rows(self):
        adapter = self.make_adapter()
        def fake_json(url, body):
            query = parse_qs(urlparse(url).query)
            if urlparse(url).path.endswith("/edictes"):
                if body["state"] == "1":
                    return {"totalPages": 1, "edictes": [{"id_edicte": f"{ENTITY_ID}_one", "titol": "Bando", "data_publicacio": "2026-01-02"}]}
                raise OSError("archive unavailable")
            return {"titol": "Bando", "documents": [], "adjunts": [], "classificacions": [], "tags": []}
        adapter._fetch_json = fake_json
        adapter._fetch_text = lambda url: "<Evidencia />"
        result = adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
