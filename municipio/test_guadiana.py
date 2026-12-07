"""Deterministic parser and shared Gestiona-reader tests for Guadiana."""
import unittest

from municipio.adapters.guadiana import parse_plan_page
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str = "17/01/2025") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://guadiana.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class GuadianaParserTests(unittest.TestCase):
    def test_plan_page_keeps_official_documents_without_inventing_dates(self):
        page = '''<h1>Ayuntamiento de Guadiana</h1>
          <h1>Plan General Municipal de Guadiana (En fase de aprobación inicial)</h1>
          <a href="https://app.box.com/s/abc">ESTUDIO AMBIENTAL ESTRATÉGICO</a>'''
        row = parse_plan_page(page)[0]
        self.assertEqual(row["fase"], "aprobación inicial")
        self.assertIsNone(row["fecha_aprob"])
        self.assertEqual(row["documentos"][0]["url"], "https://app.box.com/s/abc")

    def test_non_urbanism_notice_is_preserved(self):
        page = _row("951f317d-833c-443a-a9d4-feecf671a105", "Convocatoria de empleo", "Empleo Público")
        row = parse_rows(page, "https://guadiana.sedelectronica.es/board/")[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo")
        self.assertEqual(row["categoria"], "Empleo Público")
        self.assertEqual(row["fecha_publicacion"], "2025-01-17")

    def test_shared_reader_follows_all_pages(self):
        first = (_row("951f317d-833c-443a-a9d4-feecf671a105", "Convocatoria de empleo", "Empleo Público")
                 + '<a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Mostrar más</a>')
        second = _row("ddc94e8c-cdc8-4ed1-bcc4-cc415ae9dd8b", "Bando de fiestas", "Anuncios", "18/01/2025")
        pages = {
            "https://guadiana.sedelectronica.es/board/": first,
            "https://guadiana.sedelectronica.es/page-two": second,
        }
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board("https://guadiana.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Empleo Público", "Anuncios"})


if __name__ == "__main__":
    unittest.main()
