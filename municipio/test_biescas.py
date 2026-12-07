import unittest

from municipio.adapters.biescas import BiescasAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Publicación oficial</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class BiescasAdapterTests(unittest.TestCase):
    def test_plan_requires_official_heading_and_documents(self):
        html = ('<h1>Plan General de Ordenación Urbana</h1>'
                '<a href="https://www.biescas.es/wp-content/uploads/plan.pdf">Normas</a>')
        rows = BiescasAyuntamientoAdapter.parse_plan(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "PGOU")
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_plan_rejects_navigation_only_page(self):
        with self.assertRaises(ValueError):
            BiescasAyuntamientoAdapter.parse_plan('<a href="/">Inicio</a>')

    def test_non_urbanism_notice_is_kept(self):
        page = '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Bolsa de empleo', 'Selección de personal') + '</table>'
        rows = read_board('https://biescas.sedelectronica.es/board/', fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(rows.anuncios), 1)
        self.assertEqual(rows.anuncios[0]["titulo"], "Bolsa de empleo")
        self.assertEqual(rows.anuncios[0]["fecha_publicacion"], "2026-12-02")

    def test_reader_follows_pagination_and_deduplicates(self):
        first = (
            '<div id="results">' + _row('11111111-1111-4111-8111-111111111111', 'Bolsa de empleo', 'Selección') +
            '</div><a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA[' +
            _row('22222222-2222-4222-8222-222222222222', 'Ordenanza de caminos', 'Normativa') +
            _row('11111111-1111-4111-8111-111111111111', 'Bolsa de empleo', 'Selección') +
            ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board('https://biescas.sedelectronica.es/board/', fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bolsa de empleo", "Ordenanza de caminos"})
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
