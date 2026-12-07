import unittest

from municipio.adapters.la_secuita import parse_projects
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://lasecuita.eadministracio.cat/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Selecció de personal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Convocatòria pública</td>
      <td class="class_dateFrom">02/12/2026</td>
    </tr>'''


class LaSecuitaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_fields(self):
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return _row("766c400e-22e1-47ce-bf11-c0b44478e10b", "Borsa de treball", "Recursos Humans")

        result = read_board("https://lasecuita.eadministracio.cat/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Borsa de treball")
        self.assertEqual(notice["categoria"], "Recursos Humans")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")

    def test_board_pagination_combines_pages(self):
        first = (
            _row("766c400e-22e1-47ce-bf11-c0b44478e10b", "Convocatòria", "Personal")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Més</a>'
        )
        second = '<ajax-response><component id="page"><![CDATA[' + _row(
            "40513a33-41dd-41f6-a27a-842452a3cb08", "Edicte de tràmit", "Anuncis"
        ) + ']]></component></ajax-response>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://lasecuita.eadministracio.cat/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatòria", "Edicte de tràmit"})

    def test_rpuc_normalizes_explicit_dates_only(self):
        rows = parse_projects({"llistat": [{
            "codi": "123", "tema": "Normes subsidiàries", "instrumentca": "Planejament general",
            "vigencia": "SI", "data": "2020-04-03 00:00:00.0", "dataPublicacio": None,
            "dataAprovacio": "2020-03-30 00:00:00.0", "nomComplet": "2020 / 123 / T",
        }]})
        self.assertEqual(rows[0]["fecha"], "2020-04-03")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertTrue(rows[0]["id"].startswith("la-secuita-rpuc-"))


if __name__ == "__main__":
    unittest.main()
