import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://canetelareal.sedelectronica.es/board/"


def row(doc_id, title, procedure, description):
    return f'''<tr>
      <td class="class_name"><a href="https://canetelareal.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">45/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">18/11/2026</td>
    </tr>'''


class CaneteGestionaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        page = row(
            "d370cd43-ee24-4a44-8ab0-3b6e1414ebc6",
            "035-CAÑETE LA REAL",
            "Padrón Municipal de Habitantes",
            "Cifras de electores de Cañete la Real",
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["procedimiento"], "Padrón Municipal de Habitantes")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-18")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_all_pages_and_deduplicates(self):
        first_row = row(
            "d370cd43-ee24-4a44-8ab0-3b6e1414ebc6", "Anuncio electoral",
            "Elecciones", "Distribución de propaganda electoral",
        )
        second_row = row(
            "c4e4db06-9b33-44b0-ab22-357c1901701e", "Información pública de aguas",
            "Acceso a la Información Pública", "Concesión de aguas públicas",
        )
        first_page = first_row + '''<a class="more_results" onclick="wicketAjaxGet('../?page=2')">Mostrar más</a>'''
        second_page = second_row + "<ajax-response></ajax-response>"
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first_page if len(calls) == 1 else second_page

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["documento_id"] for notice in result.anuncios},
            {"d370cd43-ee24-4a44-8ab0-3b6e1414ebc6", "c4e4db06-9b33-44b0-ab22-357c1901701e"},
        )


if __name__ == "__main__":
    unittest.main()
