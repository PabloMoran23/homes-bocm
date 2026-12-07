import unittest

from municipio.adapters.rotova import ARCHIVE, BOARD, HOST, read_rotova_board


def listing(title, code, dates, pages):
    options = "".join(
        f'<option value="{i}"{" selected=\"selected\"" if i == 0 else ""}>Página {i + 1} de {pages}</option>'
        for i in range(pages)
    )
    return f'''<form>
      <input type="hidden" name="__VIEWSTATE" value="state{code}">
      <input type="hidden" name="__EVENTVALIDATION" value="valid{code}">
      <div id="ctl00_ctl00_cphM_cph_pnlAnuncios"><table><tbody><tr>
        <td><span>{dates}</span></td><td><a href="https://{HOST}/tablondeanuncios/anuncio.aspx?id={code}">{title}</a></td>
      </tr></tbody></table></div>
      <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
    </form>'''


DETAIL = '''<div id="leer"><div class="fechas-exposicion">Expuesto anteriormente desde el día 04/03/2026 al 18/03/2026</div>
<h2>Convocatòria de plaça d'administratiu</h2><span id="x_lblCodigo">Código de anuncio: 12345</span>
<div style="padding: 10px; background-color: #FFFFFF;"><p>Proceso selectivo municipal</p></div>
<div class="adjunto"><div class="adjunto-titulo">Bases</div><a href="/tablondeanuncios/documento.aspx?id=3&amp;modo=guardar">Descargar</a></div></div>'''


class RotovaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_archive_pages(self):
        pages = {
            BOARD: listing("Convocatòria de plaça d'administratiu", 101, "04/03/2026 - 18/03/2026", 1),
            ARCHIVE: listing("Convocatòria de plaça d'administratiu", 101, "04/03/2026 - 18/03/2026", 2),
        }
        second = listing("Aprovació d'una ordenança", 202, "02/01/2026 - 20/01/2026", 2)
        post_calls = []

        def fake_post(url, data):
            post_calls.append((url, data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]))
            return second

        result = read_rotova_board(
            get_text=lambda url: pages[url],
            post_text=fake_post,
            detail_text=lambda url: DETAIL,
        )

        self.assertEqual(len(result.anuncios), 2)
        notice = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(notice["titulo"], "Convocatòria de plaça d'administratiu")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-04")
        self.assertEqual(notice["fecha_fin"], "2026-03-18")
        self.assertEqual(notice["codigo_anuncio"], "12345")
        self.assertEqual(notice["adjuntos"][0]["url"], "https://rotova.sede.dival.es/tablondeanuncios/documento.aspx?id=3&modo=guardar")
        self.assertEqual(post_calls, [(ARCHIVE, "1")])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
