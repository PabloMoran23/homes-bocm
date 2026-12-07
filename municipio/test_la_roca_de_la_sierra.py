from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.la_roca_de_la_sierra import parse_sitex_figure
from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">21/09/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">doc</a></td></tr>'
    )


class LaRocaTests(unittest.TestCase):
    def test_sitex_record_dates_and_official_documents(self):
        source = '''<h1>Roca de la Sierra, La Plan General Municipal, modificación 001</h1>
        <h2>Información general</h2>
        <p>Figura urbanística Plan General Municipal, modificación 001</p>
        <p>Estado Vigente Equipo redactor Municipal</p>
        <p>Ámbito territorial Roca de la Sierra, La 160</p>
        <p>Fecha AD 03/03/2025 Fecha de publicación AD 15/04/2025</p>
        <a href="https://doe.juntaex.es/pdfs/doe/2025/730o/25080632.pdf">Publicación</a>'''
        result = parse_sitex_figure(source, "40784")
        self.assertEqual(result["fecha_aprob"], "2025-03-03")
        self.assertEqual(result["fecha_publicacion"], "2025-04-15")
        self.assertEqual(result["documentos"], ["https://doe.juntaex.es/pdfs/doe/2025/730o/25080632.pdf"])

    def test_rejects_non_municipal_or_empty_sitex_content(self):
        with self.assertRaises(ValueError):
            parse_sitex_figure("<p>Sin resultados</p>", "40784")

    def test_board_capture_includes_non_urbanism_notices_and_two_pages(self):
        first = '<table>' + row("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "Oferta de empleo", "Empleo") + '</table>'
        first += '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/page-two\')">Más</a>'
        second = '<table>' + row("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "Anuncio de padrón", "Padrón") + '</table>'
        fetched = []

        def fake_fetch(request: Request) -> str:
            fetched.append(request.full_url)
            return first if len(fetched) == 1 else second

        result = read_board("https://larocadelasierra.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([x["categoria"] for x in result.anuncios], ["Empleo", "Padrón"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("/page-two", fetched[1])


if __name__ == "__main__":
    unittest.main()
