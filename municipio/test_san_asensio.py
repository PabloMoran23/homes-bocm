from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters import san_asensio
from municipio.gestiona_board import BoardResult, read_board


class SanAsensioNoticeTests(unittest.TestCase):
    @staticmethod
    def _row(document_id: str, title: str) -> str:
        return (
            '<tr><td class="class_name">'
            f'<a href="/preview-document/{document_id}">{title}</a></td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">Recursos Humanos</td>'
            '<td class="class_boardCategory">Anuncios</td>'
            '<td class="class_description">Convocatoria municipal</td>'
            '<td class="class_dateFrom">29/07/2026</td></tr>'
        )

    def test_shared_reader_follows_multiple_pages(self):
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        first = (
            '<table><tbody>'
            + self._row(first_id, "Convocatoria de empleo público San Asensio")
            + '</tbody></table><a class="more_results" id="pager" '
            'href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        response = (
            '<ajax-response><component id="table"><![CDATA['
            + self._row(second_id, "Aviso municipal San Asensio")
            + ']]></component><component id="pager"><![CDATA['
            + '<div id="pager" style="display:none"></div>'
            + ']]></component></ajax-response>'
        )
        pages = iter((first, response))
        result = read_board(
            san_asensio.SHARED_BOARD,
            delay_s=0,
            fetch=lambda request: next(pages),
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-07-29")

    def test_reads_all_sources_and_retains_non_urbanism_notice_across_pages(self):
        first_page = BoardResult(
            board_url=san_asensio.OWN_BOARD,
            anuncios=[],
            clicks=0,
            truncated=False,
        )
        shared_pages = BoardResult(
            board_url=san_asensio.SHARED_BOARD,
            anuncios=[
                {
                    "id": "gestiona-empleo-1",
                    "titulo": "Convocatoria de empleo público San Asensio",
                    "categoria": "Anuncios",
                    "procedimiento": "Recursos Humanos",
                    "fecha_publicacion": "2026-07-29",
                    "url": "https://mcdesarturisabss.sedelectronica.es/preview-document/empleo-1",
                },
                {
                    "id": "gestiona-urbanismo-2",
                    "titulo": "Proyecto urbano en Briones",
                    "url": "https://mcdesarturisabss.sedelectronica.es/preview-document/urbanismo-2",
                },
                {
                    "id": "gestiona-joint-3",
                    "titulo": "Caminos de unión de los municipios y otros senderos",
                    "url": "https://mcdesarturisabss.sedelectronica.es/preview-document/joint-3",
                },
            ],
            clicks=2,
            truncated=False,
        )

        def fake_read(url):
            return first_page if url == san_asensio.OWN_BOARD else shared_pages

        adapter = san_asensio.SanAsensioAyuntamientoAdapter("san-asensio")
        with (
            patch.object(san_asensio, "read_board", side_effect=fake_read) as reader,
            patch.object(san_asensio, "_read_attachments", return_value=[]),
        ):
            result = adapter.read_anuncios(san_asensio.OWN_BOARD)

        self.assertEqual(reader.call_count, 2)
        self.assertEqual([row["id"] for row in result.anuncios], ["gestiona-empleo-1", "gestiona-joint-3"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-07-29")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Recursos Humanos")

    def test_a_failed_board_marks_the_union_truncated(self):
        shared = BoardResult(san_asensio.SHARED_BOARD, [], 0, False)

        def fake_read(url):
            if url == san_asensio.OWN_BOARD:
                raise OSError("temporary read failure")
            return shared

        adapter = san_asensio.SanAsensioAyuntamientoAdapter("san-asensio")
        with (
            patch.object(san_asensio, "read_board", side_effect=fake_read),
            patch.object(san_asensio, "_read_attachments", return_value=[]),
        ):
            result = adapter.read_anuncios(san_asensio.OWN_BOARD)
        self.assertTrue(result.truncated)

    def test_unassigned_shared_board_records_mark_partial_coverage(self):
        own = BoardResult(san_asensio.OWN_BOARD, [], 0, False)
        shared = BoardResult(
            san_asensio.SHARED_BOARD,
            [{"id": "gestiona-unknown", "titulo": "Proyecto municipal sin localidad", "url": "https://example.test/doc"}],
            1,
            False,
        )

        def fake_read(url):
            return own if url == san_asensio.OWN_BOARD else shared

        adapter = san_asensio.SanAsensioAyuntamientoAdapter("san-asensio")
        with (
            patch.object(san_asensio, "read_board", side_effect=fake_read),
            patch.object(san_asensio, "_read_attachments", return_value=[]),
        ):
            result = adapter.read_anuncios(san_asensio.OWN_BOARD)
        self.assertEqual(result.anuncios, [])
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
