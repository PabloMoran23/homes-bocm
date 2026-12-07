import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.gestiona_board import BoardResult
from municipio.adapters import benavides


BOARD = "https://aytobenavides.sedelectronica.es/board/"


def row(doc_id, title, date):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP/1</td>
    <td class="class_folderName">Anuncios</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">{date}</td>
    <td class="class_dateTo">01/01/2030</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class BenavidesAdapterTests(unittest.TestCase):
    def test_reads_all_notices_from_shared_gestione_reader(self):
        result = BoardResult(BOARD, [{"id": "notice-1", "titulo": "Bando de agua"}], 1, False)
        with patch.object(benavides, "read_board", return_value=result) as reader:
            self.assertIs(benavides.BenavidesAyuntamientoAdapter("benavides").read_anuncios(BOARD), result)
        reader.assert_called_once_with(BOARD)

    def test_shared_reader_paginates_and_keeps_non_urbanism_notice(self):
        first = '<table><tbody>' + row("11111111-1111-4111-8111-111111111111", "Bando de agua", "02/12/2026") + '</tbody></table>' + '''
        <a id="pager" class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Más publicaciones</a>'''
        second = '<table><tbody>' + row("22222222-2222-4222-8222-222222222222", "Convocatoria de empleo", "03/12/2026") + '</tbody></table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        from municipio.gestiona_board import read_board
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando de agua", "Convocatoria de empleo"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
