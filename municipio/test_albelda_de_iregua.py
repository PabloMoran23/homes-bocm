import unittest
from unittest.mock import patch

from municipio.adapters.albelda_de_iregua import (
    AlbeldaDeIreguaAdapter,
    BANDOS_URL,
    parse_bandos_page,
)
from municipio.gestiona_board import BoardResult


def _article(slug, title, timestamp="", description=""):
    date = f'<time datetime="{timestamp}">{timestamp}</time>' if timestamp else ""
    return (
        '<article><h2><a href="/index.php/ayuntamiento/bandos/' + slug + '">' + title +
        '</a></h2>' + date + '<p>' + description + '</p>' +
        '<a href="/images/docs/' + slug + '.pdf">Bases</a></article>'
    )


class AlbeldaAdapterTests(unittest.TestCase):
    def test_notice_parser_preserves_category_dates_and_attachment(self):
        html = _article("aviso-1", "Aviso municipal", "2026-03-04T10:00:00+00:00", "Texto íntegro")
        rows, pages = parse_bandos_page(html, BANDOS_URL)
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Aviso municipal")
        self.assertEqual(row["categoria"], "Bandos y Noticias")
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertIn("Texto íntegro", row["descripcion"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.albelda.org/images/docs/aviso-1.pdf")

    def test_archive_pagination_is_followed_and_union_deduplicated(self):
        first = (
            _article("aviso-1", "Aviso municipal", "2026-03-04T10:00:00+00:00") +
            '<ul class="pagination"><li><a href="/index.php/ayuntamiento/bandos?start=5">2</a></li></ul>'
        )
        second = _article("aviso-2", "Aviso empleo público")
        seen = []

        def fake_get(url, user_agent):
            seen.append(url)
            return first if "start=5" not in url else second

        board_result = BoardResult(
            board_url="https://albeldadeiregua.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-public-notice", "titulo": "Edicto de exposición pública"}],
            clicks=2,
            truncated=False,
        )
        adapter = AlbeldaDeIreguaAdapter("albelda-de-iregua")
        with patch("municipio.adapters.albelda_de_iregua.read_board", return_value=board_result), \
             patch("municipio.adapters.albelda_de_iregua._get_text", side_effect=fake_get):
            result = adapter.read_anuncios(board_result.board_url)

        self.assertEqual(len(seen), 2)
        self.assertIn("start=5", seen[1])
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)
        self.assertTrue(any(row["titulo"] == "Aviso empleo público" for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
