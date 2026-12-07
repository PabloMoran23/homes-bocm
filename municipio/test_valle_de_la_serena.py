import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-{doc_id}</td>
    <td class="class_folderName">Procedimiento de prueba</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class ValleDeLaSerenaGestionaTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_pages(self):
        board = "https://valledelaserena.sedelectronica.es/board/"
        first_row = _row("11111111-1111-4111-8111-111111111111", "Bando de fiestas", "Bandos", "01/02/2026")
        second_row = _row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del plan", "Urbanismo", "03/02/2026")
        first = f'''<table id="AdvertisementBoardListPanel"><tbody>{first_row}</tbody></table>
        <a class="more_results">Mostrar más</a><script>wicketAjaxGet('../?x=next',null)</script>'''
        second = f'''<table><tbody>{first_row}{second_row}</tbody></table>'''
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {item["titulo"]: item for item in result.anuncios}
        self.assertIn("Bando de fiestas", by_title)
        self.assertEqual(by_title["Bando de fiestas"]["categoria"], "Bandos")
        self.assertEqual(by_title["Bando de fiestas"]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(by_title["Aprobación inicial del plan"]["fecha_publicacion"], "2026-02-03")


if __name__ == "__main__":
    unittest.main()
