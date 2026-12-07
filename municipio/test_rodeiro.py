import unittest

from municipio.adapters.rodeiro import BOARD_URL, parse_board_page, parse_projects, read_board


def page(title, document_id, date_text, *, next_url=None, category="Anuncios"):
    next_link = f'<a rel="next" href="{next_url}">Seguinte</a>' if next_url else ""
    return f'''<html><body><table class="AdvertisementBoardListPanel"><tbody>
    <tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descrición</td>
    <td class="class_dateFrom">{date_text}</td></tr></tbody></table>{next_link}</body></html>'''


class FakeResponse:
    def __init__(self, text, url):
        self.text, self.url = text, url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.visited = []

    def get(self, url, **kwargs):
        self.visited.append(url)
        return FakeResponse(self.pages[url], url)


class RodeiroTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = page("Convocatoria de emprego", "doc-1", "06/12/2026", category="Emprego")
        rows = parse_board_page(html, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de emprego")
        self.assertEqual(rows[0]["categoria"], "Emprego")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["expediente"], "EXP-1")
        self.assertEqual(rows[0]["url"], "https://rodeiro.sedelectronica.gal/preview-document/doc-1")

    def test_reads_all_exposed_pages_and_deduplicates(self):
        second = BOARD_URL + "?page=2"
        session = FakeSession({
            BOARD_URL: page("Anuncio de obras", "doc-1", "01/12/2026", next_url=second),
            second: page("Bando municipal", "doc-2", "02/12/2026"),
        })
        result = read_board(BOARD_URL, session=session)
        self.assertEqual(session.visited, [BOARD_URL, second])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_projects_requires_official_pxom_content(self):
        rows = parse_projects("<h1>PXOM</h1><p>Solo urbano</p>")
        self.assertEqual(rows[0]["codigo_ine"], "36047")
        with self.assertRaises(ValueError):
            parse_projects("<h1>Outra páxina</h1>")


if __name__ == "__main__":
    unittest.main()
