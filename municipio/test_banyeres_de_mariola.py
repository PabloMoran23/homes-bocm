from __future__ import annotations

import unittest
from urllib.parse import parse_qs

from municipio.adapters.banyeres_de_mariola import (
    ARCHIVE,
    BOARD,
    BanyeresDeMariolaAdapter,
    parse_listing,
)


def listing_row(number: int, title: str, dates: str) -> str:
    return (f'<tr><td><a href="{BOARD}anuncio.aspx?id={number}"><img alt="{title}"></a></td>'
            f'<td><span id="row_lblFecha">{dates}</span></td><td>{title}</td></tr>')


def archive_page(rows: str, page_index: int = 0) -> str:
    return (f'<input type="hidden" name="__VIEWSTATE" value="state{page_index}">'
            '<input type="hidden" name="__EVENTVALIDATION" value="valid">'
            f'<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">'
            f'<option value="0"{" selected" if page_index == 0 else ""}>Página 1 de 2</option>'
            f'<option value="1"{" selected" if page_index == 1 else ""}>Página 2 de 2</option>'
            f'</select>{rows}')


def detail(title: str, number: int) -> str:
    return (f'<div class="fechas-exposicion">Expuesto desde el día 04/01/2025</div>'
            f'<h2>{title}</h2><span id="x_lblCodigo">Código de anuncio: {number}</span>'
            '<p>Descripción oficial del anuncio.</p><h3>Documentos del anuncio</h3>'
            '<div class="adjunto-titulo">Documento PDF</div>'
            '<a class="adjunto-descargar" href="documento.aspx?id=77&amp;modo=guardar">Descargar</a>')


class BanyeresDeMariolaTests(unittest.TestCase):
    def test_listing_parses_absolute_source_and_explicit_dates(self) -> None:
        markup = archive_page(listing_row(12, "Bando de prueba", "02/03/2025 - 10/03/2025"))
        rows, hidden, pages = parse_listing(markup, ARCHIVE)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-03021-12")
        self.assertEqual(rows[0]["url"], BOARD + "anuncio.aspx?id=12")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-02")
        self.assertEqual(rows[0]["fecha_fin"], "2025-03-10")
        self.assertEqual(len(pages), 2)
        self.assertEqual(hidden["__VIEWSTATE"], "state0")

    def test_read_anuncios_follows_all_archive_pages_and_keeps_non_urbanism(self) -> None:
        row1 = listing_row(101, "Convocatoria de empleo público", "02/03/2025 - 10/03/2025")
        row2 = listing_row(202, "Bando de fiestas locales", "05/04/2025")
        visited_posts: list[dict[str, list[str]]] = []

        def fake_fetch(url: str, data: bytes | None = None) -> str:
            if url == BOARD + "default.aspx":
                return archive_page(row1)
            if url == BOARD + "tablon_rss.aspx":
                return ('<rss><channel><item><title>Convocatoria de empleo público</title>'
                        f'<link>{BOARD}anuncio.aspx?id=101</link><pubDate>Sun, 02 Mar 2025 00:00:00 GMT</pubDate>'
                        '</item></channel></rss>')
            if url == ARCHIVE:
                if data is None:
                    return archive_page(row1)
                post = parse_qs(data.decode())
                visited_posts.append(post)
                self.assertEqual(post["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], ["1"])
                self.assertEqual(post["__EVENTTARGET"], ["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"])
                return archive_page(row2, page_index=1)
            if "anuncio.aspx?id=101" in url:
                return detail("Convocatoria de empleo público", 101)
            if "anuncio.aspx?id=202" in url:
                return detail("Bando de fiestas locales", 202)
            raise AssertionError(f"Unexpected source request: {url}")

        result = BanyeresDeMariolaAdapter("banyeres-de-mariola").read_anuncios(BOARD, fetch=fake_fetch)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited_posts), 1)
        self.assertEqual({row["id"] for row in result.anuncios},
                         {"sedipualba-03021-101", "sedipualba-03021-202"})
        non_urbanism = next(row for row in result.anuncios if row["id"].endswith("202"))
        self.assertEqual(non_urbanism["titulo"], "Bando de fiestas locales")
        self.assertEqual(non_urbanism["descripcion"], "Descripción oficial del anuncio.")
        self.assertEqual(non_urbanism["adjuntos"][0]["url"],
                         BOARD + "documento.aspx?id=77&modo=guardar")

    def test_planning_parser_requires_and_returns_official_document_links(self) -> None:
        page = ('<a href="https://www.portademariola.com/normas.pdf">Texto Normas Subsidiarias de Planeamiento</a>'
                '<a href="https://www.portademariola.com/plano.pdf">Plano Normativa</a>'
                '<a href="https://www.portademariola.com/edicto.pdf">Edicto Aprobación Definitiva BOP</a>'
                '<a href="https://politicaterritorial.gva.es/fichas.pdf">Fichas UE</a>')
        row = BanyeresDeMariolaAdapter.parse_projects(page)[0]
        self.assertEqual(row["codigo_ine"], "03021")
        self.assertEqual(row["fecha_aprob"], "1997-07-28")
        self.assertEqual(row["fecha_publicacion"], "1997-11-05")
        self.assertEqual(row["url_documento"], "https://www.portademariola.com/normas.pdf")
        self.assertEqual(len(row["documentos"]), 5)


if __name__ == "__main__":
    unittest.main()
