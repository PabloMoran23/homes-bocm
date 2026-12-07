from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.artesa_de_segre import parse_notice_archive
from municipio.gestiona_board import read_board


def _row(title: str, folder: str, doc_id: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + folder + '</td>'
        '<td class="class_description">Public notice</td>'
        '<td><a href="/preview-document/' + doc_id + '">PDF</a></td></tr>'
    )


class ArtesaDeSegreTests(unittest.TestCase):
    def test_gest_in_board_paginates_and_keeps_non_urbanism_notice(self) -> None:
        first = (
            '<div class="board">' + _row("Convocatòria de plaça d'operari", "RH-2026-4", "11111111-1111-4111-8111-111111111111")
            + '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next?page=1\')">Mostrar más</a></div>'
        )
        second = _row("Aprovació projecte de clavegueram", "OB-2026-2", "22222222-2222-4222-8222-222222222222")
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(
            "https://artesadesegre.eadministracio.cat/board/",
            fetch=fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("operari", result.anuncios[0]["titulo"].lower())
        self.assertEqual(len(seen), 2)


    def test_official_archive_parser_keeps_employment_notice(self) -> None:
        page = '''<div class="panel panel-default">
      <a><h4>ANUNCI: convocatòria d'una plaça d'auxiliar administratiu</h4></a>
      <div class="panel-collapse"><p>Publicació: 06/03/2026</p>
      <a href="/ajuntament/anuncis/llista.pdf/@@download/file">Document PDF</a></div></div>'''
        rows = parse_notice_archive(page, "https://www.artesadesegre.cat/ajuntament/anuncis")
        self.assertEqual(len(rows), 1)
        self.assertIn("auxiliar administratiu", rows[0]["titulo"].lower())
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-06")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].endswith("llista.pdf/@@download/file"))
