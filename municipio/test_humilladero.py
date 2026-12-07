import unittest

from municipio.adapters.humilladero import BOARD_URL, HumilladeroAyuntamientoAdapter, parse_page


def _row(date, title, unit, description, source_id):
    return f'''
    <tr><!-- listado de anuncios disponibles -->
      <td>{date}</td><td>{title}</td><td>{unit}</td><td>{description}</td>
      <td><form id="form_{source_id}"><input name="ID" value="{source_id}">
      <input id="ID_TKN{source_id}" value="token"></form></td>
    </tr>'''


def _page(rows, next_url=None):
    link = f'<a rel="next" href="{next_url}">Siguiente</a>' if next_url else ""
    return f'<table class="card-list-table">{rows}</table>{link}'


class HumilladeroReaderTests(unittest.TestCase):
    def test_capture_includes_non_urbanism_notice_and_paginates(self):
        page_one = "https://sede.malaga.es/humilladero/tablon-de-anuncios/?page=1"
        page_two = "https://sede.malaga.es/humilladero/tablon-de-anuncios/?page=2"
        pages = {
            page_one: _page(
                _row("17/11/2026", "Anuncio Oferta Empleo Público 2026", "Alcaldía", "Oferta pública", "doc-1"),
                page_two,
            ),
            page_two: _page(
                _row("20/07/2026", "Bando mosquito del Nilo 2026", "Alcaldía", "Aviso sanitario", "doc-2")
            ),
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = HumilladeroAyuntamientoAdapter.read_board(page_one, fetch=fetch)

        self.assertEqual(visited, [page_one, page_two])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Anuncio Oferta Empleo Público 2026", "Bando mosquito del Nilo 2026"},
        )
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-17")
        self.assertEqual(result.board_url, page_one)

    def test_real_board_page_is_recognized(self):
        rows = _row("06/05/2025", "Certificado de acuerdo", "Secretaría", "Publicación", "ref-1")
        records, next_url = parse_page(_page(rows), BOARD_URL)
        self.assertIsNone(next_url)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["url"], BOARD_URL)


if __name__ == "__main__":
    unittest.main()
