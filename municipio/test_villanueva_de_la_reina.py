from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.villanueva_de_la_reina import (
    ARCHIVE_URL,
    VillanuevaDeLaReinaAdapter,
    _ArchiveParser,
    _read_archive,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://villanuevadelareina.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Anuncios generales</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">{title}</td>
    <td class="class_dateFrom">06/12/2026</td></tr>'''


class VillanuevaDeLaReinaTests(unittest.TestCase):
    def test_archive_parser_keeps_non_urban_notice_and_deduplicates_download_link(self):
        parser = _ArchiveParser()
        parser.feed('''<h2>Bando de fiestas</h2><a href="/bando.pdf">Bando de fiestas</a>
        <a href="/bando.pdf">Descargar</a><a href="/ordenanza.pdf">Aprobación ordenanza</a>''')
        self.assertEqual(parser.links, [("/bando.pdf", "Bando de fiestas"), ("/bando.pdf", "Descargar"), ("/ordenanza.pdf", "Aprobación ordenanza")])

    def test_shared_gestiona_reader_visits_all_pages(self):
        board_url = "https://villanuevadelareina.sedelectronica.es/board/"
        first = (_row("11111111-1111-1111-1111-111111111111", "Bando de fiestas") +
                 '''<a class="more_results" onclick="wicketAjaxGet('/next',null)">Mostrar más</a>''')
        second = _row("22222222-2222-2222-2222-222222222222", "Aprobación de ordenanza")
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board_url, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando de fiestas", "Aprobación de ordenanza"])

    def test_archive_links_are_official_absolute_records(self):
        adapter = VillanuevaDeLaReinaAdapter("villanueva-de-la-reina")
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return ARCHIVE_URL
            def read(self, limit):
                return b'<a href="/wp-content/uploads/bando.pdf">Bando no urbanistico</a><a href="/wp-content/uploads/bando.pdf">Descargar</a>'
        with patch("urllib.request.urlopen", return_value=FakeResponse()):
            records = _read_archive()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Bando no urbanistico")
        self.assertTrue(records[0]["url"].startswith("https://"))
        self.assertIsNone(records[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
