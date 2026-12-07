import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.la_granada import BOARD_URL, collect_notices, parse_planning_archive


class FakeTauler:
    def __init__(self):
        self.visited_pages = []

    def __call__(self, url, data=None):
        parsed = urlparse(url)
        if parsed.path.endswith("/edictes"):
            query = parse_qs(parsed.query)
            page = int(query["page"][0])
            self.visited_pages.append(page)
            self.assert_all_filter_fields(data)
            items = [
                {"id_edicte": "101", "titol": "Oferta auxiliar administrativa", "descripcio": "Borsa de treball", "data_publicacio": "2026-02-03", "data_retirada": "2026-02-18", "tags": ["ACTIU"], "classificacions": [{"concepte": "Procedència", "categoria": "Recursos humans", "subcategoria": None}]},
                {"id_edicte": "102", "titol": "Aprovació inicial del pressupost", "descripcio": "Edicte de pressupost", "data_publicacio": "2026-02-01", "data_retirada": None, "tags": ["HISTORIC"], "classificacions": [{"concepte": "Procedència", "categoria": "Gestió econòmica", "subcategoria": None}]},
            ]
            row = items[page]
            return json.dumps({"totalEdictes": 2, "totalPages": 2, "currentPage": page, "edictes": [row]}).encode()
        if "/evidencia?" in url:
            return b'<Evidencia><Parametre nom="EXPEDIENT">RH 4/2026</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'
        if "/documents/" in url:
            return json.dumps({"url": "https://files.example.test/notice.pdf"}).encode()
        if "/edictes/" in parsed.path:
            eid = parsed.path.rsplit("/", 1)[-1]
            return json.dumps({
                "titol": "Oferta auxiliar administrativa" if eid == "101" else "Aprovació inicial del pressupost",
                "classificacions": [{"concepte": "Procedència", "categoria": "Recursos humans" if eid == "101" else "Gestió econòmica", "subcategoria": None}],
                "documents": [{"uuidEdicte": f"uuid-{eid}"}],
                "data_publicacio": "03/02/2026", "data_retirada": "18/02/2026",
            }).encode()
        raise AssertionError(f"Unexpected URL {url}")

    @staticmethod
    def assert_all_filter_fields(data):
        body = json.loads(data)
        if body != {"conceptes": [], "cerca": "", "destacat": None, "state": "0"}:
            raise AssertionError(f"Filtered e-Tauler request: {body}")


class LaGranadaReaderTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_notice(self):
        fetch = FakeTauler()
        result = collect_notices(fetch)

        self.assertEqual(result.board_url, BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(fetch.visited_pages, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(employment["titulo"], "Oferta auxiliar administrativa")
        self.assertEqual(employment["categoria"], "Recursos humans")
        self.assertEqual(employment["fecha_publicacion"], "2026-02-03")
        self.assertEqual(employment["fecha_fin"], "2026-02-18")
        self.assertEqual(employment["expediente"], "RH 4/2026")
        self.assertEqual(employment["archivo"], "bases.pdf")
        self.assertEqual(employment["adjuntos"][0]["url"], "https://tauler.seu-e.cat/api/documents/uuid-101/info?ens=809450006")
        self.assertTrue(employment["url"].startswith("https://"))

    def test_page_cap_marks_capture_truncated(self):
        fetch = FakeTauler()
        result = collect_notices(fetch, max_pages=1)
        self.assertTrue(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 1)

    def test_planning_archive_keeps_published_phase_date_and_document(self):
        html = '''<table><tbody><tr><td><time datetime="2024-05-30">30/05/2024</time></td>
        <td>DOGC</td><td>9173</td><td>Aprovació definitiva<br/>Modificació del POUM</td>
        <td><a href="https://documents.example.test/plan.pdf">PDF</a></td><td></td></tr></tbody></table>'''
        rows = parse_planning_archive(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fase"], "Aprovació definitiva")
        self.assertEqual(rows[0]["titulo"], "Modificació del POUM")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-05-30")
        self.assertEqual(rows[0]["url_documento"], "https://documents.example.test/plan.pdf")


if __name__ == "__main__":
    unittest.main()
