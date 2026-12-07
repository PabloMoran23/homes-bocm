import unittest
from unittest.mock import patch

from municipio.adapters.villanueva_de_los_castillejos import VillanuevaDeLosCastillejosAdapter
from municipio.gestiona_board import BoardResult, read_board


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.adapter = VillanuevaDeLosCastillejosAdapter(
            "villanueva-de-los-castillejos", config={"request_delay_s": 0}
        )

    def test_non_urbanism_notice_is_returned(self):
        expected = {"id": "stable", "titulo": "Convocatoria de empleo", "categoria": "Empleo"}
        result = BoardResult("https://example.test/board/", [expected], 0, False)
        with patch("municipio.adapters.villanueva_de_los_castillejos.read_board", return_value=result) as reader:
            actual = self.adapter.read_anuncios("https://example.test/board/")
        self.assertEqual([expected], actual.anuncios)
        reader.assert_called_once_with(
            "https://example.test/board/", delay_s=0.4, insecure_ssl=False
        )

    def test_shared_reader_follows_multiple_pages(self):
        def row(doc_id, title, category):
            return (f'<tr><td class="class_name"><a href="/preview-document/{doc_id}" '
                    f'title="{title}">{title}</a></td><td class="class_boardCategory">{category}</td></tr>')

        first = ("<table>" + row("00000000-0000-0000-0000-000000000001", "Acta", "Órganos de gobierno")
                 + '</table><a class="more_results" id="more1">wicketAjaxGet(\'/page2\')</a>')
        second = ("<ajax-response>" + row("00000000-0000-0000-0000-000000000002", "Bolsa de empleo", "Empleo")
                  + '<a class="more_results" id="more2">wicketAjaxGet(\'/page3\')</a></ajax-response>')
        third = ("<ajax-response>" + row("00000000-0000-0000-0000-000000000003", "Ordenanza", "Normativa")
                 + "</ajax-response>")
        responses = iter((first, second, third))
        actual = read_board("https://example.test/board/", fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(2, actual.clicks)
        self.assertFalse(actual.truncated)
        self.assertEqual({"Acta", "Bolsa de empleo", "Ordenanza"}, {row["titulo"] for row in actual.anuncios})


if __name__ == "__main__":
    unittest.main()
