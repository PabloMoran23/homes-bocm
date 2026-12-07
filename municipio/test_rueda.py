import unittest
from unittest.mock import patch

from municipio.adapters.rueda import RuedaAyuntamientoAdapter, parse_plau_page
from municipio.gestiona_board import BoardResult, read_board


def _notice(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class RuedaTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        result = BoardResult("https://rueda.sedelectronica.es/board/", [{"id": "x"}], 1, False)
        adapter = RuedaAyuntamientoAdapter("rueda", {})
        with patch("municipio.adapters.rueda.read_board", return_value=result) as reader:
            self.assertIs(adapter.read_anuncios("https://rueda.sedelectronica.es/board/"), result)
            reader.assert_called_once()

    def test_gestiona_reader_collects_non_urbanism_notice_across_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table>' + _notice(first_id, "Convocatoria de empleo público") + '</table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<table>' + _notice(second_id, "Bases del concurso de postres") + '</table>'
        pages = [first, second]

        def fake_fetch(request):
            return pages.pop(0)

        result = read_board(
            "https://rueda.sedelectronica.es/board/", fetch=fake_fetch, delay_s=0,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Convocatoria de empleo público", "Bases del concurso de postres",
        })
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios"})

    def test_plau_records_keep_source_dates_and_category(self):
        source = '''<table class="cuadroAplicacion"><tr><th>headers</th></tr>
        <tr><td><span title="Planeamiento urbanístico">PU</span></td>
        <td><span title="Normas Urbanísticas Municipales">NUM</span></td>
        <td><a>04/12/2024</a></td><td>23/10/2024</td><td>MODIFICACIÓN Nº 13 DE LAS NUM</td>
        <td><a href="/PlanPublica/ldoc_files.do?cDocId=300320" rel="lyteframe">files</a>
        <a onclick="doOpen('300320', '47139-PU-20241204-300320')">open</a></td></tr></table>'''
        rows, next_offset, has_pager = parse_plau_page(source)
        self.assertIsNone(next_offset)
        self.assertFalse(has_pager)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-12-04")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2024-10-23")
        self.assertEqual(rows[0]["instrumento"], "Normas Urbanísticas Municipales")
        self.assertEqual(rows[0]["documento_id"], "300320")


if __name__ == "__main__":
    unittest.main()
