from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.gestiona_board import BoardResult, parse_rows, read_board
from municipio.adapters.tabernas import TabernasAyuntamientoAdapter, _legacy_rows


BOARD = "https://tabernas.sedelectronica.es/board/"


def row(title: str, doc: str, category: str = "Empleo Público") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">53/2026</td>'
        '<td class="class_folderName">Selecciones de Personal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">19/11/2026</td>'
        '<td><a href="/preview-document/' + doc + '">Documento</a></td></tr>'
    )


def page(title: str, doc: str, more: str | None = None) -> str:
    pager = f'<a class="more_results" id="more" href="javascript:wicketAjaxGet(\'{more}\')">Mostrar más</a>' if more else ""
    return '<table>' + row(title, doc) + '</table>' + pager


class TabernasNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = page("Acta ejercicio 3", "00000000-0000-0000-0000-000000000001")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Empleo Público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-19")
        self.assertIn("/preview-document/", records[0]["url"])

    def test_reader_follows_all_pages(self):
        pages = [
            page("Acta ejercicio 1", "00000000-0000-0000-0000-000000000001", "more-2"),
            '<ajax-response>' + page("Bases de empleo", "00000000-0000-0000-0000-000000000002", "more-3") + '</ajax-response>',
            '<ajax-response>' + page("Resolución final", "00000000-0000-0000-0000-000000000003") + '</ajax-response>',
        ]

        def fetch(_request):
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _delay: None)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Acta ejercicio 1", "Bases de empleo", "Resolución final"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)

    def test_legacy_record_preserves_procedure_date_and_attachment(self):
        listing = '''<table>
          <tr class="domino-viewentry"><td><b>Alcaldía</b></td></tr>
          <tr class="domino-viewentry"><td><b>Convocatoria de empleo</b></td></tr>
          <tr class="domino-viewentry"><td><a href="/db/doc?OpenDocument">Secretaría</a></td></tr>
        </table>'''

        class Response:
            url = "https://www.dipalme.org/db/doc?OpenDocument"
            content = b'''<html><body>Tablon de Anuncios Ayto. de Tabernas
              Publicado: 02/03/2024 Alcaldia - Empleo Publico - Convocatoria de empleo
              Adjunto <a href="/files/bases.pdf">[descargar]</a></body></html>'''
            text = content.decode()

            def raise_for_status(self):
                return None

        with patch("municipio.adapters.tabernas.requests.get", return_value=Response()):
            records = _legacy_rows(listing, "https://www.dipalme.org/db/view")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(records[0]["procedimiento"], "Alcaldia")
        self.assertEqual(records[0]["fecha_publicacion"], "2024-02-03")
        self.assertEqual(records[0]["adjuntos"][0]["url"], "https://www.dipalme.org/files/bases.pdf")

    def test_adapter_returns_shared_result_and_exposes_legacy_gap(self):
        current = BoardResult(BOARD, [{"id": "one", "titulo": "Bando"}], 0, False)
        with patch("municipio.adapters.tabernas.read_board", return_value=current), patch(
            "municipio.adapters.tabernas._read_legacy_current", return_value=([], 0, False)
        ), patch("municipio.adapters.tabernas._legacy_archive_blocked", return_value=True):
            result = TabernasAyuntamientoAdapter("tabernas").read_anuncios(BOARD)
        self.assertEqual(result.anuncios, current.anuncios)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
