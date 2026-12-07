from __future__ import annotations

import unittest

from municipio.adapters.catadau import BOARD, RSS, CatadauAyuntamientoAdapter


def listing(url: str, title: str, dates: str, next_url: str | None = None) -> str:
    next_anchor = f'<a class="pager-siguiente" title="Siguiente" href="{next_url}">Siguiente</a>' if next_url else ""
    return f'''<html><div id="ctl00_ctl00_cphM_cph_pnlAnuncios">
      <table><tbody><tr class="clickable"><td><a href="{url}" title="Ver anuncio"></a></td>
      <td><span>{dates}</span></td><td>{title}</td></tr></tbody></table>{next_anchor}
      </div></html>'''


def detail(title: str, code: str, attachment_id: int) -> str:
    return f'''<html><div id="contenido"><div class="fechas-exposicion">Expuesto actualmente desde el día 04/12/2026</div>
      <h2>{title}</h2><span id="ctl00_ctl00_cphM_cph_lblCodigo">Código de anuncio: {code}</span>
      <div><p>Acuerdo publicado por el ayuntamiento.</p></div>
      <h3>Documentos del anuncio</h3>
      <div class="adjunto" data-clickable-url="https://catadau.sede.dival.es/tablondeanuncios/documento.aspx?id={attachment_id}&amp;modo=abrir">
      <div class="adjunto-titulo">Documento oficial</div>
      <a class="adjunto-descargar" href="https://catadau.sede.dival.es/tablondeanuncios/documento.aspx?id={attachment_id}&amp;modo=guardar">descargar</a></div>
      </div></html>'''


class CatadauAnnouncementsTests(unittest.TestCase):
    def test_non_urban_notice_keeps_dates_and_document_metadata(self) -> None:
        url = "https://catadau.sede.dival.es/tablondeanuncios/anuncio.aspx?id=123"
        pages = {
            BOARD: listing(url, "Convocatoria de reunión vecinal", "04/12/2026 - 20/12/2026"),
            "https://catadau.sede.dival.es/tablondeanuncios/default.aspx?pub=false": '<div id="ctl00_ctl00_cphM_cph_pnlAnuncios"></div>',
            RSS: f'<rss><channel><item><title>Convocatoria de reunión vecinal</title><link>{url}</link><pubDate>Fri, 04 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>',
            url: detail("Convocatoria de reunión vecinal", "123", 456),
        }
        result = CatadauAyuntamientoAdapter("catadau").read_anuncios(BOARD, fetch=pages.__getitem__, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de reunión vecinal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["fecha_fin"], "2026-12-20")
        self.assertEqual(notice["codigo_anuncio"], "123")
        self.assertEqual(notice["descripcion"], "Acuerdo publicado por el ayuntamiento.")
        self.assertEqual(notice["adjuntos"][0]["url"], "https://catadau.sede.dival.es/tablondeanuncios/documento.aspx?id=456&modo=guardar")
        self.assertTrue(notice["id"].startswith("catadau-sedipualba-"))

    def test_follows_multiple_list_pages_and_deduplicates_rss(self) -> None:
        first = "https://catadau.sede.dival.es/tablondeanuncios/anuncio.aspx?id=1"
        second = "https://catadau.sede.dival.es/tablondeanuncios/anuncio.aspx?id=2"
        page2 = "https://catadau.sede.dival.es/tablondeanuncios/default.aspx?page=2"
        archive_url = "https://catadau.sede.dival.es/tablondeanuncios/default.aspx?pub=false"
        archive_page2 = archive_url + "&__archive_page=1"
        pages = {
            BOARD: listing(first, "Bando de limpieza", "01/12/2026 - 12/12/2026", page2),
            page2: listing(second, "Acta de pleno", "02/12/2026 - 13/12/2026"),
            archive_url: '<div id="ctl00_ctl00_cphM_cph_pnlAnuncios"></div><select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios"><option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option></select>',
            archive_page2: listing("https://catadau.sede.dival.es/tablondeanuncios/anuncio.aspx?id=3", "Normativa de horarios", "03/12/2026 - 14/12/2026"),
            RSS: f'''<rss><channel>
              <item><title>Bando de limpieza</title><link>{first}</link><pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate></item>
              <item><title>Acta de pleno</title><link>{second}</link><pubDate>Wed, 02 Dec 2026 00:00:00 GMT</pubDate></item>
            </channel></rss>''',
            first: detail("Bando de limpieza", "1", 11),
            second: detail("Acta de pleno", "2", 22),
            "https://catadau.sede.dival.es/tablondeanuncios/anuncio.aspx?id=3": detail("Normativa de horarios", "3", 33),
        }
        result = CatadauAyuntamientoAdapter("catadau").read_anuncios(BOARD, fetch=pages.__getitem__, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando de limpieza", "Acta de pleno", "Normativa de horarios"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)


if __name__ == "__main__":
    unittest.main()
