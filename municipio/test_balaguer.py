import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name"><a href="https://balaguer.eadministracio.cat/'
        f'preview-document/{doc_id}" title="{title}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procediment genèric</td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


class BalaguerBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-1111-1111-111111111111", "Bases borsa de treball", "Anuncis", "02/12/2026")
            + "</table>"
        )
        result = read_board("https://balaguer.eadministracio.cat/board", fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncis")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[0]["titulo"], "Bases borsa de treball")

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-1111-1111-111111111111", "Bases borsa de treball", "Anuncis", "02/12/2026")
            + "</table><div class=\"more_results\"><a onclick=\"wicketAjaxGet('/next')\">Veure'n més</a></div>"
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-2222-2222-222222222222", "Edicte urbanístic", "Urbanisme", "01/12/2026")
            + "</table>"
        )
        responses = iter((first, second))
        result = read_board(
            "https://balaguer.eadministracio.cat/board",
            fetch=lambda request: next(responses), sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncis", "Urbanisme"})


if __name__ == "__main__":
    unittest.main()
