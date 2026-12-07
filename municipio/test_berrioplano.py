import unittest

from municipio.adapters.berrioplano import ARCHIVE, BOARD, RSS, BerrioplanoAyuntamientoAdapter


def listing(entries):
    rows = "".join(
        f'<tr><td><a href="{href}" title="Haga clic aquí para ver el anuncio">ver</a></td>'
        f'<td><span>{dates}</span></td><td>{title}</td></tr>'
        for href, dates, title in entries
    )
    return f'<table class="tabla gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>{rows}</table>'


class BerrioplanoAdapterTest(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_and_explicit_dates(self):
        html = listing([("anuncio.aspx?id=7", "02/12/2026 - 20/12/2026", "BANDO VACUNACIÓN ANTIRRÁBICA")])
        row, = BerrioplanoAyuntamientoAdapter.parse_listing(html, BOARD)
        self.assertEqual(row["titulo"], "BANDO VACUNACIÓN ANTIRRÁBICA")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["fecha_fin"], "2026-12-20")

    def test_reads_both_official_listing_pages_and_deduplicates(self):
        active = listing([("anuncio.aspx?id=7", "02/12/2026 - 20/12/2026", "Bando")])
        archive = listing([
            ("anuncio.aspx?id=7", "02/12/2026 - 20/12/2026", "Bando"),
            ("anuncio.aspx?id=8", "01/11/2026 - 15/11/2026", "Acta"),
        ])
        detail = '<div id="contenido"><h2>Bando</h2><p>Código de anuncio: 7</p><p>Sello de tiempo 02/12/2026 10:30</p></div>'
        rss = '<?xml version="1.0"?><rss><channel><item><title>Bando</title><link>https://sedeelectronica.berrioplano.es/tablondeanuncios/anuncio.aspx?id=7</link><pubDate>Wed, 02 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>'
        pages = {BOARD: active, ARCHIVE: archive, RSS: rss}
        pages.update({f"https://sedeelectronica.berrioplano.es/tablondeanuncios/anuncio.aspx?id={i}": detail for i in (7, 8)})
        adapter = BerrioplanoAyuntamientoAdapter("berrioplano", {"fetch": pages.__getitem__})
        result = adapter.read_anuncios(BOARD)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"7", "8"})
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 5)

    def test_archive_limit_marks_capture_truncated(self):
        entries = [(f"anuncio.aspx?id={i}", "01/01/2026 - 02/01/2026", f"Aviso {i}") for i in range(30)]
        pages = {BOARD: listing([]), ARCHIVE: listing(entries), RSS: '<rss><channel/></rss>'}
        adapter = BerrioplanoAyuntamientoAdapter("berrioplano", {"fetch": pages.__getitem__})
        result = adapter.read_anuncios(BOARD)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
