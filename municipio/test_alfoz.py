"""Deterministic tests for Alfoz's shared Gestiona announcement capture."""
import unittest

from municipio.gestiona_board import read_board


BOARD = "https://concellodealfoz.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title +
        '</td><td class="class_boardCategory">' + category +
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class AlfozAnnouncementTests(unittest.TestCase):
    def test_reads_notices_across_show_more_pages_without_subject_filter(self):
        first = (
            '<table>' + row("11111111-1111-4111-8111-111111111111", "Bando de limpieza", "Avisos") +
            '</table><div id="pager"><a class="more_results" '
            'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA[' +
            '<table>' + row("22222222-2222-4222-8222-222222222222", "Aprobación ordenanza", "Normativa") +
            '</table>]]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        pages = iter((first, second))
        requests = []

        def fetch(request):
            requests.append(request)
            return next(pages)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["Bando de limpieza", "Aprobación ordenanza"])
        self.assertEqual([item["categoria"] for item in result.anuncios], ["Avisos", "Normativa"])
        self.assertTrue(all(item["url"].startswith("https://") for item in result.anuncios))
        self.assertEqual({item["fecha_publicacion"] for item in result.anuncios}, {"2026-12-02"})


if __name__ == "__main__":
    unittest.main()
