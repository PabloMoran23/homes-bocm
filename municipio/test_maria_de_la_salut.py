"""Deterministic tests for Maria de la Salut's shared Gestiona notice reader."""
import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://mariadelasalut.sedelectronica.es/board/"


def row(doc_id, title, expediente, category, published):
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">' + expediente + '</td>'
        '<td class="class_folderName">Seleccions de Personal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + title + ' descripción</td>'
        '<td class="class_dateFrom">' + published + '</td></tr>'
    )


class MariaDeLaSalutBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_source_url(self):
        doc_id = "30933d8b-2d35-4940-a7fb-29e387ffbae6"
        page = row(doc_id, "Acta tribunal segona sessió", "831/2026", "Anuncis", "20/11/2026")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Acta tribunal segona sessió")
        self.assertEqual(record["expediente"], "831/2026")
        self.assertEqual(record["categoria"], "Anuncis")
        self.assertEqual(record["fecha_publicacion"], "2026-11-20")
        self.assertEqual(record["url"], "https://mariadelasalut.sedelectronica.es/preview-document/" + doc_id)
        self.assertTrue(record["id"].startswith("gestiona-"))

    def test_reader_follows_show_more_to_next_page(self):
        first_id = "30933d8b-2d35-4940-a7fb-29e387ffbae6"
        second_id = "44ee2ded-d0a4-4d71-846f-a8cb91d0da9c"
        ajax_url = "../?page-token=second"
        first = (
            row(first_id, "Acta tribunal", "831/2026", "Anuncis", "20/11/2026")
            + '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'' + ajax_url + '\')">Mostrar más</a></div>'
        )
        second = row(second_id, "035-MARIA DE LA SALUT", "122/2026", "Anuncis", "19/11/2026")
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("page-token=second", requested[1])
        self.assertEqual(
            {record["fecha_publicacion"] for record in result.anuncios},
            {"2026-11-20", "2026-11-19"},
        )


if __name__ == "__main__":
    unittest.main()
