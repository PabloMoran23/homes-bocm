import unittest
from unittest.mock import patch

from municipio.adapters.chozas_de_canales import (
    ARCHIVE_URL, HOME_URL, ChozasDeCanalesAyuntamientoAdapter,
    PLANNING_URL, parse_archive_page, parse_home_index, parse_planning_page,
)
from municipio.gestiona_board import BoardResult


def archive_page(title, attachment, next_href=""):
    next_link = f'<a href="{next_href}">Siguiente »</a>' if next_href else ""
    return f'''<html><table><tr><th>Fecha</th><th>Documento</th></tr>
      <tr><td><a href="{attachment}">Descargar</a></td><td>12/03/2024</td><td>{title}</td></tr>
      </table>{next_link}</html>'''


def home_page(article_href, next_href=""):
    next_link = f'<a href="{next_href}">‹ Anterior</a>' if next_href else ""
    return f'''<div class="widget-blog"><div class="widget-blog_post">
      <a href="{article_href}">Bando de corte de agua</a><p>Publicado 12/03/2024</p>
      </div>{next_link}</div>'''


class ChozasDeCanalesAdapterTests(unittest.TestCase):
    def test_archive_captures_non_urbanism_notice_and_date(self):
        rows, next_url = parse_archive_page(
            ARCHIVE_URL,
            archive_page("Convocatoria de empleo de auxiliar administrativo", "/data/documents/empleo.pdf"),
        )
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo de auxiliar administrativo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-12")
        self.assertEqual(rows[0]["url"], "https://aytochozasdecanales.es/data/documents/empleo.pdf")

    def test_archive_pagination_is_followed_and_union_deduplicated(self):
        second = "https://aytochozasdecanales.es/tablon-de-anuncios/?page=2"
        first_html = archive_page("Aviso de obras", "/data/documents/obras.pdf", second)
        second_html = archive_page("Anuncio de padrón tributario", "/data/documents/padron.pdf")
        adapter = ChozasDeCanalesAyuntamientoAdapter("chozas-de-canales")
        responses = {ARCHIVE_URL: first_html, second: second_html}
        adapter._fetch = lambda url: responses[url] if url in responses else '<div class="widget-blog"></div>'
        active = BoardResult(ARCHIVE_URL, [], 0, False)
        with patch("municipio.adapters.chozas_de_canales.read_board", return_value=active):
            result = adapter.read_anuncios(ARCHIVE_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Aviso de obras", "Anuncio de padrón tributario"})

    def test_archive_loop_sets_truncated(self):
        second = ARCHIVE_URL + "?page=2"
        third = ARCHIVE_URL + "?page=3"
        pages = {
            ARCHIVE_URL: archive_page("Convocatoria", "/data/documents/a.pdf", second),
            second: archive_page("Convocatoria 2", "/data/documents/b.pdf", third),
            third: archive_page("Convocatoria 3", "/data/documents/c.pdf", second),
        }
        adapter = ChozasDeCanalesAyuntamientoAdapter("chozas-de-canales")
        adapter._fetch = lambda url: pages[url] if url in pages else '<div class="widget-blog"></div>'
        active = BoardResult(ARCHIVE_URL, [], 0, False)
        with patch("municipio.adapters.chozas_de_canales.read_board", return_value=active):
            result = adapter.read_anuncios(ARCHIVE_URL)
        self.assertTrue(result.truncated)

    def test_home_feed_pagination(self):
        page1, next_page = parse_home_index(HOME_URL, home_page("inicio/bando-uno/", "page/2/"))
        page2, following = parse_home_index(next_page, home_page("/inicio/bando-dos/"))
        self.assertEqual(page1[0]["fecha_publicacion"], "2024-03-12")
        self.assertEqual(page2[0]["url"], "https://aytochozasdecanales.es/inicio/bando-dos/")
        self.assertIsNone(following)

    def test_planning_inventory_keeps_official_document_url_without_inferred_date(self):
        rows = parse_planning_page(
            PLANNING_URL,
            '<table><tr><td><a href="/data/documents/plan.pdf">Descargar</a></td>'
            '<td>Normas Subsidiarias · Memoria</td></tr></table>',
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://aytochozasdecanales.es/data/documents/plan.pdf")
        self.assertNotIn("fecha", rows[0])


if __name__ == "__main__":
    unittest.main()
