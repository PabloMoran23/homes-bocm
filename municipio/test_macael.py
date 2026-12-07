from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.macael import MacaelAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="https://macael.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento general</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">07/12/2026</td></tr>'''


def _page(row: str, more: bool = False) -> str:
    button = '<div class="more_results"><button onclick="wicketAjaxGet(\'../?page-token\')">Mostrar más</button></div>' if more else ""
    return '<table class="AdvertisementBoardListPanel">' + row + '</table>' + button


class MacaelNoticeTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_original_metadata(self):
        page = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público"))
        result = read_board("https://macael.sedelectronica.es/board/", fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento general")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-07")
        self.assertTrue(notice["url"].startswith("https://macael.sedelectronica.es/preview-document/"))

    def test_reads_all_pages(self):
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Bando de información pública"), more=True)
        second = _page(_row("00000000-0000-0000-0000-000000000002", "Ayuda cultural"))
        responses = iter((first, second))
        result = read_board(
            "https://macael.sedelectronica.es/board/",
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_adapter_delegates_to_shared_reader_and_flags_legacy_archive_gap(self):
        complete = BoardResult("https://macael.sedelectronica.es/board/", [{"id": "x"}], 1, False)
        adapter = MacaelAyuntamientoAdapter("macael")
        with patch("municipio.adapters.macael.read_board", return_value=complete) as reader:
            result = adapter.read_anuncios("https://macael.sedelectronica.es/board/")
        reader.assert_called_once()
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
