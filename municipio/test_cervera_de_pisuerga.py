import unittest

from municipio.gestiona_board import read_board


def _row(doc_id, title, expediente, date):
    return f'''<tr><td class="class_name"><a href="https://cervera-de-pisuerga.sedelectronica.es/preview-document/{doc_id}">{title}</a></td><td class="class_folderCode">{expediente}</td><td class="class_folderName">Procedimiento Genérico</td><td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción de {title}</td><td class="class_dateFrom">{date}</td></tr>'''


class CerveraBoardTests(unittest.TestCase):
    def test_non_urban_notice_and_pagination(self):
        first_url = "https://cerveradepisuerga.sedelectronica.es/board/"
        first = '<table>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "1/2026", "04/12/2026") + '</table><a class="more_results" onclick="wicketAjaxGet(\'../?page-token\')">Más publicaciones</a>'
        second = '<table>' + _row("00000000-0000-0000-0000-000000000002", "Consulta pública de ordenanza", "2/2026", "03/12/2026") + '</table>'
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(first_url, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
