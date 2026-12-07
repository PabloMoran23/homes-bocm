import unittest
from unittest.mock import patch

from municipio.adapters.marinaleda import BOARD, MarinaledaAyuntamientoAdapter, parse_board_page


def page(reference, extract, category="PADRONES", pagination=""):
    row = f"""<tr><td>41061</td><td>{reference}</td><td>{category}</td>
    <td>/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=DOC{reference}</td><td></td>
    <td>{extract}</td><td>TESORERÍA</td><td>29/06/2026 08:59:50</td>
    <td>C</td><td>permanent-{reference}</td><td>29/12/2026</td><td></td><td></td></tr>"""
    return f"""<html><table><thead><tr><th>Extracto</th></tr></thead><tbody>{row}</tbody></table>
    <div class="labelControl">Registros: 2</div>{pagination}</html>"""


class Response:
    def __init__(self, url, content):
        self.url = url
        self.content = content.encode("iso-8859-1")
        self.encoding = "iso-8859-1"

    def raise_for_status(self):
        return None


class Session:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.headers = {}
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        return next(self.responses)


class MarinaledaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_subject_and_dates(self):
        content = page("501", "Edicto de cobranza del Impuesto de Actividades Económicas")
        records, _, _ = parse_board_page(content, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["categoria"], "PADRONES")
        self.assertEqual(record["origen"], "TESORERÍA")
        self.assertEqual(record["fecha_publicacion"], "2026-06-29")
        self.assertEqual(record["fecha_fin"], "2026-12-29")
        self.assertTrue(record["url"].startswith("https://sede.marinaleda.es/"))

    def test_reads_all_exposed_pages_and_deduplicates_by_stable_id(self):
        second_url = "https://sede.marinaleda.es/tablon-1.0/do/anuncio/listado?d-123-p=2"
        first = page("501", "Aviso municipal de cobranza", pagination=f'<a href="{second_url}">&gt;</a>')
        second = page("502", "Aviso municipal de padrón", pagination=f'<a href="{second_url}">2</a>')
        session = Session([Response(BOARD, first), Response(second_url, second)])
        with patch("municipio.adapters.marinaleda.requests.Session", return_value=session):
            result = MarinaledaAyuntamientoAdapter("marinaleda").read_anuncios(BOARD)
        self.assertEqual([row["referencia"] for row in result.anuncios], ["501", "502"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(session.urls, [BOARD, second_url])


if __name__ == "__main__":
    unittest.main()
