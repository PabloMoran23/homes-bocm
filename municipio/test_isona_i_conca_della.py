import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://isona.eadministracio.cat/board/"


def _row(title: str, expediente: str, date: str, doc_id: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}/">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procediment Genèric</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Publicació municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class GestionaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row("Aprovació del padró fiscal", "616/2026", "18/11/2026", "11111111-1111-4111-8111-111111111111")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Aprovació del padró fiscal")
        self.assertEqual(record["expediente"], "616/2026")
        self.assertEqual(record["categoria"], "Anuncis")
        self.assertEqual(record["procedimiento"], "Procediment Genèric")
        self.assertEqual(record["fecha_publicacion"], "2026-11-18")
        self.assertTrue(record["url"].startswith("https://isona.eadministracio.cat/preview-document/"))

    def test_reader_follows_more_results_pagination_and_deduplicates(self):
        first = _row("Aprovació del padró fiscal", "616/2026", "18/11/2026", "11111111-1111-4111-8111-111111111111")
        first += '''<div class="more_results"><a href="#" onclick="wicketAjaxGet('/board/?p=2')">Mostrar más</a></div>'''
        second = _row("Llista definitiva de jurats", "563/2024", "30/01/2025", "22222222-2222-4222-8222-222222222222")
        responses = [first, second]
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncis"})
        self.assertIn("2025-01-30", {row["fecha_publicacion"] for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
