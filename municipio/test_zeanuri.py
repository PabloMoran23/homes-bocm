from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.zeanuri import (
    BOARD_ROOT,
    ZeanuriAyuntamientoAdapter,
    _listing_notices,
    parse_notice,
)


NOTICE = """<!doctype html><html><head><title>Ayuntamiento de Zeanuri - Convocatoria de sesión plenaria</title></head>
<body><main id="main-content"><h1>Convocatoria de sesión plenaria</h1>
<div class="CSPTablon"><div class="CSPTablonLabelDesc"><div class="ms-rtestate-field">Sesión ordinaria del ayuntamiento.</div></div></div>
<div class="CSPTablonLabel">Remitente:</div><div>Ayuntamiento de Zeanuri</div>
<div class="CSPTablonLabel">Categoría:</div><div>Órganos colegiados</div>
<div class="CSPTablonLabel">Tiempo de vigencia:</div><div>17/06/2026 - 18/06/2026</div>
<a href="/TablonDocumentos/convocatoria.pdf">Convocatoria (pdf)</a>
<a href="/TablonFirmas/acredita.pdf">acredita.pdf</a></main></body></html>"""


class ZeanuriAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_dates_and_attachment(self):
        row = parse_notice(NOTICE, BOARD_ROOT + "20260617-anuncio-01.aspx")
        self.assertEqual(row["titulo"], "Convocatoria de sesión plenaria")
        self.assertEqual(row["categoria"], "Órganos colegiados")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["fecha_inicio_vigencia"], "2026-06-17")
        self.assertEqual(row["fecha_fin_vigencia"], "2026-06-18")
        self.assertEqual(row["descripcion"], "Sesión ordinaria del ayuntamiento.")
        self.assertEqual(row["url_documento"], "https://www.zeanuri.eus/TablonDocumentos/convocatoria.pdf")
        self.assertEqual(len(row["adjuntos"]), 2)

    def test_reader_follows_list_pagination_and_deduplicates(self):
        first = BOARD_ROOT + "ultimos-anuncios.aspx"
        second = BOARD_ROOT + "ultimos-anuncios.aspx?PageFirstRow=2"
        one = BOARD_ROOT + "20260617-anuncio-01.aspx"
        two = BOARD_ROOT + "20260618-anuncio-01.aspx"
        page1 = f'<a class="CSPTituloAnuncioTablon" href="{one}">Notice one</a><a href="{second}">Next</a>'
        page2 = f'<a class="CSPTituloAnuncioTablon" href="{one}">Notice one</a><a class="CSPTituloAnuncioTablon" href="{two}">Notice two</a>'
        content = {first: page1, second: page2, one: NOTICE, two: NOTICE.replace("Convocatoria de sesión plenaria", "Aviso municipal")}

        def fake_fetch(url, **kwargs):
            if url == "https://www.zeanuri.eus/sitemap.xml":
                return b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" />'
            if url in content:
                return content[url].encode("utf-8")
            return b"<html><body></body></html>"

        adapter = ZeanuriAyuntamientoAdapter("zeanuri")
        with patch("municipio.adapters.zeanuri._fetch", side_effect=fake_fetch), patch(
            "municipio.adapters.zeanuri._sitemap_urls", return_value=([], False)
        ):
            result = adapter.read_anuncios(first)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["url"] for row in result.anuncios}, {one, two})
        self.assertGreaterEqual(result.clicks, 10)
        self.assertFalse(result.truncated)

    def test_listing_discovers_only_official_notice_detail_pages(self):
        html = '<a class="CSPTituloAnuncioTablon" href="/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/20260101-anuncio-01.aspx">Edict</a><a class="CSPTituloAnuncioTablon" href="https://example.org/noticia.aspx">External</a>'
        notices, pages = _listing_notices(html, BOARD_ROOT + "Otros.aspx")
        self.assertEqual(notices, [BOARD_ROOT + "20260101-anuncio-01.aspx"])
        self.assertEqual(pages, [])


if __name__ == "__main__":
    unittest.main()
