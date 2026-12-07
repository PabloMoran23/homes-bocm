import unittest
from unittest.mock import patch

from municipio.adapters.hazas_de_cesto import (
    ARCHIVE_URL,
    BOARD_URL,
    HazasDeCestoAyuntamientoAdapter,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


def archive_page(rows, next_url=None):
    next_link = f'<a rel="next" href="{next_url}">Siguiente</a>' if next_url else ""
    return (
        '<html><body><main class="entry-content"><table>'
        + "".join(rows)
        + "</table>"
        + next_link
        + "</main></body></html>"
    )


class FakeResponse:
    def __init__(self, text, url):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        return FakeResponse(self.pages[url], url)


class HazasDeCestoTests(unittest.TestCase):
    def setUp(self):
        self.adapter = HazasDeCestoAyuntamientoAdapter("hazas-de-cesto")

    def test_non_urbanism_notice_is_captured_without_keyword_filter(self):
        html = archive_page([
            '<tr><td>14/07/26</td><td>Resolución provisional listado de admitidos en bolsa de empleo</td>'
            '<td><a href="https://aytohazasdecesto.es/wp-content/uploads/2026/07/listado.pdf">DESCARGA</a></td></tr>'
        ])
        rows, next_page = parse_archive_page(html, ARCHIVE_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Resolución provisional listado de admitidos en bolsa de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-07-14")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://aytohazasdecesto.es/wp-content/uploads/2026/07/listado.pdf")

    def test_archive_pagination_is_followed_and_deduplicated_with_board(self):
        second = "https://aytohazasdecesto.es/anuncios/page/2/"
        pages = {
            ARCHIVE_URL: archive_page([
                '<tr><td>24/11/26</td><td>Relación de mesas electorales</td><td><a href="/wp-content/uploads/2026/11/mesas.pdf">DESCARGA</a></td></tr>'
            ], second),
            second: archive_page([
                '<tr><td>10/04/2024</td><td>Revisión de alegaciones bolsa de empleo</td><td><a href="/wp-content/uploads/2024/04/alegaciones.pdf">DESCARGA</a></td></tr>'
            ]),
        }
        fake_session = FakeSession(pages)
        board_result = BoardResult(BOARD_URL, [{"id": "gestiona-unique", "titulo": "Notice from board"}], 0, False)
        with patch("municipio.adapters.hazas_de_cesto.read_board", return_value=board_result), patch(
            "municipio.adapters.hazas_de_cesto.requests.Session", return_value=fake_session
        ):
            result = self.adapter.read_anuncios(BOARD_URL)
        self.assertEqual(fake_session.visited, [ARCHIVE_URL, second])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.anuncios[2]["fecha_publicacion"], "2024-04-10")

    def test_stable_ids_and_planning_documents_have_no_invented_dates(self):
        html = '<main class="entry-content"><h3>Normas subsidiarias</h3><a href="/wp-content/uploads/2018/07/MemoriaNormas.pdf">DESCARGAR</a></main>'
        first = self.adapter.parse_projects(html)[0]
        second = self.adapter.parse_projects(html)[0]
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["codigo_ine"], "39031")
        self.assertIsNone(first["fecha_publicacion"])
        self.assertEqual(first["documentos"][0]["url"], "https://aytohazasdecesto.es/wp-content/uploads/2018/07/MemoriaNormas.pdf")


if __name__ == "__main__":
    unittest.main()
