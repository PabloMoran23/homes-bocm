from __future__ import annotations

import unittest
from urllib.request import Request
from unittest.mock import patch

from municipio.adapters.la_puebla_de_alfinden import LaPueblaDeAlfindenAdapter, parse_planning_inventory
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://lapuebladealfinden.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str = "Selecciones de Personal y Provisiones de Puestos") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">123/2026</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">{title}</td>
    <td class="class_dateFrom">07/12/2026</td></tr>'''


class LaPueblaDeAlfindenTests(unittest.TestCase):
    def test_planning_inventory_does_not_invent_dates(self):
        source = '''<a href="https://lapuebladealfinden.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111">PGOU - Texto refundido completo - Memoria</a>
        <a href="https://lapuebladealfinden.sedelectronica.es/transparency/22222222-2222-4222-8222-222222222222">Modificación puntual nº1</a>'''
        rows = parse_planning_inventory(source)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["documentos"][0]["titulo"], "PGOU - Texto refundido completo - Memoria")
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_shared_board_reader_preserves_non_urbanism_notice_and_pages(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo de auxiliar") + '''
        <a class="more_results" id="more1" href="../?cursor=next" onclick="wicketAjaxGet('../?cursor=next')">Mostrar más</a>'''
        second = _row("22222222-2222-4222-8222-222222222222", "Resultado bolsa de empleo de auxiliar")
        pages = [first, second]
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["procedimiento"], "Selecciones de Personal y Provisiones de Puestos")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-07")
        self.assertEqual(len(visited), 2)

    def test_bandos_archive_follows_all_pages(self):
        def card(post_id: int, title: str, next_page: str = "") -> str:
            next_control = f'<div data-max-page="2" data-next-page="{next_page}"></div>' if next_page else '<div data-max-page="2"></div>'
            return f'''<div class="e-loop-item post-{post_id}"><div><time>1 diciembre, 2026</time>
            <h2><a href="https://lapuebladealfinden.es/bandos/{post_id}/">{title}</a></h2>
            <p>Texto oficial</p></div></div>{next_control}'''

        pages = [
            card(101, "Aviso municipal uno", "https://lapuebladealfinden.es/bandos/page/2/"),
            "<html></html>",
            card(102, "Aviso municipal dos"),
            "<html></html>",
        ]
        adapter = LaPueblaDeAlfindenAdapter("la-puebla-de-alfinden")
        with patch("municipio.adapters.la_puebla_de_alfinden.read_board", return_value=BoardResult(BOARD, [], 0, False)), \
             patch.object(adapter, "_fetch_page", side_effect=pages):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual([row["id"] for row in result.anuncios], [
            "la-puebla-alfinden-bando-101", "la-puebla-alfinden-bando-102",
        ])
        self.assertEqual(result.clicks, 2)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result.anuncios[0]["categoria_original"], "Bandos")

    def test_same_document_mirrored_on_board_and_bandos_is_merged(self):
        board_row = {
            "id": "gestiona-board-doc",
            "url": "https://lapuebladealfinden.sedelectronica.es/preview-document/document-id",
            "titulo": "ANUNCIO DE ADOR C121ON 4 diciembre 2026",
            "fecha_publicacion": "2026-12-04",
            "categoria": "Anuncios",
        }
        listing = '''<div class="e-loop-item post-103"><div><time>4 diciembre, 2026</time>
        <h2><a href="https://lapuebladealfinden.es/bandos/103/">Nuevo turno de riego</a></h2>
        <p>Texto oficial</p></div></div><div data-max-page="1"></div>'''
        detail = '''<div class="elementor-widget-theme-post-content"><div>
        <a href="http://lapuebladealfinden.es/wp-content/uploads/2026/12/ANUNCIO-DE-ADOR-C121ON-4-diciembre-2026.pdf">PDF</a>
        </div></div>'''
        adapter = LaPueblaDeAlfindenAdapter("la-puebla-de-alfinden")
        with patch("municipio.adapters.la_puebla_de_alfinden.read_board", return_value=BoardResult(BOARD, [board_row], 0, False)), \
             patch.object(adapter, "_fetch_page", side_effect=[listing, detail]):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["id"], "gestiona-board-doc")
        self.assertEqual(result.anuncios[0]["fuentes_adicionales"][0]["url"], "https://lapuebladealfinden.es/bandos/103/")
        self.assertEqual(len(result.anuncios[0]["adjuntos"]), 1)


if __name__ == "__main__":
    unittest.main()
