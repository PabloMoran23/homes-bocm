from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.casalarreina import CasalarreinaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://casalarreina.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{doc_id}</td>
      <td class="class_folderName">Procedimiento</td>
      <td class="class_boardCategory">Categoría original</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">04/11/2026</td>
    </tr>'''


def _page(row: str, more: bool = False) -> str:
    link = '<a class="more_results" wicket="wicketAjaxGet(\'../?page-token\')">Más</a>' if more else ''
    return '<table class="AdvertisementBoardListPanel"><tbody>' + row + '</tbody></table>' + link


class CasalarreinaAdapterTests(unittest.TestCase):
    def test_adapter_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        adapter = CasalarreinaAyuntamientoAdapter("casalarreina", base_url="https://casalarreina.sedelectronica.es")
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público"))
        def fetch(request: urllib.request.Request) -> str:
            return first
        from unittest.mock import patch
        with patch("municipio.adapters.casalarreina.read_board", return_value=read_board(
            "https://casalarreina.sedelectronica.es/board/", delay_s=0, fetch=fetch
        )):
            result = adapter.read_anuncios("https://casalarreina.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-04")
        self.assertEqual(notice["categoria"], "Categoría original")
        self.assertEqual(notice["procedimiento"], "Procedimiento")

    def test_shared_reader_collects_multiple_pages(self):
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo"), more=True)
        second = '<ajax-response><component id="id20">' + _row(
            "00000000-0000-0000-0000-000000000002", "Aprobación inicial de ordenanza"
        ) + '</component></ajax-response>'
        calls = []
        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://casalarreina.sedelectronica.es/board/", delay_s=0, fetch=fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación inicial de ordenanza")


if __name__ == "__main__":
    unittest.main()
