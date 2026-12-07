import unittest

from municipio.adapters.canada_rosal import crawl_archive, crawl_board


def _row(reference, category, title, published, expires):
    cells = [
        "41901", reference, category,
        f"/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=doc-{reference}",
        "", title, "ALCALDÍA", published, "C", "a" * 64, expires, "", "",
    ]
    return "<tr class='odd'>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


def _page(rows, next_url=None):
    link = f"<a href='{next_url}'>2</a>" if next_url else ""
    return f"<html><table class='tablaGrid'>{''.join(rows)}</table>{link}</html>"


class CanadaRosalBoardTest(unittest.TestCase):
    def test_captures_non_urbanism_and_follows_all_listing_pages(self):
        first = "https://sede.canadarosal.es/tablon-1.0/do/entradaPublica?ine=41901"
        second = "https://sede.canadarosal.es/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41901"
        pages = {
            first: _page([_row("821", "Empleo", "Convocatoria de empleo público", "04/12/2026 09:01:58", "22/12/2026")], second),
            second: _page([_row("820", "PRESUPUESTOS", "Aprobación inicial de suplemento de crédito", "04/12/2026 08:47:55", "30/12/2026")]),
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = crawl_board(first, fetch)

        self.assertEqual(visited, [first, second])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["referencia"] for row in result.anuncios], ["821", "820"])
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[1]["categoria"], "PRESUPUESTOS")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[0]["fecha_fin"], "2026-12-22")
        self.assertTrue(result.anuncios[0]["adjuntos"][0]["url"].endswith("doc-821"))

    def test_failed_later_page_keeps_rows_and_marks_truncated(self):
        first = "https://sede.canadarosal.es/tablon-1.0/do/entradaPublica?ine=41901"
        second = "https://sede.canadarosal.es/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41901"

        def fetch(url):
            if url == first:
                return _page([_row("821", "Empleo", "Convocatoria de empleo público", "04/12/2026", "22/12/2026")], second)
            raise OSError("temporary page failure")

        result = crawl_board(first, fetch)

        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)

    def test_reads_municipal_archive_pagination_and_attached_notice(self):
        first = "https://www.canadarosal.es/es/ayuntamiento/bandos-y-comunicados/"
        second = first + "index.html?page=2"
        detail_one = first + "BANDO-UNO/"
        detail_two = first + "COMUNICADO-DOS/"
        pages = {
            first: (
                "<div class='listado tablon'><div class='item'><h3><a href='BANDO-UNO/'>Bando uno</a></h3>"
                "<p>01/12/2025 - 06/01/2026</p></div></div><a href='index.html?page=2'>2</a>"
            ),
            second: (
                "<div class='listado tablon'><div class='item'><h3><a href='/es/ayuntamiento/bandos-y-comunicados/COMUNICADO-DOS/'>Comunicado dos</a></h3>"
                "<p>05/01/2020 - 20/01/2020</p></div></div>"
            ),
            detail_one: "<main><div class='detail-p'>Contenido del bando</div><a href='/export/sites/canadarosal/bando.pdf'>PDF</a></main>",
            detail_two: "<main><div class='detail-p'>Contenido del comunicado</div></main>",
        }

        result = crawl_archive(first, lambda url: pages[url])

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["fecha_inicio_exposicion"], "2025-12-01")
        self.assertEqual(result.anuncios[0]["fecha_fin_exposicion"], "2026-01-06")
        self.assertEqual(result.anuncios[0]["descripcion"], "Contenido del bando")
        self.assertEqual(result.anuncios[0]["adjuntos"][0]["url"], "https://www.canadarosal.es/export/sites/canadarosal/bando.pdf")


if __name__ == "__main__":
    unittest.main()
