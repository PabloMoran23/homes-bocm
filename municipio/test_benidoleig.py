import unittest
from unittest.mock import patch

from municipio.adapters.benidoleig import (
    ARCHIVE_URL,
    BenidoleigAyuntamientoAdapter,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


def archive(title, url, date_text, next_url=""):
    following = f'<a class="next page-numbers" href="{next_url}">Siguiente →</a>' if next_url else ""
    return f'''<html><article><h2><a href="{url}">{title}</a></h2>
      <time datetime="{date_text}T12:00:00+01:00">{date_text}</time>
      <span class="cat-links"><a href="/category/empleo/">Empleo</a>
      <a href="/category/noticias/tablon-de-anuncios/">Tablón de Anuncios</a></span>
      <div class="entry-summary"><p>Texto publicado</p></div></article>{following}</html>'''


class Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        pass


class BenidoleigTests(unittest.TestCase):
    def test_archive_parser_keeps_non_urbanism_notice_and_explicit_date(self):
        html = archive("Convocatoria de empleo", "https://www.benidoleig.es/empleo/", "2025-03-04")
        rows, next_page = parse_archive_page(html, ARCHIVE_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-04")
        self.assertIn("Empleo", rows[0]["categoria"])

    def test_reader_visits_multiple_archive_pages_and_unions_board(self):
        page2 = ARCHIVE_URL + "page/2/"
        employment = "https://www.benidoleig.es/empleo/"
        subsidy = "https://www.benidoleig.es/subvencion/"
        html1 = archive("Convocatoria de empleo", employment, "2025-03-04", page2)
        html2 = archive("Subvención municipal", subsidy, "2025-03-05")
        post_html = '<main class="entry-content"><h1>Notice</h1><p>Contenido oficial</p><a href="/wp-content/uploads/2025/03/bases.pdf">Bases</a></main>'

        def fake_get(url, **kwargs):
            if url == ARCHIVE_URL:
                return Response(url, html1)
            if url == page2:
                return Response(url, html2)
            if url in (employment, subsidy):
                return Response(url, post_html)
            raise AssertionError(url)

        board_row = {"id": "gestiona-board-1", "titulo": "Guía de certificados", "url": "https://benidoleig.sedelectronica.es/doc"}
        with patch("municipio.adapters.benidoleig.requests.get", side_effect=fake_get), patch(
            "municipio.adapters.benidoleig.read_board",
            return_value=BoardResult("https://benidoleig.sedelectronica.es/board/", [board_row], 0, False),
        ):
            result = BenidoleigAyuntamientoAdapter("benidoleig").read_anuncios(
                "https://benidoleig.sedelectronica.es/board/"
            )

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 4)  # two archive pages plus two post pages
        employment_row = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment_row["fecha_publicacion"], "2025-03-04")
        self.assertEqual(employment_row["adjuntos"][0]["url"], "https://www.benidoleig.es/wp-content/uploads/2025/03/bases.pdf")


if __name__ == "__main__":
    unittest.main()
