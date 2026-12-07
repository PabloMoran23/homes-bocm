import unittest

from municipio.adapters.almagro import (
    MUNICIPAL_ARCHIVE,
    crawl_board,
    crawl_municipal_archive,
    crawl_rich_board,
    parse_board_page,
)


class AlmagroBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        html = """<table class='public-notices'><thead><tr><th>Título</th><th>Fecha publicación</th><th>Procedimiento</th><th>Categoría</th></tr></thead>
        <tbody><tr><td><a href='/doc/empleo.pdf'>Convocatoria de empleo público</a></td>
        <td>06/12/2026</td><td>Selección de personal</td><td>Empleo público</td></tr></tbody></table>"""
        records, pages, empty = parse_board_page(html, "https://example.test/board")
        self.assertFalse(pages)
        self.assertFalse(empty)
        self.assertEqual(len(records), 1)
        row = records[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo público")
        self.assertEqual(row["fecha_publicacion"], "2026-12-06")
        self.assertEqual(row["categoria"], "Empleo público")
        self.assertEqual(row["url"], "https://example.test/doc/empleo.pdf")
        self.assertEqual(row["adjuntos"][0]["url"], row["url"])

    def test_crawl_follows_multiple_pages_and_deduplicates(self):
        pages = {
            "https://example.test/board": """<table class='public-notices'><tbody><tr><td><a href='/a'>Anuncio A</a></td><td>01/12/2026</td></tr></tbody></table>
            <a rel='next' href='?page=2'>Siguiente</a>""",
            "https://example.test/board?page=2": """<table class='public-notices'><tbody><tr><td><a href='/b'>Aprobación de presupuesto</a></td><td>02/12/2026</td></tr></tbody></table>
            <a rel='next' href='?page=3'>Siguiente</a>""",
            "https://example.test/board?page=3": """<table class='public-notices'><tbody><tr><td><a href='/b'>Aprobación de presupuesto</a></td><td>02/12/2026</td></tr></tbody></table>""",
        }
        result = crawl_board("https://example.test/board", pages.__getitem__)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Anuncio A", "Aprobación de presupuesto"})

    def test_page_cap_marks_result_truncated(self):
        first = "<table class='public-notices'><tbody><tr><td>Anuncio</td></tr></tbody></table><a rel='next' href='?page=2'>Siguiente</a>"
        result = crawl_board("https://example.test/board", lambda _url: first, max_pages=1)
        self.assertTrue(result.truncated)

    def test_municipal_archive_pagination_is_followed(self):
        pages = {
            MUNICIPAL_ARCHIVE: """<article class='item-page'><header><h3><a href='/transparencia/index.php/anuncio/1-reglamento'>Anuncio de reglamento</a></h3>
            <ul><li class='published'>Publicado el lunes, 03 Diciembre 2026 10:00</li></ul></header><a href='/transparencia/images/reglamento.pdf'>Documento</a></article>
            <ul><li class='pagination-next'><a href='/transparencia/index.php/anuncio?start=40'>Siguiente</a></li></ul>""",
            MUNICIPAL_ARCHIVE + "?start=40": """<article class='item-page'><header><h3><a href='/transparencia/index.php/anuncio/2-presupuesto'>Presupuesto 2026</a></h3>
            <ul><li class='published'>Publicado el martes, 02 Junio 2026 09:00</li></ul></header><a href='/transparencia/images/presupuesto.pdf'>Documento</a></article>""",
        }
        rows, visited, truncated = crawl_municipal_archive(pages.__getitem__)
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].endswith("reglamento.pdf"))

    def test_etablon_richfaces_pager_is_followed(self):
        def page(number, title, next_number):
            pager_next = (
                f"<td class='rich-datascr-inact' onclick=\"Event.fire(this, 'rich:datascroller:onscroll', {{'page': '{next_number}'}});\">{next_number}</td>"
                if next_number else "<td class='rich-datascr-button-dsbld'>»</td>"
            )
            return f"""<table id='j_id20:tabla_publicaciones' class='rich-table'><thead><tr><th>TÍTULO</th></tr></thead>
            <tbody><tr><td><a href='#'>{title}</a></td></tr></tbody></table>
            <table id='j_id20:scroll_table' class='rich-dtascroller-table'><tbody><tr>
            <td class='rich-datascr-act'>{number}</td>{pager_next}</tr></tbody></table>"""

        first = page(1, "Edicto de padrón", 2)
        second = page(2, "Anuncio de presupuesto", None)
        visited = []

        def post(_html, number):
            visited.append(number)
            return second

        result = crawl_rich_board("https://example.test/board", first, post)
        self.assertEqual(visited, [2])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Edicto de padrón", "Anuncio de presupuesto"})


if __name__ == "__main__":
    unittest.main()
