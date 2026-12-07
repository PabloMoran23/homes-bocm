import unittest

from municipio.adapters.ivars_d_urgell import BOARD, DDL, capture_notices, parse_board


class IvarsBoardTests(unittest.TestCase):
    def test_non_urban_notice_is_captured(self):
        html = '''<table><tr><td>12/05/2026</td><td>Recursos Humans</td><td>
        <a href="/preview-document/11111111-1111-1111-1111-111111111111" title="Convocatòria de plaça de peó">ANUNCI</a>
        Convocatòria de plaça de peó</td></tr></table>'''
        rows = parse_board(html)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("categoria", rows[0])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-12")
        self.assertIn("Convocatòria", rows[0]["titulo"])

    def test_follows_all_publication_pages_and_deduplicates(self):
        root = DDL + "/tramits/altres-publicacions"
        detail = root + "/edicts/notice"
        pages = {
            BOARD: '<a href="/preview-document/11111111-1111-1111-1111-111111111111" title="Anunci no urbanístic">ANUNCI</a>',
            DDL + "/tramits/tauler-electronic": '<p>Tauler</p>',
            root: '<ul><li><a href="' + detail + '">Edicte de pressupost</a></li></ul>',
            detail: '<p>Edicte de pressupost</p><a href="/tramits/altres-publicacions/edicte.pdf/@@download/file">PDF</a>',
            DDL + "/tramits/altres-publicacions/edicte.pdf/@@download/file": '<p>PDF</p>',
        }
        result = capture_notices(fetch=lambda u: pages[u])
        self.assertFalse(result.truncated)
        self.assertGreaterEqual(result.clicks, 1)
        self.assertTrue(any("Edicte de pressupost" in row["titulo"] for row in result.anuncios))
        self.assertTrue(any("Anunci no urbanístic" in row["titulo"] for row in result.anuncios))

    def test_visits_exposed_archive_view(self):
        archive = BOARD + "?x=" + "a" * 90
        pages = {
            BOARD: '<a href="' + archive + '">Arxiu</a><a href="/preview-document/11111111-1111-1111-1111-111111111111" title="Anunci">Anunci</a>',
            archive: '<a href="/preview-document/22222222-2222-2222-2222-222222222222" title="Arxiu antic">ANUNCI</a>',
            DDL + "/tramits/tauler-electronic": '',
            DDL + "/tramits/altres-publicacions": '',
        }
        result = capture_notices(fetch=lambda u: pages[u])
        self.assertTrue(any(r["titulo"] == "Arxiu antic" for r in result.anuncios))


if __name__ == "__main__":
    unittest.main()
