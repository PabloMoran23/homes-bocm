from __future__ import annotations

import unittest

from municipio.adapters.el_burgo_de_ebro import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-7/2026</td>'
        '<td class="class_folderName">Selección de personal</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">' + description + "</td>"
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">Ver</a></td></tr>'
    )


class ElBurgoDeEbroBoardTests(unittest.TestCase):
    def test_planning_inventory_uses_official_document_links_without_inventing_dates(self) -> None:
        page = (
            '<a href="https://burgodeebro.cumpletransparencia.es/Entidades/'
            'burgodeebro/Ordenacion/PLANES/Modificacion%20PGOU.pdf">'
            '(Consultar información)</a>'
            '<a href="https://example.org/foreign.pdf">(Consultar información)</a>'
        )
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Modificacion PGOU.pdf")
        self.assertNotIn("fecha", rows[0])
        self.assertTrue(rows[0]["url_documento"].startswith("https://"))

    def test_reads_non_urbanism_notice_and_original_metadata(self) -> None:
        page = (
            '<table><tbody>'
            + _row(
                "00000000-0000-0000-0000-000000000001",
                "BANDO",
                "Bandos",
                "Censo electoral de residentes extranjeros",
            )
            + "</tbody></table>"
        )
        result = read_board(
            "https://elburgodeebro.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["procedimiento"], "Selección de personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertIn("sedelectronica.es/preview-document/", notice["url"])

    def test_follows_wicket_pagination_and_deduplicates(self) -> None:
        first = (
            '<table><tbody>'
            + _row(
                "00000000-0000-0000-0000-000000000001",
                "BANDO",
                "Bandos",
                "Aviso municipal general",
            )
            + "</tbody></table>"
            '<a class="more_results" href="javascript:wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA["
            "<table><tbody>"
            + _row(
                "00000000-0000-0000-0000-000000000002",
                "Anuncio de selección",
                "Empleo público",
                "Lista provisional de aspirantes",
            )
            + "</tbody></table>"
            "]]></component></ajax-response>"
        )
        calls: list[str] = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://elburgodeebro.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo público")
        self.assertEqual(calls[1], "https://elburgodeebro.sedelectronica.es/next-page")


if __name__ == "__main__":
    unittest.main()
