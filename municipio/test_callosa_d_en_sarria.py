import unittest
from unittest.mock import patch

from municipio.adapters.callosa_d_en_sarria import BOARD_URL, CallosaDenSarriaAdapter
from municipio.gestiona_board import read_board


def row(doc_id, title):
    return (f'<tr><td class="class_name">{title}</td><td class="class_folderCode">1/2026</td>'
            f'<td class="class_folderName">General</td><td class="class_boardCategory">Anuncios</td>'
            f'<td class="class_description">Detalle</td><td class="class_dateFrom">01/12/2026</td>'
            f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>')


class CallosaAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        first = '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria de pleno") + '</table>' + \
                '<a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        second = '<table>' + row("00000000-0000-0000-0000-000000000002", "Bando de fiestas") + '</table>'
        pages = iter([first, '<ajax-response><component id="x"><![CDATA[' + second + ']]></component></ajax-response>'])
        result = read_board(BOARD_URL, fetch=lambda request: next(pages), sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({a["titulo"] for a in result.anuncios}, {"Convocatoria de pleno", "Bando de fiestas"})

    def test_adapter_delegates_to_shared_reader(self):
        adapter = CallosaDenSarriaAdapter("callosa-d-en-sarria")
        expected = object()
        with patch("municipio.adapters.callosa_d_en_sarria.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD_URL), expected)
        reader.assert_called_once_with(BOARD_URL)


if __name__ == "__main__":
    unittest.main()
