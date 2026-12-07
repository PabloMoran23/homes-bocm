import unittest
from unittest.mock import patch

from municipio.adapters.aiguafreda import AiguafredaAyuntamientoAdapter, parse_other_notice_page, parse_planning
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id, title, expediente):
    return f'''<tr>
      <td class="class_name"><a href="https://aiguafreda.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Genèric</td>
      <td class="class_boardCategory">Ajudes i Subvencions</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">26/11/2026</td>
    </tr>'''


class AiguafredaTests(unittest.TestCase):
    def test_other_notice_list_includes_non_urbanism(self):
        html = '''<main><a href="/ajuntament/altres-anuncis/ajut-esportiu">Resolució dels ajuts esportius</a></main>'''
        rows, pages = parse_other_notice_page(html)
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Resolució dels ajuts esportius")
        self.assertEqual(rows[0]["url"], "https://www.aiguafreda.cat/ajuntament/altres-anuncis/ajut-esportiu")

    def test_shared_gest_and_reader_follows_next_page_without_filtering(self):
        board_url = "https://aiguafreda.eadministracio.cat/board/"
        first = (_row("f9621550-0c2b-47fd-b70b-3e116f9d023c", "Resolució d'ajuts esportius", "1415/2026")
                 + '<a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Més</a>')
        second = '<ajax-response>' + _row("941fb3b5-dc67-4915-80d5-28dbffeacae4", "Bases de procés selectiu d'operari", "932/2026") + '</ajax-response>'
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(board_url, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("ajuts esportius", result.anuncios[0]["titulo"])
        self.assertIn("procés selectiu", result.anuncios[1]["titulo"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-26")
        self.assertIn("/page-two", seen[1])

    def test_other_notice_pagination_is_exposed(self):
        html = '''<a href="/ajuntament/altres-anuncis/a">Anunci A</a>
                  <a rel="next" href="?page=2">Següent</a>'''
        rows, pages = parse_other_notice_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, ["https://www.aiguafreda.cat/ajuntament/altres-anuncis?page=2"])

    def test_partial_union_keeps_available_source_and_marks_truncated(self):
        website_row = {"id": "web-1", "titulo": "Anunci municipal", "url": "https://example.test/a"}
        with patch("municipio.adapters.aiguafreda.read_board", side_effect=OSError("board offline")), \
             patch("municipio.adapters.aiguafreda._read_other_notices", return_value=([website_row], 2, False)):
            result = AiguafredaAyuntamientoAdapter("aiguafreda").read_anuncios(
                "https://aiguafreda.eadministracio.cat/board/"
            )
        self.assertTrue(result.truncated)
        self.assertEqual([row["id"] for row in result.anuncios], ["web-1"])

    def test_planning_records_keep_explicit_published_dates_only(self):
        html = '''<h2>EXPEDIENTS EN TRÀMIT</h2>
          <p>MODIFICACIÓ PUNTUAL DEL PLA D'ORDENACIÓ URBANÍSTICA MUNICIPAL PER LIMITAR USOS AL CASC ANTIC. Aprovació inicial publicació BOPB 20.03.2025.</p>
          <p>MODIFICACIÓ PUNTUAL DEL PLA D'ORDENACIÓ URBANÍSTICA MUNICIPAL PER MODIFICAR USOS DEL CONVENT MISSIONERES. Aprovació inicial publicació BOPB 30.10.2025.</p>'''
        rows = parse_planning(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual([r["fecha_publicacion"] for r in rows], ["2025-03-20", "2025-10-30"])
        self.assertTrue(all(r["lat"] is None and r["geometry"] is None for r in rows))


if __name__ == "__main__":
    unittest.main()
