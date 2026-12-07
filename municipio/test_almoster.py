import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.almoster import (
    MUNICIPAL_BOARD,
    read_sources,
    parse_etauler_page,
)


class Response:
    def __init__(self, data=None, text="", url=""):
        self._data = data
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None

    def json(self):
        return self._data


class AlmosterAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_iso_dates(self):
        rows = parse_etauler_page({"edictes": [{
            "id_edicte": 7001,
            "titol": "Convocatòria de plaça d'auxiliar administratiu",
            "descripcio": "Selecció de personal laboral.",
            "data_publicacio": "2026-10-04",
            "data_retirada": "2026-10-20",
            "classificacions": [{"concepte": "Procedència", "categoria": "Publicació", "subcategoria": "Personal"}],
            "tags": ["HISTORIC"],
        }]})
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Convocatòria de plaça d'auxiliar administratiu")
        self.assertEqual(row["fecha_publicacion"], "2026-10-04")
        self.assertEqual(row["fecha_fin"], "2026-10-20")
        self.assertEqual(row["categoria"], "Publicació")
        self.assertEqual(row["procedimiento"], "Personal")
        self.assertTrue(row["url"].startswith("https://"))

    def test_reader_visits_all_pages_and_unions_municipal_board(self):
        calls = []
        page_items = {
            0: [{"id_edicte": "101", "titol": "Anunci d'aprovació del pressupost", "data_publicacio": "2026-01-02"}],
            1: [{"id_edicte": "102", "titol": "Convocatòria d'ocupació pública", "data_publicacio": "2026-01-03"}],
        }

        def fake_get(url, **kwargs):
            calls.append(url)
            if url == MUNICIPAL_BOARD:
                html = '''<html><body><h2>Edictes</h2><div class="elementor-widget-text-editor">
                  Anunci de tall d'aigua. Publicat el 03/02/2026.
                  <a href="https://almoster.cat/wp-content/uploads/2026/01/tall-aigua.pdf">Publicació</a>
                </div></body></html>'''
                return Response(text=html, url=url)
            if "/api/edictes?" in url:
                params = parse_qs(urlparse(url).query)
                page = int(params["page"][0])
                return Response(data={"totalPages": 2, "currentPage": page, "totalEdictes": 2, "edictes": page_items[page]})
            if "/api/edictes/" in url:
                eid = url.rsplit("/", 1)[-1].split("?", 1)[0]
                return Response(data={"documents": [{"uuidEdicte": f"doc-{eid}"}], "adjunts": [], "referencies": [], "tags": []})
            raise AssertionError(f"Unexpected URL: {url}")

        result = read_sources(get=fake_get, page_size=1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len([u for u in calls if "/api/edictes?" in u]), 2)
        self.assertEqual(len(result.anuncios), 3)
        by_title = {x["titulo"]: x for x in result.anuncios}
        # Employment is a non-urbanism notice and is retained without filtering.
        self.assertIn("Convocatòria d'ocupació pública", by_title)
        self.assertTrue(by_title["Anunci d'aprovació del pressupost"]["adjuntos"][0].startswith("https://tauler.seu-e.cat/api/documents/"))
        web_row = next(row for title, row in by_title.items() if title.startswith("Anunci de tall d'aigua"))
        self.assertEqual(web_row["fuente"], "web_municipal")
        self.assertTrue(web_row["adjuntos"][0].startswith("https://"))
        self.assertIn("2026-02-03", web_row["fechas_mencionadas"])


if __name__ == "__main__":
    unittest.main()
