"""Deterministic tests for Mora de Rubielos' shared Gestiona board capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.mora_de_rubielos import parse_ebando
from municipio.gestiona_board import read_board


BOARD = "https://moraderubielos.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}"
        title="{description}">{title}</a></td>
      <td class="class_folderCode">EXP-2026</td>
      <td class="class_folderName">Secretaría General</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class MoraDeRubielosBoardTests(unittest.TestCase):
    def test_non_urbanism_ebando_notice_preserves_published_metadata(self):
        rows = parse_ebando({
            "status": "ok",
            "bandos": [{
                "title": "OFERTA DE EMPLEO - HOTEL JAIME I",
                "body": "Convocatoria de empleo <a href='https://content.eagora.app/anuncio.pdf'>Bases</a>",
                "datePublish": "2026-11-24T12:49:01+00:00",
                "dateModified": "2026-11-24T12:49:04+00:00",
                "tags": ["Empleo"],
                "link": "https://web.eagora.app/a/moraderubielos/details/01ABC/empleo",
            }],
        })
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "ebando-mora-de-rubielos-01ABC")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["adjuntos"][0]["titulo"], "Bases")

    def test_non_urbanism_notice_is_preserved(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo temporal",
            "Bases para la selección de auxiliar administrativo",
            "07/11/2026",
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-07")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Secretaría General")
        self.assertTrue(notice["url"].endswith("11111111-1111-4111-8111-111111111111"))
        self.assertFalse(result.truncated)

    def test_reads_all_pages_from_show_more(self):
        first = _row(
            "22222222-2222-4222-8222-222222222222",
            "Convocatoria de ayudas culturales",
            "Bases de la convocatoria municipal",
            "01/10/2026",
        ) + '''<a class="more_results" onclick="wicketAjaxGet('/next-page',null,null)">Mostrar más</a>'''
        second = _row(
            "33333333-3333-4333-8333-333333333333",
            "Aprobación del padrón municipal",
            "Información sobre el padrón de habitantes",
            "02/10/2026",
        )
        visited: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-10-02")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
