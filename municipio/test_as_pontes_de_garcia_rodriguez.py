import unittest
from unittest.mock import patch

import requests

from municipio.adapters.as_pontes_de_garcia_rodriguez import (
    AsPontesAyuntamientoAdapter,
    enrich_detail,
    parse_index,
)


def index_page(items, pages=()):
    cards = "".join(
        f'<div class="noticia"><h3><a href="{href}">{category}</a></h3>'
        f'<p class="fecha">{date}</p><p>{title}</p></div>'
        for href, category, date, title in items
    )
    pager = "".join(f'<a href="?page={page}">{page}</a>' for page in pages)
    return cards + pager


class Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class AsPontesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_and_document_metadata(self):
        html = index_page([
            ("/sxc/es/informacion/tablon/2026/notice-17.html", "PERSONAL", "04/08/26", "Bases da convocatoria")
        ])
        rows, _ = parse_index(html, "https://sede.aspontes.org/sxc/es/informacion/tablon/index.html")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "PERSONAL")
        self.assertEqual(rows[0]["titulo"], "Bases da convocatoria")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-08-04")
        detail = (
            '<div class="col-md-9"><h2>PERSONAL</h2><p>Bases da convocatoria</p>'
            '<p>EXP: 2026/123/ABC</p><a href="/sxc/export/sites/aspontes/recursos/downloads/notice.pdf">PDF</a></div>'
        )
        enriched = enrich_detail(rows[0], detail, rows[0]["url"])
        self.assertEqual(enriched["expediente"], "2026/123/ABC")
        self.assertTrue(enriched["adjuntos"][0]["url"].startswith("https://sede.aspontes.org/"))
        # A word such as "EXPEDIENTE DE EXPROPIACIÓN" is not itself a file number.
        detail_title = '<div class="col-md-9"><h2>URBANISMO</h2><p>EXPEDIENTE DE EXPROPIACIÓN</p></div>'
        self.assertNotIn("expediente", enrich_detail({}, detail_title, rows[0]["url"]))

    def test_reader_visits_pagination_and_deduplicates(self):
        first = "https://sede.aspontes.org/sxc/es/informacion/tablon/index.html"
        second = first + "?page=2"
        notice1 = "/sxc/es/informacion/tablon/2026/notice-1.html"
        notice2 = "/sxc/es/informacion/tablon/2025/notice-2.html"
        bodies = {
            first: index_page([(notice1, "TESORERÍA", "02/06/26", "Aprobación de padrón")], [1, 2]),
            second: index_page([(notice1, "TESORERÍA", "02/06/26", "Aprobación de padrón"),
                                (notice2, "MEDIO AMBIENTE", "14/03/25", "Consulta pública")]),
            "https://sede.aspontes.org" + notice1: '<div class="col-md-9"><h2>TESORERÍA</h2><p>Aprobación de padrón</p></div>',
            "https://sede.aspontes.org" + notice2: '<div class="col-md-9"><h2>MEDIO AMBIENTE</h2><p>Consulta pública</p></div>',
        }

        class FakeSession:
            headers = {}

            def get(self, url, timeout):
                if url not in bodies:
                    raise requests.ConnectionError(url)
                return Response(bodies[url])

        adapter = AsPontesAyuntamientoAdapter("as-pontes-de-garcia-rodriguez")
        adapter.session = FakeSession()
        result = adapter.read_anuncios(first)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "MEDIO AMBIENTE")


if __name__ == "__main__":
    unittest.main()
