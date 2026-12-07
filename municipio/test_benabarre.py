import unittest
from unittest.mock import patch

from municipio.adapters.benabarre import BenabarreAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class BenabarreNoticeArchiveTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_explicit_date(self):
        listing = '''
        <div class="card">
          <span class="card-body"><span>sábado, 26 febrero 2022</span>
            <a href="/-/asset_publisher/x/content/id/7171930">Aprobación inicial presupuesto municipal 2022</a>
            <span class="card-metadata"><span class="category">Ayuntamiento</span></span>
          </span>
        </div>'''
        detail = '''<html><div class="journal-content-article">
          El Ayuntamiento expone al público el Presupuesto general.
          <a href="/documents/1/2/presupuesto.pdf/file.pdf">Documento</a>
        </div></html>'''
        responses = {
            "https://www.benabarre.es/notices": listing,
            "https://www.benabarre.es/-/asset_publisher/x/content/id/7171930": detail,
        }
        rows, pages, truncated = BenabarreAyuntamientoAdapter._read_archive(
            "https://www.benabarre.es/notices", fetch=responses.__getitem__
        )
        self.assertEqual(pages, 1)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Aprobación inicial presupuesto municipal 2022")
        self.assertEqual(row["fecha_publicacion"], "2022-02-26")
        self.assertEqual(row["categoria"], "Ayuntamiento")
        self.assertIn("Presupuesto general", row["descripcion"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.benabarre.es/documents/1/2/presupuesto.pdf/file.pdf")

    def test_follows_all_exposed_archive_pages(self):
        first_url = "https://www.benabarre.es/notices"
        second_url = "https://www.benabarre.es/notices?page=2"
        first_page = '''<div class="card"><span class="card-body">sábado, 26 febrero 2022
          <a href="/-/asset_publisher/x/content/id/100">Anuncio Pleno</a></span></div>
          <nav class="pagination"><a class="page-link" href="?page=2">Siguiente</a></nav>'''
        second_page = '''<div class="card"><span class="card-body">jueves, 26 noviembre 2009
          <a href="/-/asset_publisher/x/content/id/101">Actualización de contenidos</a></span></div>'''
        detail = '<div class="journal-content-article">Texto de anuncio</div>'
        responses = {
            first_url: first_page,
            second_url: second_page,
            "https://www.benabarre.es/-/asset_publisher/x/content/id/100": detail,
            "https://www.benabarre.es/-/asset_publisher/x/content/id/101": detail,
        }
        rows, pages, truncated = BenabarreAyuntamientoAdapter._read_archive(
            first_url, fetch=responses.__getitem__
        )
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["100", "101"])
        self.assertEqual(rows[1]["fecha_publicacion"], "2009-11-26")

    def test_unions_and_deduplicates_official_mirrors(self):
        shared = {
            "id": "benabarre-web-stable",
            "documento_id": "123",
            "titulo": "Bando",
            "url": "https://www.benabarre.es/sala-de-prensa/item",
        }
        board = BoardResult("https://example.test/board", [], 0, False)

        def archive_for(url):
            return ([dict(shared, url=url + "/item")], 1, False)

        with patch("municipio.adapters.benabarre.read_board", return_value=board), patch.object(
            BenabarreAyuntamientoAdapter, "_read_archive", side_effect=archive_for
        ):
            result = BenabarreAyuntamientoAdapter("benabarre").read_anuncios(board.board_url)
        self.assertEqual(len(result.anuncios), 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
