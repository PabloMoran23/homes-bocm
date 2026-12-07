from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(title: str, document_id: str, date: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-7/2026</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + document_id + '">Ver</a></td></tr>'
    )


class ChilluevarBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_catalog_metadata(self) -> None:
        html = _row(
            "Convocatoria de empleo público",
            "11111111-1111-4111-8111-111111111111",
            "06/12/2026",
            "Selección de personal",
        )
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(html, "https://chilluevar.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["procedimiento"], "Selección de personal")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertTrue(rows[0]["url"].startswith("https://chilluevar.sedelectronica.es/preview-document/"))

    def test_follows_second_page_and_marks_complete(self) -> None:
        first = (
            '<table>' + _row("Bando de fiestas", "11111111-1111-4111-8111-111111111111", "01/12/2026", "Bandos") + '</table>'
            '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            + '<table>' + _row("Subvención cultural", "22222222-2222-4222-8222-222222222222", "02/12/2026", "Subvenciones") + '</table>'
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none;"></div>'
            + ']]></component></ajax-response>'
        )
        calls: list[str] = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://chilluevar.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Subvención cultural")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Subvenciones")


if __name__ == "__main__":
    unittest.main()
