import unittest
from urllib.request import Request

from municipio.adapters.yeles import parse_planning_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://yeles.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Avisos generales</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">{title}</td>
    <td class="class_dateFrom">01/12/2026</td></tr>'''


class YelesAdapterTests(unittest.TestCase):
    def test_planning_parser_preserves_official_dates_and_document_links(self):
        html = '''<article class="node--type-acuerdo-expediente-urbanistico" about="/urbanismo/acuerdos/yeles-prueba">
        <h3 class="article__title">Modificación puntual de Yeles</h3>
        <div class="field--name-field-expediente-fecha">22/09/2026</div>
        <div class="field--name-field-poblacion">Yeles</div>
        <a class="article__download" href="/files/yeles.pdf">PDF</a></article>
        <article class="node--type-acuerdo-expediente-urbanistico" about="/urbanismo/acuerdos/otro">
        <h3 class="article__title">Otro municipio</h3><div class="field--name-field-poblacion">Illescas</div></article>
        <a rel="next" href="?page=1">Siguiente</a>'''
        rows, next_url = parse_planning_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha"], "2026-09-22")
        self.assertEqual(rows[0]["url_documento"], "https://urbanismo.castillalamancha.es/files/yeles.pdf")
        self.assertEqual(next_url, "https://urbanismo.castillalamancha.es/acuerdos-expedientes?page=1")

    def test_shared_gestio_reader_collects_non_urbanism_notice_across_pages(self):
        first = '<table class="AdvertisementBoardListPanel">' + _row("00000000-0000-0000-0000-000000000001", "Corte de agua", "Avisos") + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?next=1\')">Más</button></div>'
        second = '<table class="AdvertisementBoardListPanel">' + _row("00000000-0000-0000-0000-000000000002", "Convocatoria de empleo", "Empleo público") + '</table>'
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board("https://yeles.sedelectronica.es/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Corte de agua")
        self.assertEqual(result.anuncios[0]["categoria"], "Avisos")


if __name__ == "__main__":
    unittest.main()
