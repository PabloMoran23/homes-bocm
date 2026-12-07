import unittest
from unittest.mock import patch

import requests

from municipio.adapters.badolatosa import BOARD_URL, BadolatosaAyuntamientoAdapter, parse_page


def _row(reference, title, published, expiry="15/12/2026"):
    permanent = f"https://sede.badolatosa.es/tablon-1.0/do/entradaPublica?ine=41014&referencia={reference}"
    return f"""<tr><td class="hidden">41014</td><td class="hidden">{reference}</td>
    <td class="hidden">ALCALDIA</td><td class="hidden">/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=ref{reference}</td>
    <td class="hidden"></td><td>{title}</td><td>ALCALDE</td><td>{published}</td>
    <td class="hidden">C</td><td class="hidden">{permanent}</td><td>{expiry}</td><td></td></tr>"""


def _page(rows, next_url=None, complete=True):
    nav = f'<div class="pagelinks"><a href="{next_url}">&gt;</a></div>' if next_url else ""
    status = "Registros: 1, mostrando todos" if complete else "Registros: 1-1 de 2"
    return f"""<html><table id="row"><tbody>{''.join(rows)}</tbody></table>
    <div>{status}</div>{nav}</html>"""


def _response(url, body):
    response = requests.Response()
    response.status_code = 200
    response.url = url
    response.encoding = "iso-8859-1"
    response._content = body.encode("iso-8859-1")
    return response


class BadolatosaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = BadolatosaAyuntamientoAdapter()

    def test_parses_non_urbanism_employment_notice_and_documented_dates(self):
        html = _page([_row("400", "LISTA PROVISIONAL DE PERSONAS ADMITIDAS EN PROCESO SELECTIVO", "04/12/2026 13:53:44")])
        rows = parse_page(html, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-15")
        self.assertEqual(rows[0]["expediente"], "400")
        self.assertTrue(rows[0]["url"].startswith("https://sede.badolatosa.es/"))
        self.assertEqual(rows[0]["adjuntos"][0]["url"], rows[0]["url"])

    def test_reads_all_pages_and_deduplicates_stable_ids(self):
        second = "https://sede.badolatosa.es/tablon-1.0/do/entradaPublica?ine=41014&page=2"
        first_html = _page([_row("400", "AVISO LABORAL", "04/12/2026 13:53:44")], second, complete=False)
        second_html = _page([_row("399", "NOMBRAMIENTO DEL TRIBUNAL", "04/12/2026 11:45:08")])
        responses = {BOARD_URL: _response(BOARD_URL, first_html), second: _response(second, second_html)}
        with patch("municipio.adapters.badolatosa.requests.Session.get", side_effect=lambda url, **kwargs: responses[url]):
            result = self.adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
