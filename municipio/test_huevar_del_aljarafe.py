from unittest import TestCase
from unittest.mock import patch

from municipio.adapters.huevar_del_aljarafe import (
    BOARD, HuevarDelAljarafeAyuntamientoAdapter, parse_board_page,
)


def page(ref, title, next_url=""):
    next_link = f'<a href="{next_url}">&gt;</a>' if next_url else ""
    return f'''<html><table class="tablaGrid"><tbody><tr>
    <td class="hidden">41051</td><td class="hidden">{ref}</td>
    <td class="hidden">Edicto</td><td class="hidden">/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={ref}</td>
    <td class="hidden"></td><td>{title}</td><td>Secretaría</td><td>12/01/2026 10:30:00</td>
    <td class="hidden">C</td><td class="hidden">stable-{ref}</td><td>20/01/2026</td><td></td><td></td>
    </tr></tbody></table>{next_link}</html>'''


class HuevarBoardTests(TestCase):
    def test_includes_non_urbanism_notice_and_source_metadata(self):
        rows = parse_board_page(page("24", "APROBACIÓN INICIAL DEL PRESUPUESTO MUNICIPAL"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Edicto")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-12")
        self.assertEqual(rows[0]["fecha_fin"], "2026-01-20")
        self.assertTrue(rows[0]["url"].startswith("https://sedehuevardelaljarafe.dipusevilla.es/"))

    def test_reads_multiple_pages_and_deduplicates(self):
        second = BOARD + "&displaytag.page=2"

        class FakeResponse:
            def __init__(self, body, url):
                self.text, self.url, self.apparent_encoding = body, url, "utf-8"
            def raise_for_status(self):
                pass

        class FakeSession:
            def get(self, url, **kwargs):
                if url == BOARD:
                    return FakeResponse(page("24", "Presupuesto municipal", second), url)
                return FakeResponse(page("23", "Notificación de padrón"), url)

        with patch("municipio.adapters.huevar_del_aljarafe.requests.Session", return_value=FakeSession()):
            result = HuevarDelAljarafeAyuntamientoAdapter("huevar-del-aljarafe").read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

