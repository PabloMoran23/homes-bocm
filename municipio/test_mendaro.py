import unittest
from unittest.mock import patch

from municipio.adapters.mendaro import (
    ARCHIVE_URL,
    BOARD_URL,
    MendaroAyuntamientoAdapter,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


def archive_page(page, title, cursor_links):
    links = "".join(f'<a href="{href}">{number}</a>' for number, href in cursor_links)
    return f"""<html><body><div class="documentos"><div class="documento">
      <div class="datos"><div class="titulo"><a href="/documents/1/{page}/doc.pdf/{page}uuid">{title}</a></div>
      <div class="descripcion"><p><strong>Fecha inicio:</strong> 07•02•2025 <strong>Fecha fin:</strong> 20•02•2025</p>
      <p>Expediente 42/2025</p></div></div></div></div>{links}</body></html>"""


class Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class MendaroAdapterTests(unittest.TestCase):
    def test_archive_keeps_non_urbanism_notice_and_explicit_dates(self):
        row = parse_archive_page(archive_page(1, "Aprobación de la Cuenta General", []), ARCHIVE_URL)[0]
        self.assertEqual(row["titulo"], "Aprobación de la Cuenta General")
        self.assertEqual(row["fecha_publicacion"], "2025-02-07")
        self.assertEqual(row["fecha_fin"], "2025-02-20")
        self.assertEqual(row["expediente"], "42/2025")
        self.assertTrue(row["adjuntos"][0].startswith("https://www.mendaro.eus/documents/"))

    def test_read_anuncios_visits_archive_pagination_and_unions_board(self):
        first_url = ARCHIVE_URL + "?asset_cur=1"
        second_url = ARCHIVE_URL + "?asset_cur=2"
        bodies = {
            ARCHIVE_URL: archive_page(1, "Aprobación de la Cuenta General", [(2, second_url)]),
            first_url: archive_page(1, "Aprobación de la Cuenta General", [(2, second_url)]),
            second_url: archive_page(2, "Lista de empleo público", [(2, second_url)]),
        }

        class FakeSession:
            def get(self, url, **kwargs):
                if url not in bodies:
                    # The pagination URL emitted by the real Liferay page keeps extra query fields.
                    if "_cur=2" in url:
                        url = second_url
                    elif "_cur=1" in url:
                        url = first_url
                return Response(url, bodies[url])

        board_row = {"id": "mendaro-board-x", "titulo": "Aviso municipal", "url": BOARD_URL,
                     "fecha_publicacion": "2025-02-07"}
        with patch("municipio.adapters.mendaro.read_board", return_value=BoardResult(BOARD_URL, [board_row], 0, False)), \
             patch("municipio.adapters.mendaro.requests.Session", return_value=FakeSession()):
            result = MendaroAyuntamientoAdapter("mendaro").read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertGreaterEqual(result.clicks, 1)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(titles, {"Aprobación de la Cuenta General", "Lista de empleo público", "Aviso municipal"})


if __name__ == "__main__":
    unittest.main()
