import unittest
from unittest.mock import patch

from municipio.adapters.ardales import ArdalesAyuntamientoAdapter, parse_page
from municipio.gestiona_board import BoardResult


def page(title, date, record_id, next_href=""):
    next_link = f'<a rel="next" href="{next_href}">Siguiente</a>' if next_href else ""
    return f'''<html><title>Tablón de anuncios</title><table><tr>
    <td>FECHA: {date}</td><td>TÍTULO: {title}</td><td>UNIDAD TRAMITADORA: Secretaría</td>
    <td>DESCRIPCIÓN: Edicto municipal público.</td><td><form id="form-{record_id}"><input name="ID" value="{record_id}"></form></td>
    </tr></table>{next_link}</html>'''


class ArdalesNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_page(page("EDICTO PADRÓN DE TASAS", "01/12/2026", "notice-1"), "https://sede.malaga.es/ardales/tablon-de-anuncios/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "EDICTO PADRÓN DE TASAS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["procedimiento"], "Secretaría")

    def test_follows_all_public_pages_and_deduplicates(self):
        first_url = "https://sede.malaga.es/ardales/tablon-de-anuncios/"
        second_url = first_url + "?pagina=2"
        responses = {
            first_url: page("EDICTO FISCAL", "01/12/2026", "notice-1", "?pagina=2"),
            second_url: page("BOLSA DE EMPLEO", "02/12/2026", "notice-2"),
        }

        class Response:
            def __init__(self, url):
                self.url, self.text = url, responses[url]
            def raise_for_status(self):
                pass

        class Session:
            headers = {}
            def get(self, url, timeout):
                return Response(url)

        with patch("municipio.adapters.ardales.requests.Session", return_value=Session()):
            result = ArdalesAyuntamientoAdapter("ardales").read_anuncios(first_url)
        self.assertIsInstance(result, BoardResult)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["EDICTO FISCAL", "BOLSA DE EMPLEO"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
