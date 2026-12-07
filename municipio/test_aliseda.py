import unittest
from unittest.mock import patch

from municipio.gestiona_board import read_board
from municipio.adapters.aliseda import AlisedaAyuntamientoAdapter


def row(doc_id, title):
    return (
        '<table><tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EX-1</td>'
        '<td class="class_folderName">Procedimiento ordinario</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">12/03/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr></table>'
    )


class AlisedaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        parsed = read_board
        from municipio.gestiona_board import parse_rows
        item = parse_rows(row('214b7cf8-c5d8-4ecd-8088-3880baa28513', 'Resultado proceso selectivo'),
                          'https://aliseda.sedelectronica.es/board/')[0]
        self.assertEqual(item['titulo'], 'Resultado proceso selectivo')
        self.assertEqual(item['fecha_publicacion'], '2026-03-12')
        self.assertEqual(item['categoria'], 'Anuncios')
        self.assertEqual(item['expediente'], 'EX-1')

    def test_reads_second_page_and_adapter_uses_shared_reader(self):
        board = 'https://aliseda.sedelectronica.es/board/'
        first = row('214b7cf8-c5d8-4ecd-8088-3880baa28513', 'Convocatoria de empleo') + (
            '<a class="more_results" id="more" href="#" '
            'onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a>'
        )
        second = row('90444233-fbc4-4544-9513-1c215f73062e', 'Aprobación de ordenanza')
        responses = iter([first, second])
        with patch('municipio.adapters.aliseda.read_board') as reader:
            reader.return_value = read_board(board, fetch=lambda request: next(responses), delay_s=0)
            result = AlisedaAyuntamientoAdapter('aliseda').read_anuncios(board)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]['titulo'], 'Aprobación de ordenanza')


if __name__ == '__main__':
    unittest.main()
