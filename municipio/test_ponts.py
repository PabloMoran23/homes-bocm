import unittest
from unittest.mock import patch

from municipio.adapters.ponts import PontsAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(document_id, title, category='Anuncis', desc=''):
    return f'''<tr><td class="class_name"><a href="https://ponts.eadministracio.cat/preview-document/{document_id}">{title}</a></td><td class="class_folderCode">42/2026</td><td class="class_folderName">Informació pública</td><td class="class_boardCategory">{category}</td><td class="class_description">{desc}</td><td class="class_dateFrom">03/12/2026</td></tr>'''


class PontsBoardTests(unittest.TestCase):
    def test_adapter_uses_shared_board_reader(self):
        expected = object()
        with patch('municipio.adapters.ponts.read_board', return_value=expected) as reader:
            adapter = PontsAyuntamientoAdapter('ponts', {'request_delay_s': 0})
            self.assertIs(adapter.read_anuncios('https://ponts.eadministracio.cat/board/'), expected)
            reader.assert_called_once()

    def test_non_urbanism_notice_preserves_metadata(self):
        page = '<table class="AdvertisementBoardListPanel">' + row(
            '12345678-1234-1234-1234-123456789012', 'Horaris de la biblioteca', 'Avisos', 'Canvi d’horari'
        ) + '</table>'
        with patch('municipio.gestiona_board._opener'):
            from municipio.gestiona_board import parse_rows
            records = parse_rows(page, 'https://ponts.eadministracio.cat/board/')
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record['titulo'], 'Horaris de la biblioteca')
        self.assertEqual(record['categoria'], 'Avisos')
        self.assertEqual(record['descripcion'], 'Canvi d’horari')
        self.assertEqual(record['fecha_publicacion'], '2026-12-03')
        self.assertEqual(record['expediente'], '42/2026')
        self.assertTrue(record['url'].startswith('https://'))

    def test_reader_follows_additional_page(self):
        first = '<table class="AdvertisementBoardListPanel">' + row(
            '12345678-1234-1234-1234-123456789012', 'Notice one'
        ) + '''</table><a class="more_results" id="pager" onclick="wicketAjaxGet('../?x=next')">More</a>'''
        second = ('<table class="AdvertisementBoardListPanel">' + row(
            '22345678-1234-1234-1234-123456789012', 'Notice two'
        ) + '</table><ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        requests = []
        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second
        result = read_board('https://ponts.eadministracio.cat/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(set(row['id'] for row in result.anuncios)), 2)


if __name__ == '__main__':
    unittest.main()
