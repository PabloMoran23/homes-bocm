import json
import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.ribes_de_freser import (
    ARCHIVE_URL,
    BOP_URL,
    RibesDeFreserAdapter,
    parse_archive_page,
    parse_bop_page,
    parse_planning_page,
)


def archive_page(page, notices):
    return json.dumps({"totalEdictes": 2, "totalPages": 2, "currentPage": page, "edictes": notices})


class RibesDeFreserAdapterTests(unittest.TestCase):
    def test_archive_parser_keeps_dates_and_original_category(self):
        rows, total_pages, page = parse_archive_page({
            "totalPages": 1,
            "currentPage": 0,
            "edictes": [{
                "id_edicte": "1714500000_123", "titol": "Subvencions per a entitats",
                "descripcio": "Bases aprovades", "data_publicacio": "2026-03-04",
                "data_retirada": None,
                "classificacions": [{"concepte": "Matèria", "categoria": "Subvencions"}],
            }],
        })
        self.assertEqual((total_pages, page), (1, 0))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertIn("Subvencions", rows[0]["categoria"])
        self.assertIn("evidencia", rows[0]["adjuntos"][0])

    def test_reads_all_archive_and_bop_pages_and_keeps_non_urbanism_notice(self):
        records = [
            {"id_edicte": "1714500000_1", "titol": "Subvencions per a entitats", "descripcio": "Bases", "data_publicacio": "2026-03-04", "classificacions": [{"concepte": "Matèria", "categoria": "Subvencions"}]},
            {"id_edicte": "1714500000_2", "titol": "Aprovació d'una ordenança fiscal", "descripcio": "Aprovació inicial", "data_publicacio": "2026-03-05", "classificacions": []},
        ]
        requests = []

        def fetch(url):
            requests.append(url)
            if url.startswith("https://tauler.seu-e.cat/api/edictes?"):
                page = int(parse_qs(urlparse(url).query)["page"][0])
                return archive_page(page, [records[page]])
            if url.startswith("https://tauler.seu-e.cat/api/edictes/"):
                notice_id = url.split("/api/edictes/", 1)[1].split("?", 1)[0]
                notice = next(row for row in records if row["id_edicte"] == notice_id)
                return json.dumps({
                    "titol": notice["titol"], "descripcio": notice["descripcio"],
                    "data_publicacio": notice["data_publicacio"], "data_retirada": None,
                    "classificacions": notice["classificacions"], "referencies": [],
                    "documents": [], "adjunts": [],
                })
            if url == BOP_URL:
                return '<article><a href="https://ssl4.ddgi.cat/bop/document/one">Edicte BOP 1</a></article><a rel="next" href="?page=2">Següent</a>'
            if url == "https://ajribesdefreser.cat/seu-electronica/edictes/?page=2":
                return '<article><a href="https://ssl4.ddgi.cat/bop/document/two">Edicte BOP 2</a></article>'
            raise AssertionError(url)

        result = RibesDeFreserAdapter("ribes-de-freser").read_anuncios(ARCHIVE_URL, fetch=fetch)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Subvencions per a entitats", titles)
        self.assertIn("Edicte BOP 2", titles)
        self.assertEqual(len(result.anuncios), 4)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 4)
        self.assertTrue(any("page=1" in request for request in requests))

    def test_bop_parser_resolves_next_page(self):
        rows, next_page = parse_bop_page(
            "<a href=\"https://ssl4.ddgi.cat/bop/123\">Aprovació d'una beca</a><a rel=\"next\" href=\"?page=2\">Següent</a>",
            BOP_URL,
        )
        self.assertEqual(rows[0]["titulo"], "Aprovació d'una beca")
        self.assertEqual(next_page, BOP_URL + "?page=2")

    def test_planning_record_has_no_invented_dates_or_geometry(self):
        page = '''<h1>Planejament urbanístic</h1><a href="https://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&amp;municipiSel=17145">RPUC</a><a href="https://seu-e.cat/documents/28164/0/PAU/uuid">Modificació PAU R rb1 i R rb2 (2023)</a>'''
        records = parse_planning_page(page)
        self.assertEqual(len(records), 1)
        self.assertIsNone(records[0]["fecha_publicacion"])
        self.assertIsNone(records[0]["geometry"])


if __name__ == "__main__":
    unittest.main()
