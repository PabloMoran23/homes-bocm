import unittest
from urllib.parse import parse_qs
from urllib.request import Request

from municipio.adapters.quart_de_les_valls import (
    ARCHIVE,
    BOARD,
    QuartDeLesVallsAyuntamientoAdapter,
    parse_detail,
    parse_listing,
)


def listing(title, ident, dates, pages=""):
    return f'''<h2>Anuncios publicados</h2><table><tbody><tr><td><a href="{BOARD.rsplit('/', 1)[0]}/anuncio.aspx?id={ident}"><img alt="{title}" /></a></td><td>{dates}</td><td>{title}</td></tr></tbody></table>{pages}'''


class QuartDeLesVallsAdapterTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_dates(self):
        page = listing("Bando de información electoral", "12345", "02/12/2026 - 20/12/2026")
        rows, indexes = parse_listing(page)
        self.assertEqual(indexes, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-46101-12345")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-20")
        self.assertIn("Bando de información electoral", rows[0]["titulo"])

    def test_listing_reads_all_pages_and_deduplicates_both_views(self):
        calls = []
        page1 = listing("Aviso de pleno", "101", "01/12/2026 - 10/12/2026",
                        '<select><option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option></select>')
        page2 = listing("Subvención cultural", "102", "02/12/2026 - 12/12/2026")
        detail = '<div id="leer"><h2>Detalle</h2></div><span>Código de anuncio: 102</span><div><div class="adjunto-titulo">Bases PDF</div><a class="adjunto-descargar" href="documento.aspx?id=3">Descargar</a></div>'

        def fake_fetch(request: Request) -> str:
            calls.append(request)
            if request.full_url == BOARD and request.data is None:
                return page1
            if request.full_url == ARCHIVE and request.data is None:
                return page1
            if request.data is not None:
                fields = parse_qs(request.data.decode())
                self.assertEqual(fields["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], ["1"])
                return page2
            return detail

        adapter = QuartDeLesVallsAyuntamientoAdapter("quart-de-les-valls", {"fetch": fake_fetch})
        result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"101", "102"})
        second = next(row for row in result.anuncios if row["documento_id"] == "102")
        self.assertEqual(second["codigo_anuncio"], "102")
        self.assertEqual(second["adjuntos"][0]["titulo"], "Bases PDF")
        self.assertEqual(sum(call.data is not None for call in calls), 2)

    def test_detail_without_optional_metadata_does_not_invent_values(self):
        row = {"id": "sedipualba-46101-77", "url": "https://quartdelesvalls.sede.dival.es/tablondeanuncios/anuncio.aspx?id=77"}
        enriched = parse_detail("<html><h2>Notice</h2></html>", row)
        self.assertNotIn("fecha_publicacion", enriched)
        self.assertNotIn("categoria", enriched)
        self.assertNotIn("adjuntos", enriched)


if __name__ == "__main__":
    unittest.main()
