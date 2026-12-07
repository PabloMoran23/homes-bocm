import unittest
from unittest.mock import patch

from municipio.adapters.carballeda_de_valdeorras import (
    ARCHIVE_URL,
    BOARD_URL,
    CarballedaDeValdeorrasAdapter,
    parse_archive_page,
    parse_board_page,
)


class CarballedaNoticeParserTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_original_category(self):
        page = """<html><main>
        <section><h2>Bandos</h2><div class="elementor-widget-wrap">
          <div class="elementor-image-box-wrapper"><h3>Convocatoria de reunión vecinal</h3>
          <p>Asamblea informativa de la parroquia.</p><a href="/uploads/convocatoria.pdf">Convocatoria</a></div>
        </div></section></main></html>"""
        rows = parse_board_page(page, "https://concellocarballedavaldeorras.com/?page_id=723")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de reunión vecinal")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://concellocarballedavaldeorras.com/uploads/convocatoria.pdf")

    def test_archive_pagination_and_published_date(self):
        first = """<main><article><h2><a href="/?p=1">Convocatoria de pleno</a></h2>
        <time datetime="2026-11-27T11:26:42+00:00">27 noviembre</time></article>
        <div class="nav-links"><div class="nav-previous"><a href="/?cat=3&amp;paged=2">Entradas anteriores</a></div></div></main>"""
        second = """<main><article><h2><a href="/?p=2">Aprobación definitiva del presupuesto</a></h2>
        <time datetime="2026-11-20T08:00:00+00:00">20 noviembre</time></article></main>"""
        rows1, next_url = parse_archive_page(first, "https://concellocarballedavaldeorras.com/?cat=3")
        rows2, no_next = parse_archive_page(second, next_url)
        self.assertEqual(next_url, "https://concellocarballedavaldeorras.com/?cat=3&paged=2")
        self.assertIsNone(no_next)
        self.assertEqual(rows1[0]["fecha_publicacion"], "2026-11-27")
        self.assertEqual(rows2[0]["titulo"], "Aprobación definitiva del presupuesto")
        self.assertNotEqual(rows1[0]["id"], rows2[0]["id"])

    def test_bad_dates_are_not_invented(self):
        page = "<main><article><h2><a href='/?p=3'>Aviso municipal</a></h2><time datetime='fecha'>hoy</time></article></main>"
        rows, next_url = parse_archive_page(page)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertIsNone(next_url)

    def test_adapter_follows_every_archive_page(self):
        first_url = ARCHIVE_URL
        second_url = ARCHIVE_URL + "&paged=2"
        pages = {
            BOARD_URL: "<html><main></main></html>",
            first_url: """<main><article><h2><a href="/?p=11">Aviso de tráfico</a></h2>
            <time datetime="2026-11-27T11:00:00+00:00">27 noviembre</time></article>
            <div class="nav-links"><div class="nav-previous"><a href="/?cat=3&amp;paged=2">Anterior</a></div></div></main>""",
            second_url: """<main><article><h2><a href="/?p=12">Convocatoria de pleno</a></h2>
            <time datetime="2026-11-20T08:00:00+00:00">20 noviembre</time></article></main>""",
        }
        with patch("municipio.adapters.carballeda_de_valdeorras._fetch", side_effect=pages.__getitem__):
            result = CarballedaDeValdeorrasAdapter("carballeda-de-valdeorras").read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aviso de tráfico", "Convocatoria de pleno"})

    def test_failed_later_page_keeps_rows_and_marks_partial(self):
        first_url = ARCHIVE_URL
        second_url = ARCHIVE_URL + "&paged=2"
        pages = {
            BOARD_URL: "<html><main></main></html>",
            first_url: """<main><article><h2><a href="/?p=21">Corte de tráfico</a></h2></article>
            <div class="nav-links"><div class="nav-previous"><a href="/?cat=3&amp;paged=2">Anterior</a></div></div></main>""",
        }
        def fetch(url):
            if url == second_url:
                raise OSError("temporary archive failure")
            return pages[url]
        with patch("municipio.adapters.carballeda_de_valdeorras._fetch", side_effect=fetch):
            result = CarballedaDeValdeorrasAdapter("carballeda-de-valdeorras").read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
