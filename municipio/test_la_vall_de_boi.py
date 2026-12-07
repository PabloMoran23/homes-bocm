import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://valldeboi.eadministracio.cat/board"


def row(doc_id, title, category):
    return (
        '<tr><td class="class_name"><a href="https://valldeboi.eadministracio.cat/preview-document/'
        + doc_id
        + '" title="'
        + title
        + '">'
        + category
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">General</td><td class="class_boardCategory">'
        + category
        + '</td><td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">06/12/2026</td></tr>'
    )


class LaVallDeBoiBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = '<table class="AdvertisementBoardListPanel">' + row(
            "00000000-0000-0000-0000-000000000001", "Convocatòria de personal", "Recursos humans"
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        # Gestiona exposes the document label in this column and its published
        # notice title in the separate description column.
        self.assertEqual(notice["titulo"], "Recursos humans")
        self.assertEqual(notice["descripcion"], "Convocatòria de personal")
        self.assertEqual(notice["categoria"], "Recursos humans")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertIn("00000000-0000-0000-0000-000000000001", notice["url"])

    def test_follows_show_more_pagination(self):
        next_link = '<div class="more_results" id="id1c"><a href="#" onclick="wicketAjaxGet(\'?page=2\',null,null)">more</a></div>'
        pages = [
            '<table class="AdvertisementBoardListPanel">'
            + row("00000000-0000-0000-0000-000000000001", "Edicte de contractació", "Contractació")
            + "</table>"
            + next_link,
            '<table class="AdvertisementBoardListPanel">'
            + row("00000000-0000-0000-0000-000000000002", "Aprovació d'ordenança", "Normativa")
            + "</table>",
        ]
        requests = []

        def fetch(request: Request):
            requests.append(request)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Contractació", "Normativa"})


if __name__ == "__main__":
    unittest.main()
