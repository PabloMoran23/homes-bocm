import unittest

from municipio.adapters.oimbra import parse_archive_page, parse_subsidies_page, read_archive
from municipio.gestiona_board import parse_rows


class OimbraArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_published_date(self):
        page = '''<html><article class="post post-2417 category-bandos">
          <h2>Bando: exposición pública do padrón de auga</h2>
          <div class="fecha">05/02/2026</div>
          <a class="post-link" href="/bando-padron-auga/">ler</a>
          <a href="/wp-content/uploads/2026/02/aviso.pdf">PDF</a>
        </article></html>'''
        rows, next_page = parse_archive_page(page, "https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando: exposición pública do padrón de auga")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-05")
        self.assertEqual(rows[0]["categoria"], "bandos")
        self.assertTrue(rows[0]["adjuntos"][0].endswith("aviso.pdf"))

    def test_archive_follows_every_pagination_link(self):
        first = '''<article class="post post-1"><h2>Primeiro aviso</h2>
          <a class="post-link" href="/aviso-1/">Ler</a></article>
          <a class="next page-numbers" href="/taboleiros-e-bandos-municipais/bandos/page/2/">Seguinte</a>'''
        second = '''<article class="post post-2"><h2>Segundo aviso</h2>
          <a class="post-link" href="/aviso-2/">Ler</a></article>'''
        pages = {
            "https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/": first,
            "https://www.oimbra.gal/taboleiros-e-bandos-municipais/bandos/page/2/": second,
        }
        rows, pages_read, truncated = read_archive(fetch=pages.__getitem__)
        self.assertEqual(pages_read, 2)
        self.assertFalse(truncated)
        self.assertEqual([r["titulo"] for r in rows], ["Primeiro aviso", "Segundo aviso"])

    def test_shared_gestione_parser_includes_nonplanning_board_rows(self):
        page = '''<table><tr><td class="class_name">Anuncio oficial de emprego</td>
          <td class="class_folderCode">EX-4</td><td class="class_boardCategory">Emprego</td>
          <td class="class_dateFrom">02/03/2026</td></tr></table>'''
        rows = parse_rows(page, "https://oimbra.sedelectronica.gal/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio oficial de emprego")
        self.assertEqual(rows[0]["categoria"], "Emprego")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")

    def test_subsidy_documents_are_not_lost_from_dedicated_municipal_list(self):
        page = '''<a href="/wp-content/uploads/2026/03/bases.pdf">ENTIDADES DEPORTIVAS</a>'''
        rows = parse_subsidies_page(page)
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["procedimiento"], "ENTIDADES DEPORTIVAS")
        self.assertEqual(rows[0]["adjuntos"], ["https://www.oimbra.gal/wp-content/uploads/2026/03/bases.pdf"])


if __name__ == "__main__":
    unittest.main()
