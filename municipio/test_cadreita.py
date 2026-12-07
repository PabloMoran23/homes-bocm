import unittest
from types import SimpleNamespace
from unittest.mock import patch

from municipio.adapters.cadreita import (
    ARCHIVE_URL,
    CadreitaAyuntamientoAdapter,
    crawl_archive,
    parse_archive_page,
    _iso_date,
)
from municipio.gestiona_board import BoardResult


PAGE_1 = """
<html><body><article class="et_pb_post">
<h2 class="entry-title"><a href="https://cadreita.es/empleo-publico/">Convocatoria de empleo público</a></h2>
<span class="published">Jun 16, 2025</span>
<div class="post-content">Bases y plazo de solicitudes.</div>
</article><a class="next" href="https://cadreita.es/actualidad/anuncios-oficiales/page/2/">»</a></body></html>
"""
PAGE_2 = """
<html><body><article class="et_pb_post">
<h2 class="entry-title"><a href="https://cadreita.es/corte-de-agua/">Aviso de corte de agua</a></h2>
<time datetime="2025-06-17">Jun 17, 2025</time>
<div class="post-content">Aviso general a los vecinos.</div>
</article></body></html>
"""
DETAIL_1 = """
<html><body><article><div class="entry-content"><p>Convocatoria y bases de la plaza.</p>
<a href="/wp-content/uploads/bases-empleo.pdf">Bases</a></div></article>
<div class="post-meta"><a>Anuncios Oficiales</a></div></body></html>
"""
DETAIL_2 = '<article><div class="entry-content">Corte temporal del suministro.</div></article>'


class CadreitaAdapterTests(unittest.TestCase):
    def test_archive_pagination_captures_non_urban_notice_and_attachment(self):
        fixtures = {
            ARCHIVE_URL: PAGE_1,
            "https://cadreita.es/actualidad/anuncios-oficiales/page/2/": PAGE_2,
            "https://cadreita.es/empleo-publico/": DETAIL_1,
            "https://cadreita.es/corte-de-agua/": DETAIL_2,
        }
        rows, pages, truncated = crawl_archive(lambda url: fixtures[url])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)

        employment = next(row for row in rows if row["titulo"] == "Convocatoria de empleo público")
        self.assertEqual(employment["fecha_publicacion"], "2025-06-16")
        self.assertEqual(employment["categoria"], "Anuncios Oficiales")
        self.assertTrue(employment["descripcion"].startswith("Convocatoria y bases de la plaza."))
        self.assertEqual(employment["adjuntos"][0]["url"], "https://cadreita.es/wp-content/uploads/bases-empleo.pdf")

        notice = next(row for row in rows if row["titulo"] == "Aviso de corte de agua")
        self.assertEqual(notice["fecha_publicacion"], "2025-06-17")
        self.assertEqual(notice["url"], "https://cadreita.es/corte-de-agua/")

    def test_archive_parser_has_next_page_and_stable_source_ids(self):
        rows_a, next_url = parse_archive_page(PAGE_1, ARCHIVE_URL)
        rows_b, _ = parse_archive_page(PAGE_1, ARCHIVE_URL)
        self.assertEqual(next_url, "https://cadreita.es/actualidad/anuncios-oficiales/page/2/")
        self.assertEqual(rows_a[0]["id"], rows_b[0]["id"])

    def test_documented_spanish_month_date_is_iso(self):
        self.assertEqual(_iso_date("Ago 12, 2021"), "2021-08-12")
        self.assertEqual(_iso_date("Ene 3, 2025"), "2025-01-03")

    @patch("municipio.adapters.cadreita.read_board")
    @patch("municipio.adapters.cadreita.requests.Session")
    def test_read_anuncios_unions_board_and_archive_records(self, session_cls, read_board_mock):
        board_row = {
            "id": "gestiona-1",
            "url": "https://cadreita.sedelectronica.es/board/doc/",
            "titulo": "Convocatoria de empleo público",
            "fecha_publicacion": "2025-06-16",
        }
        read_board_mock.return_value = BoardResult("https://cadreita.sedelectronica.es/board/", [board_row], 0, False)
        session = session_cls.return_value

        def response_for(url, timeout):
            return SimpleNamespace(url=url, text=fixtures[url], raise_for_status=lambda: None)

        fixtures = {
            ARCHIVE_URL: PAGE_1,
            "https://cadreita.es/actualidad/anuncios-oficiales/page/2/": PAGE_2,
            "https://cadreita.es/empleo-publico/": DETAIL_1,
            "https://cadreita.es/corte-de-agua/": DETAIL_2,
        }
        session.get.side_effect = response_for
        adapter = CadreitaAyuntamientoAdapter("cadreita", {"anuncios_archive_url": ARCHIVE_URL})
        result = adapter.read_anuncios("https://cadreita.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(sum(row["titulo"] == "Convocatoria de empleo público" for row in result.anuncios), 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
