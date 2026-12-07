import unittest

from municipio.adapters.marcilla import (
    ARCHIVE,
    BOARD,
    MarcillaAyuntamientoAdapter,
    parse_detail,
    parse_list_page,
)


def listing(code, title, dates, *, page_count=1):
    options = "".join(f'<option value="{i}">Página {i + 1} de {page_count}</option>' for i in range(page_count))
    return f'''<html><title>Tablón de anuncios</title><h2>Anuncios publicados</h2>
    <table><tr><td><a href="{BOARD}anuncio.aspx?id={code}"><img alt="{title}" /></a></td>
    <td><span>{dates}</span></td><td>{title}</td></tr></table>
    <form><input type="hidden" name="__VIEWSTATE" value="state" />
    <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios" id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">{options}</select></form></html>'''


class MarcillaAdapterTest(unittest.TestCase):
    def test_non_urbanism_notice_and_explicit_dates(self):
        source = listing("123", "BANDO - Renovación de abono de agua", "02/12/2026 - 20/12/2026")
        rows, pages = parse_list_page(source, BOARD)
        self.assertEqual(pages, 1)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "BANDO - Renovación de abono de agua")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["fecha_fin"], "2026-12-20")
        self.assertEqual(row["id"], "marcilla-sedipualba-123")
        detail = '''<div id="leer"><div class="fechas-exposicion">Expuesto desde el día 02/12/2026</div>
          <h2>BANDO - Renovación de abono de agua</h2><span>Código de anuncio: 123</span>
          <div style="padding: 10px; background: white"><p>Información municipal para familias.</p></div>
          <div id="x_divDocumento"><div class="adjunto-titulo">Bando firmado</div>
          <a href="documento.aspx?id=1&amp;modo=guardar" class="adjunto-descargar noresaltar">Descargar</a></div></div>'''
        enriched = parse_detail(detail, row)
        self.assertEqual(enriched["descripcion"], "Información municipal para familias.")
        self.assertEqual(enriched["adjuntos"][0]["url"], BOARD + "documento.aspx?id=1&modo=guardar")

    def test_archive_pagination_collects_each_page(self):
        first = listing("10", "Acta municipal", "01/11/2026 - 30/11/2026", page_count=2)
        second = listing("9", "Bases plaza operario", "30/10/2026 - 15/11/2026", page_count=2)

        def fake_detail(url, data=None):
            if data is not None:
                return second.encode()
            if url == BOARD:
                return listing("11", "Aviso municipal", "03/12/2026 - 10/12/2026").encode()
            if url == ARCHIVE:
                return first.encode()
            if "id=10" in url:
                return b'<div id="leer"><h2>Acta municipal</h2></div>'
            if "id=9" in url:
                return b'<div id="leer"><h2>Bases plaza operario</h2></div>'
            return b'<div id="leer"><h2>Aviso municipal</h2></div>'

        adapter = MarcillaAyuntamientoAdapter("marcilla", fetcher=fake_detail)
        result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"9", "10", "11"})
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
