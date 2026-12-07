"""Deterministic tests for Arenas de San Juan's Gestiona announcement feed."""
import unittest
from urllib.request import Request

from municipio.adapters.arenas_de_san_juan import (
    ArenasDeSanJuanAyuntamientoAdapter,
    parse_archive_page,
    parse_infomancha_page,
)
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://arenasdesanjuan.sedelectronica.es/board/"


def row(doc_id, title, category="Anuncios"):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Tablón</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="https://arenasdesanjuan.sedelectronica.es/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class ArenasDeSanJuanNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        parsed = parse_rows(row("11111111-1111-4111-8111-111111111111", "Bases monitor deportivo", "Empleo público"), BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Bases monitor deportivo")
        self.assertEqual(parsed[0]["categoria"], "Empleo público")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(parsed[0]["expediente"], "EXP-1")
        self.assertTrue(parsed[0]["url"].startswith("https://"))

    def test_shared_reader_visits_next_page_and_unions_notices(self):
        first = (
            '<table><tbody>' + row("11111111-1111-4111-8111-111111111111", "Bases monitor deportivo")
            + '</tbody></table><a id="pager" class="more_results" href="javascript:wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>' + row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del plan")
            + '</tbody></table><ajax-response><component id="pager"><![CDATA[<a id="pager" style="display:none"></a>]]></component></ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertNotEqual(result.anuncios[0]["id"], result.anuncios[1]["id"])

    def test_adapter_delegates_to_shared_reader(self):
        adapter = ArenasDeSanJuanAyuntamientoAdapter("arenas-de-san-juan")
        self.assertTrue(callable(adapter.read_anuncios))

    def test_archive_parser_keeps_distinct_documents_and_explicit_dates(self):
        def archive_row(number):
            return (
                '<tr><td>Cifras electorales</td><td>Número de electores</td>'
                '<td>Ayuntamiento</td><td>Otros/Varios</td>'
                '<td>23 Sep 2025 → 23 Oct 2025</td>'
                '<td><a onclick="jsfcljs(document, {\'nombreArchivo\':\'' + number + '.pdf\'}, \'\')">PDF</a></td></tr>'
            )

        page = '<table id="j_id20:tabla_publicaciones">' + archive_row("32599") + archive_row("32600") + '</table>'
        parsed = parse_archive_page(page)
        self.assertEqual(len(parsed), 2)
        self.assertNotEqual(parsed[0]["id"], parsed[1]["id"])
        self.assertEqual(parsed[0]["fecha_publicacion"], "2025-09-23")
        self.assertEqual(parsed[0]["fecha_fin"], "2025-10-23")
        self.assertTrue(parsed[0]["adjuntos"][0]["url"].startswith("https://"))

    def test_infomancha_parser_captures_employment_notice_without_inventing_date(self):
        source = "https://arenasdesanjuan.infomancha.com/seccion-199/convocatorias-de-empleo/"
        page = '<div><a href="/userfiles/ayto11/secciones/files/bases.pdf">Bases plaza</a></div>'
        parsed, next_pages = parse_infomancha_page(page, source, "Convocatorias de Empleo")
        self.assertEqual(next_pages, [])
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["categoria"], "Convocatorias de Empleo")
        self.assertIsNone(parsed[0]["fecha_publicacion"])
        self.assertTrue(parsed[0]["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
