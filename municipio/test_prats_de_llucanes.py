import unittest
from unittest.mock import patch

from municipio.adapters.prats_de_llucanes import (
    BOARD_URL,
    ENS_ID,
    PratsDeLlucanesAyuntamientoAdapter,
    parse_planning,
)


class PratsDeLlucanesReaderTests(unittest.TestCase):
    def setUp(self):
        self.adapter = PratsDeLlucanesAyuntamientoAdapter("prats-de-llucanes")

    def test_reads_nonutrbanism_notice_and_original_metadata(self):
        responses = {
            "page=0": {
                "totalEdictes": 1,
                "edictes": [{
                    "id_edicte": "817120002_42",
                    "titol": "Convocatòria de personal de brigada",
                    "descripcio": "Bases de la convocatòria",
                    "data_publicacio": "2026-03-04",
                    "data_retirada": "2026-03-20",
                    "tags": ["ACTIU"],
                }],
            },
            "/api/edictes/817120002_42?": {
                "id_edicte": "817120002_42",
                "titol": "Convocatòria de personal de brigada",
                "descripcio": "Bases de la convocatòria",
                "data_publicacio": "04/03/2026",
                "data_retirada": "20/03/2026",
                "tags": ["ACTIU"],
                "classificacions": [
                    {"concepte": "Matèries", "categoria": "Ocupació", "subcategoria": None, "tipus": 2},
                    {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci", "tipus": 1},
                ],
                "documents": [{"uuidEdicte": "doc-uuid"}],
                "adjunts": [],
                "referencies": [],
            },
        }

        def fetch(url):
            if "page=0" in url:
                return responses["page=0"]
            if "/api/edictes/817120002_42?" in url:
                return responses["/api/edictes/817120002_42?"]
            self.fail(f"Unexpected URL {url}")

        result = self.adapter.read_anuncios(BOARD_URL, fetch_json=fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria de personal de brigada")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-04")
        self.assertEqual(notice["categoria"], "Ocupació")
        self.assertEqual(notice["procedimiento"], "Publicació / Anunci")
        self.assertTrue(notice["adjuntos"][0]["url"].startswith("https://"))

    def test_follows_all_pages_and_deduplicates_by_official_notice_id(self):
        calls = []
        page_rows = {
            0: [
                {"id_edicte": "one", "titol": "First", "tags": ["ACTIU"]},
                {"id_edicte": "two", "titol": "Second", "tags": ["HISTORIC"]},
            ],
            1: [
                {"id_edicte": "two", "titol": "Second duplicate", "tags": ["HISTORIC"]},
                {"id_edicte": "three", "titol": "Third", "tags": ["HISTORIC"]},
            ],
        }

        def fetch(url):
            calls.append(url)
            if "/api/edictes?" in url:
                page = int(url.split("page=")[1].split("&")[0])
                return {"totalEdictes": 3, "edictes": page_rows[page]}
            edict_id = url.split("/api/edictes/")[1].split("?")[0]
            return {"id_edicte": edict_id, "titol": edict_id, "classificacions": [], "documents": []}

        with patch("municipio.adapters.prats_de_llucanes.PAGE_SIZE", 2):
            result = self.adapter.read_anuncios(BOARD_URL, fetch_json=fetch, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"one", "two", "three"})
        self.assertEqual(len([url for url in calls if "/api/edictes?" in url]), 2)

    def test_parses_dedicated_cido_planning_row(self):
        html = """
        <table><tr><th>Data</th><th>Butlletí</th><th>Núm.</th><th>Descripció</th><th>Més informació</th></tr>
        <tr><td>26/02/2026</td><td>DOGC</td><td>9613</td>
        <td>Aprovació definitiva de modificació del POUM</td>
        <td><a href="https://portaldogc.gencat.cat/doc.pdf">PDF</a></td></tr></table>
        """
        rows = parse_planning(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-26")
        self.assertEqual(rows[0]["fase"], "aprovació definitiva")
        self.assertEqual(rows[0]["url_documento"], "https://portaldogc.gencat.cat/doc.pdf")

    def test_keeps_partial_results_and_marks_failed_later_page_truncated(self):
        def fetch(url):
            if "/api/edictes?" in url:
                if "page=0" in url:
                    return {"totalEdictes": 4, "edictes": [
                        {"id_edicte": "one", "titol": "One"},
                        {"id_edicte": "two", "titol": "Two"},
                    ]}
                raise OSError("temporary page failure")
            edict_id = url.split("/api/edictes/")[1].split("?")[0]
            return {"id_edicte": edict_id, "titol": edict_id}

        with patch("municipio.adapters.prats_de_llucanes.PAGE_SIZE", 2):
            result = self.adapter.read_anuncios(BOARD_URL, fetch_json=fetch, sleep=lambda _: None)
        self.assertTrue(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"one", "two"})


if __name__ == "__main__":
    unittest.main()
