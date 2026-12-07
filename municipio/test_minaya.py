import unittest
from unittest.mock import patch

from municipio.adapters.minaya import (
    ARCHIVE_URL,
    BOARD_URL,
    MinayaAyuntamientoAdapter,
    parse_listing,
    parse_planning_features,
)


def listing(title, code, date_text, *, pages=1, selected=0):
    pager = ""
    if pages > 1:
        pager = '<select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">' + "".join(
            f'<option value="{index}"{" selected=\"selected\"" if index == selected else ""}>Página {index + 1} de {pages}</option>'
            for index in range(pages)
        ) + "</select>"
    return f'''<html><h2>Anuncios publicados</h2><table class="tabla gridview"><tbody><tr>
    <td><a href="{BOARD_URL.rsplit('/', 1)[0]}/anuncio.aspx?id={code}"><img alt="{title}"></a></td>
    <td><span>{date_text}</span></td><td>{title}</td></tr></tbody></table>{pager}</html>'''


class _Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}

    def get(self, url, **kwargs):
        code = url.split("id=")[-1]
        return _Response(f'''<div id="leer"><div class="fechas-exposicion">Expuesto actualmente desde el día 04/03/2026</div>
        <h2>Notice {code}</h2><span>Código de anuncio: {code}</span><div style="background-color: #FFFFFF"><p>Detalle de fuente</p></div>
        <div class="adjunto"><div class="adjunto-titulo">Acta</div>
        <a href="https://minaya.sedipualba.es/tablondeanuncios/documento.aspx?id=900"></a></div></div>''')


class MinayaAdapterTests(unittest.TestCase):
    def test_parses_all_rows_and_dates_including_non_urbanism(self):
        html = listing("CONVOCATORIA SESIÓN PLENO EXTRAORDINARIO", "1042", "28/01/2022 - 27/02/2022")
        records, pages = parse_listing(html, BOARD_URL)
        self.assertEqual(pages, None)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "CONVOCATORIA SESIÓN PLENO EXTRAORDINARIO")
        self.assertEqual(records[0]["fecha_publicacion"], "2022-01-28")
        self.assertEqual(records[0]["fecha_fin"], "2022-02-27")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_crawls_every_advertised_archive_page_and_unions_with_board(self):
        adapter = MinayaAyuntamientoAdapter("minaya")
        pages = {
            (BOARD_URL, 0): listing("Anuncio actual", "100", "01/01/2026"),
            (ARCHIVE_URL, 0): listing("Anuncio antiguo A", "200", "02/01/2025", pages=2),
            (ARCHIVE_URL, 1): listing("ANUNCIO DE EMPLEO", "201", "03/01/2025", pages=2, selected=1),
        }

        def fake_page(_session, source_url, page_index):
            return pages[(source_url, page_index)]

        with patch.object(adapter, "_page_request", side_effect=fake_page), patch(
            "municipio.adapters.minaya.requests.Session", return_value=_Session()
        ):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"100", "200", "201"})
        self.assertEqual(result.clicks, 6)  # 3 list pages plus 3 detail pages.
        employment = next(row for row in result.anuncios if row["documento_id"] == "201")
        self.assertEqual(employment["fecha_publicacion"], "2025-01-03")
        self.assertEqual(employment["adjuntos"][0]["url"], "https://minaya.sedipualba.es/tablondeanuncios/documento.aspx?id=900")

    def test_parses_verified_regional_planning_record_without_fabricated_geometry(self):
        rows = parse_planning_features({"features": [{"attributes": {
            "COD_INE": "02048", "PLAN_": "NNSS-B", "NOM_PLAN": "Normas Subsidiarias tipo b",
            "FECHA_APRO": 420076800000, "FECHA_ACTU": 1520553600000,
            "DESCARGA": "https://ficheroscomunes.castillalamancha.es/planeamiento/ALBACETE/02048_MINAYA.zip",
            "OBSERVAC": None,
        }}]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "02048")
        self.assertEqual(rows[0]["fecha_aprob"], "1983-04-25")
        self.assertEqual(rows[0]["fecha_actualizacion"], "2018-03-09")
        self.assertNotIn("geometry", rows[0])


if __name__ == "__main__":
    unittest.main()
