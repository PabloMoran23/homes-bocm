import unittest
from urllib.request import Request

from municipio.adapters.sant_mateu import parse_planning_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td><td class="class_folderCode">3/2026</td>
    <td class="class_folderName">{procedure}</td><td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td><td><a href="/preview-document/{doc_id}">PDF</a></td></tr>'''


class SantMateuAdapterTests(unittest.TestCase):
    def test_planning_page_keeps_official_attachments_without_inventing_dates(self):
        page = '''<html><a href="/wp-content/uploads/2022/04/plan.pdf">Modificació puntual nº5</a>
        <a href="https://elsewhere.invalid/file.pdf">external</a></html>'''
        (record,) = parse_planning_page(page)
        self.assertEqual(record["codigo_ine"], "12100")
        self.assertNotIn("fecha", record)
        self.assertEqual(len(record["documentos"]), 1)
        self.assertTrue(record["documentos"][0]["url"].endswith("/wp-content/uploads/2022/04/plan.pdf"))

    def test_gestiona_reader_keeps_non_urban_notice_and_paginates(self):
        first = '<table id="AdvertisementBoardListPanel">' + _row(
            "11111111-1111-4111-8111-111111111111", "DECRETO REGULACION TRAFICO", "Seguretat Pública", "Anuncis", "04/12/2026"
        ) + '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/more-1\')">Mostrar más</a>'
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "ANUNCIO BOP MODIFICACION DE CREDITOS", "Modificacions Pressupostàries", "Pressupost", "03/12/2026"
        ) + '</table>'
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board("https://santmateu.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["procedimiento"], "Seguretat Pública")
        self.assertEqual(result.anuncios[1]["categoria"], "Pressupost")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("/more-1", requests[1].full_url)


if __name__ == "__main__":
    unittest.main()
