import unittest
from urllib.request import Request

from municipio.adapters.o_valadouro import parse_plan_page
from municipio.gestiona_board import read_board


BOARD = "https://valadouro.sedelectronica.es/board/"
DOC_1 = "11111111-1111-4111-8111-111111111111"
DOC_2 = "22222222-2222-4222-8222-222222222222"


def row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}/">{title}</a></td>
    <td class="class_folderCode">EXP-2026/01</td><td class="class_folderName">Taboleiro municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">02/12/2026</td><td class="class_endDate">16/12/2026</td></tr>'''


def page(contents, more=""):
    return f'''<table class="AdvertisementBoardListPanel"><tbody>{contents}</tbody></table>{more}'''


class OValadouroAdapterTests(unittest.TestCase):
    def test_pxom_source_retains_official_documents_without_invented_dates(self):
        source = '''<h1>Plan de ordenación municipal</h1>
        <p>Ante a falta dun instrumento, o concello elabora o Plan Xeral de Ordenación Municipal.
        O PXOM sométese ao procedemento de Avaliación Ambiental Estratéxica.</p>
        <a href="https://www.valadouro.gal/docs/inicio.pdf">Ver documento completo</a>
        <a href="https://www.valadouro.gal/docs/alternativa-0.pdf">Alternativa 0</a>'''
        [project] = parse_plan_page(source)
        self.assertEqual("27063", project["codigo_ine"])
        self.assertIsNone(project["fecha"])
        self.assertEqual(2, len(project["adjuntos"]))
        self.assertTrue(project["url_documento"].startswith("https://"))

    def test_shared_board_reader_collects_non_urbanism_notice_across_pages(self):
        first = page(
            row(DOC_1, "Aprobación del padrón fiscal do ximnasio", "Tributos"),
            '<a class="more_results" onclick="wicketAjaxGet(\'/more-2\')">Mostrar más</a>',
        )
        second = page(row(DOC_2, "Convocatoria de sesión plenaria", "Órganos de gobierno"))
        responses = {BOARD: first, "https://valadouro.sedelectronica.es/more-2": second}
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        fiscal = next(row for row in result.anuncios if "padrón fiscal" in row["titulo"])
        self.assertEqual("Tributos", fiscal["categoria"])
        self.assertEqual("2026-12-02", fiscal["fecha_publicacion"])
        self.assertEqual("https://valadouro.sedelectronica.es/preview-document/" + DOC_1 + "/", fiscal["url"])
        self.assertEqual(2, len(requests))


if __name__ == "__main__":
    unittest.main()
