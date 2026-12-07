"""Deterministic parser and pagination tests for Oliva de Mérida sources."""
import unittest
from urllib.parse import urlparse
from urllib.request import Request

from municipio.adapters.oliva_de_merida import parse_registry
from municipio.gestiona_board import read_board


BOARD = "https://olivademerida.sedelectronica.es/board/"


def _row(title: str, document_id: str, date_text: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">General</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date_text + '</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


def _page(rows: str, next_url: str | None = None) -> str:
    more = '' if not next_url else '<a class="more_results" onclick="wicketAjaxGet(\'' + next_url + '\')">Más</a>'
    return '<table><tbody>' + rows + '</tbody></table>' + more


class OlivaDeMeridaParserTests(unittest.TestCase):
    def test_registry_keeps_all_municipal_instruments(self):
        html = '''<table id="registros"><tr id="figura_101"><td>BA/1/2020</td><td>01/02/2020</td>
        <td>PGM.M-1</td><td>Oliva de Mérida</td><td>Vigente</td>
        <td><a href="/SITEX/ptofiguras/viewsigcat/101">Ver</a></td></tr>
        <tr id="figura_102"><td>BA/2/2020</td><td>02/02/2020</td><td>PGM</td>
        <td>Otro municipio</td><td>Vigente</td><td><a href="/x">Ver</a></td></tr></table>'''
        rows = parse_registry(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["instrumento_id"], "101")
        self.assertEqual(rows[0]["fecha_deposito"], "2020-02-01")

    def test_notice_capture_includes_non_urbanism_and_paginates(self):
        ids = ["00000000-0000-0000-0000-000000000001", "00000000-0000-0000-0000-000000000002", "00000000-0000-0000-0000-000000000003"]
        pages = {
            BOARD: _page(_row("Bando de matanzas", ids[0]), "/next/1"),
            "https://olivademerida.sedelectronica.es/next/1": _page(_row("Convocatoria de empleo", ids[1]), "/next/2"),
            "https://olivademerida.sedelectronica.es/next/2": _page(_row("Modificación urbanística", ids[2])),
        }
        visited = []

        def fetch(request: Request) -> str:
            url = request.full_url
            visited.append(url)
            return pages[url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Bando de matanzas", "Convocatoria de empleo", "Modificación urbanística",
        ])
        self.assertEqual(len(visited), 3)
        self.assertTrue(all(urlparse(url).scheme == "https" for url in visited))


if __name__ == "__main__":
    unittest.main()
