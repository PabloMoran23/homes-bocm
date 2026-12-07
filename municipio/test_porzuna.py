import unittest
from unittest.mock import patch

from municipio.adapters.porzuna import (
    ARCHIVE_URL,
    PorzunaAyuntamientoAdapter,
    parse_archive_page,
    parse_archive_post,
)
from municipio.gestiona_board import BoardResult


class PorzunaArchiveTests(unittest.TestCase):
    def test_archive_pagination_and_non_urbanism_notice(self):
        page_one = '''<article><a href="/tablon-de-anuncios/corte-de-caminos/">Corte temporal del tránsito público en caminos municipales</a></article>
            <a class="next page-numbers" href="https://porzuna.es/tablon-de-anuncios/page/2/">Siguiente →</a>'''
        page_two = '''<article><a href="/tablon-de-anuncios/bases-subvencion/">Bases de subvención cultural</a></article>'''
        posts = {
            "https://porzuna.es/tablon-de-anuncios/corte-de-caminos/": '''<div class="elementor-location-single post-1 categorias-noticias"><h2>Corte temporal del tránsito público en caminos municipales</h2><div class="elementor-widget-text-editor">Se informa del corte temporal de caminos por actividad cinegética.</div><a href="https://porzuna.es/wp-content/uploads/bando.pdf">Bando</a><script type="application/ld+json">{"@graph":[{"datePublished":"2026-12-04T13:03:51+00:00"}]}</script></div>''',
            "https://porzuna.es/tablon-de-anuncios/bases-subvencion/": '''<div class="elementor-location-single post-2"><h2>Bases de subvención cultural</h2><div class="elementor-widget-text-editor">Bases aprobadas por el Ayuntamiento.</div></div>''',
        }
        self.assertEqual(len(parse_archive_page(ARCHIVE_URL, page_one)[0]), 1)
        row = parse_archive_post("https://porzuna.es/tablon-de-anuncios/corte-de-caminos/", posts["https://porzuna.es/tablon-de-anuncios/corte-de-caminos/"])
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["adjuntos"][0]["url"], "https://porzuna.es/wp-content/uploads/bando.pdf")

        adapter = PorzunaAyuntamientoAdapter("porzuna", {"archive_url": ARCHIVE_URL})
        pages = {ARCHIVE_URL: page_one, "https://porzuna.es/tablon-de-anuncios/page/2/": page_two, **posts}
        with patch("municipio.adapters.porzuna.read_board", return_value=BoardResult(ARCHIVE_URL, [], 2, False)):
            with patch.object(adapter, "_fetch", side_effect=lambda url: pages[url]):
                result = adapter.read_anuncios(ARCHIVE_URL)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(titles, {"Corte temporal del tránsito público en caminos municipales", "Bases de subvención cultural"})
        self.assertIn("web_municipal", {row["fuente_origen"] for row in result.anuncios})
        self.assertEqual(result.clicks, 4)  # two Gestiona clicks plus both archive pages
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
