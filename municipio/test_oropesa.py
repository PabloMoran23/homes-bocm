import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://oropesadetoledo.sedelectronica.es/board/"


def row(doc_id, title, category="Anuncios", date="04/12/2026"):
    return f'''
    <tr>
      <td class="class_name"><a href="https://oropesadetoledo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def page(record, more=""):
    return f'<table class="AdvertisementBoardListPanel">{record}</table>{more}'


class OropesaAnnouncementTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_iso_date(self):
        html = page(row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo"))
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(records[0]["expediente"], "EXP/1")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_reader_follows_pagination_and_returns_deduplicated_union(self):
        id1 = "00000000-0000-0000-0000-000000000001"
        id2 = "00000000-0000-0000-0000-000000000002"
        first = page(
            row(id1, "Aprobación inicial del planeamiento"),
            '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?page-token\',null,null)">Mostrar más</button></div>',
        )
        second = page(row(id1, "Aprobación inicial del planeamiento") + row(id2, "Anuncio de subvenciones", "Subvenciones"))
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {id1, id2})
        self.assertIn("Anuncio de subvenciones", {notice["titulo"] for notice in result.anuncios})


if __name__ == "__main__":
    unittest.main()
