from __future__ import annotations

import unittest

from municipio.adapters.montesa import PLANNING_INDEX, parse_planning_index
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://montesa.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_boardCategory">{category}</td></tr>'''


class MontesaAnnouncementTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        parsed = parse_rows(
            _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo público"),
            "https://montesa.sedelectronica.es/board/",
        )
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(parsed[0]["categoria"], "Empleo público")

    def test_shared_reader_visits_multiple_pages(self):
        first = f'''<table>{_row("11111111-1111-4111-8111-111111111111", "Convocatoria", "Empleo")}</table>
        <a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('?page=2')">Mostrar más</a>'''
        second = f'''<ajax-response><component id="results"><![CDATA[<table>{_row("22222222-2222-4222-8222-222222222222", "Ordenanza", "Normativa")}</table>]]></component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://montesa.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatoria", "Ordenanza"})


class MontesaPlanningTests(unittest.TestCase):
    def test_extracts_each_registered_instrument(self):
        root = '<a href="1%20P.%20GENERAL/">1 P. GENERAL/</a>'
        category = '''<a href="46174-1000%20PG%20MONTESA%202018-0257/">46174-1000 PG MONTESA 2018-0257/</a>
        <a href="46174-1001%20CATALOGO/">46174-1001 CATALOGO/</a>'''
        documents = '<a href="inscripcion.pdf">Inscripción registro.pdf</a>'
        category_url = PLANNING_INDEX + "1%20P.%20GENERAL/"
        plan_url = category_url + "46174-1000%20PG%20MONTESA%202018-0257/"
        catalogue_url = category_url + "46174-1001%20CATALOGO/"
        pages = {PLANNING_INDEX: root, category_url: category, plan_url: documents,
                 catalogue_url: "<html></html>"}

        def fetch(url):
            return pages[url]

        rows = parse_planning_index(fetch)
        self.assertEqual(len(rows), 2)
        self.assertEqual({r["expediente"] for r in rows}, {"46174-1000", "46174-1001"})
        self.assertTrue(all(r["fecha_publicacion"] is None for r in rows))
        self.assertEqual(len(rows[0]["documentos"]), 1)


if __name__ == "__main__":
    unittest.main()
