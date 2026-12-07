import unittest

from municipio.adapters.selaya import (
    collect_wordpress_posts,
    enrich_board_record,
    parse_board_page,
    parse_wordpress_posts,
)


class SelayaAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_padron_notice_and_detail_metadata(self):
        list_page = '''
        <table id="GridView"><tr onclick="window.open('dlgVerDetalleAnuncio.aspx?sesionId=abc&amp;numint=F057D7617D83CE3A73FF37D05130D1B2','_self')">
        <td>09/11/2026 8:33:09</td><td>Control de altas en el Censo Electoral cerrado a 01/10/2026</td>
        <td>Oficina del Censo Electoral</td><td>Padrón</td></tr></table>'''
        rows, total, pager = parse_board_page(list_page, "https://board.example/list")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Padrón")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-09")
        self.assertEqual(rows[0]["id"], "selaya-absis-f057d7617d83ce3a73ff37d05130d1b2")
        self.assertIsNone(total)
        self.assertFalse(pager)
        detail = '''<div>Control electoral Anuncio válido desde: 09/11/2026 8:33:09
        Última modificación 09/11/2026 8:33:09 Fecha fin: 08/12/2026 23:59:59
        Origen: Procedencia externa anuncio Procedencia: Oficina del Censo Electoral
        Tipo de documento: Padrón</div><a href="/download?id=1">Descargar documento PDF asociado</a>'''
        enriched = enrich_board_record(rows[0], detail, "https://board.example/detail")
        self.assertEqual(enriched["fecha_fin"], "2026-12-08")
        self.assertEqual(enriched["procedencia"], "Oficina del Censo Electoral")
        self.assertEqual(enriched["adjuntos"][0]["url"], "https://board.example/download?id=1")

    def test_wordpress_archive_paginates_all_pages_and_preserves_categories(self):
        calls = []

        def fake_fetch(page):
            calls.append(int(page))
            if page == "1":
                return ([{"id": 71, "date": "2026-05-01T10:00:00", "modified": "2026-05-02T10:00:00",
                          "link": "https://aytoselaya.org/bando-agua/", "title": {"rendered": "Bando de agua"},
                          "content": {"rendered": "<p>Aviso oficial</p><a href='/wp-content/uploads/aviso.pdf'>PDF</a>"},
                          "excerpt": {"rendered": "Aviso oficial"}, "categories": [9]}], 2)
            return ([{"id": 70, "date": "2026-04-01T10:00:00", "modified": "2026-04-01T10:00:00",
                      "link": "https://aytoselaya.org/convocatoria/", "title": {"rendered": "Convocatoria"},
                      "content": {"rendered": "<p>Plazo abierto</p>"}, "excerpt": {"rendered": "Plazo"},
                      "categories": [10]}], 2)

        posts, pages, truncated = collect_wordpress_posts(fake_fetch, max_pages=10)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(pages, 1)
        self.assertFalse(truncated)
        parsed = parse_wordpress_posts(posts, {9: "Bandos", 10: "Convocatorias"})
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["categoria"], ["Bandos"])
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-05-01")
        self.assertEqual(parsed[0]["adjuntos"][0]["url"], "https://aytoselaya.org/wp-content/uploads/aviso.pdf")

    def test_wordpress_page_cap_reports_truncation(self):
        def fake_fetch(page):
            return ([{"id": int(page)}], 3)

        posts, pages, truncated = collect_wordpress_posts(fake_fetch, max_pages=2)
        self.assertEqual(len(posts), 2)
        self.assertEqual(pages, 2)
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
