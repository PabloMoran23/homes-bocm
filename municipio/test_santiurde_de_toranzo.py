import unittest

from municipio.adapters.santiurde_de_toranzo import (
    BOARD_URL,
    SEDE_HOME_URL,
    SantiurdeDeToranzoAyuntamientoAdapter,
    enrich_notice,
    parse_listing,
)


def listing(title, slug, next_page=None, date_text="9 octubre, 2026"):
    next_link = f'<a href="{next_page}">Siguiente »</a>' if next_page else ""
    return f"""<html><body>
    <article class="elementor-post category-tablon-de-edictos-y-anuncios">
      <h2 class="elementor-post__title"><a href="https://www.ayto-santiurde.com/{slug}/">{title}</a></h2>
      <span class="elementor-post-date">{date_text}</span>
    </article>{next_link}</body></html>"""


class SantiurdeDeToranzoAdapterTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_iso_date(self):
        html = listing("Finalizadas las obras de mejora de camino rural en Villasevil", "obras-villasevil")
        rows, next_page = parse_listing(html, BOARD_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Finalizadas las obras de mejora de camino rural en Villasevil")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-09")
        self.assertIn("tablon-de-edictos-y-anuncios", rows[0]["categorias_originales"])

    def test_reader_follows_all_listing_pages_and_deduplicates_notices(self):
        page2 = BOARD_URL.rstrip("/") + "/2/"
        pages = {
            BOARD_URL: listing("Finalizadas obras de camino", "obras", page2),
            page2: listing("Oferta de empleo municipal", "empleo", date_text="10 octubre, 2026"),
        }
        details = {
            "https://www.ayto-santiurde.com/obras/": """<div class="elementor-widget-theme-post-content"><p>Obras finalizadas.</p><a href="/wp-content/uploads/2026/10/aviso.pdf">Descarga</a></div>""",
            "https://www.ayto-santiurde.com/empleo/": """<div class="elementor-widget-theme-post-content"><p>Expediente 2026/7. Procedimiento: selección.</p></div>""",
        }
        adapter = SantiurdeDeToranzoAyuntamientoAdapter("santiurde-de-toranzo")

        def fake_fetch(url, evidence_name):
            if url in pages:
                return pages[url]
            return details[url]

        adapter._fetch = fake_fetch
        adapter._read_sede_board = lambda: ([], False)
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertIn("Finalizadas obras de camino", by_title)
        self.assertEqual(by_title["Finalizadas obras de camino"]["adjuntos"][0]["url"],
                         "https://www.ayto-santiurde.com/wp-content/uploads/2026/10/aviso.pdf")
        self.assertEqual(by_title["Oferta de empleo municipal"]["expediente"], "2026/7")
        self.assertEqual(by_title["Oferta de empleo municipal"]["procedimiento"], "selección")

    def test_detail_metadata_is_only_taken_when_explicit(self):
        record = {"url": "https://www.ayto-santiurde.com/example/", "descripcion": None}
        result = enrich_notice(record, '<div class="elementor-widget-theme-post-content">Sin fechas ni expediente.</div>')
        self.assertIsNone(result.get("expediente"))
        self.assertIsNone(result.get("fecha_publicacion_boc"))

    def test_sede_notice_keeps_procedencia_type_and_explicit_end_date(self):
        adapter = SantiurdeDeToranzoAyuntamientoAdapter("santiurde-de-toranzo")
        listing_url = "https://simplicant01.simplificacloud.com/board/list.aspx?sesionId=temporary"
        detail_url = "https://simplicant01.simplificacloud.com/board/detail.aspx?numint=ABC123"
        listing_html = f"""<table id="GridView">
          <tr><th>Fecha</th><th>Título del anuncio</th><th>Procedencia</th><th>Tipo de documento</th></tr>
          <tr class="selec" onclick="window.open('detail.aspx?numint=ABC123','_self')">
            <td>12/11/2026 10:55:35</td><td>Edicto de prueba. ACTA N ÚMERO 475/2026</td><td>NOTARÍA</td><td>Edicto</td>
          </tr></table>"""
        detail_html = """<div>Anuncio válido desde: 12/11/2026 10:55:35
          Fecha fin: 13/12/2026 23:59:59
          Origen: Procedencia externa anuncio
          Procedencia: NOTARÍA
          Tipo de documento: Edicto
          <a href="/dlg/Comun/dlgDownloadFileAnnoncement.aspx?IdAbsDoc=abc">Descargar documento PDF asociado</a>
          </div>"""

        def fake_sede_fetch(url, evidence_name):
            if url == SEDE_HOME_URL:
                return '<a href="' + listing_url + '">Tablón de anuncios</a>', url
            if url == listing_url:
                return listing_html, listing_url
            self.assertEqual(url, detail_url)
            return detail_html, detail_url

        adapter._fetch_sede = fake_sede_fetch
        rows, truncated = adapter._read_sede_board()
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-12")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-13")
        self.assertEqual(rows[0]["expediente"], "Acta 475/2026")
        self.assertEqual(rows[0]["categoria"], "Edicto")
        self.assertEqual(rows[0]["procedencia"], "NOTARÍA")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].endswith("IdAbsDoc=abc"))


if __name__ == "__main__":
    unittest.main()
