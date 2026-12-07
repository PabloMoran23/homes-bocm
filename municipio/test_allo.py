import unittest

from municipio.adapters.allo import _read_list, parse_notice_list, parse_siun_project


def _row(doc_id: int, title: str, dates: str) -> str:
    return f'''<tr class="clickable"><td><a href="https://allo.sedipualba.es/tablondeanuncios/anuncio.aspx?id={doc_id}"></a></td><td>{dates}</td><td>{title}</td></tr>'''


def _page(index: int, rows: str) -> str:
    return f'''<html><form><input type="hidden" name="__VIEWSTATE" value="v{index}"/><table class="gridview">{rows}</table><select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios" name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"><option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option></select></form></html>'''


class FakeResponse:
    def __init__(self, text, url):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, first, second):
        self.headers = {}
        self.first = first
        self.second = second
        self.posts = []

    def get(self, url, timeout):
        return FakeResponse(self.first, url)

    def post(self, url, data, timeout):
        self.posts.append(data)
        return FakeResponse(self.second, url)


class AlloAdapterTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_explicit_dates(self):
        html = _page(0, _row(42, "Convocatoria de empleo público", "02/01/2026 - 20/01/2026"))
        rows, pages = parse_notice_list(html, "https://allo.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(pages, 2)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-01-20")
        self.assertTrue(rows[0]["id"].startswith("allo-sedipualba-"))

    def test_reads_each_published_list_page(self):
        first = _page(0, _row(42, "Convocatoria de empleo público", "02/01/2026 - 20/01/2026"))
        second = _page(1, _row(43, "Aprobación de presupuesto", "03/02/2026 - 18/02/2026"))
        session = FakeSession(first, second)
        rows, pages, truncated = _read_list(session, "https://allo.sedipualba.es/tablondeanuncios/default.aspx", archive=False)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual({row["documento_id"] for row in rows}, {"42", "43"})
        self.assertEqual(session.posts[0]["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], "1")
        self.assertEqual(session.posts[0]["__EVENTTARGET"], "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios")

    def test_siun_record_preserves_verified_plan_metadata_without_geometry(self):
        summary = {
            "idInstrumento": 17235,
            "denominacion": "PLAN GENERAL MUNICIPAL",
            "fechaDefinitiva": "2021-08-31T00:00:00",
            "tipoInstrumento": "Plan General Municipal",
            "municipios": [{"idMunicipio": 0, "denominacion": "ALLO"}],
        }
        detail = {
            "idInstrumento": 17235,
            "numExpediente": "SIUN-17235",
            "descripcion": None,
            "instrumentosDocumentos": [{"denominacion": "Memoria", "idTipoDocumento": 1,
                                         "rutaFichero": "https://example.navarra.es/plan.pdf"}],
            "tramites": [{"fase": {"denominacion": "Definitiva"},
                          "fecha": "2021-08-31T00:00:00", "resolucion": {"denominacion": "Aprobación"}}],
        }
        record = parse_siun_project(summary, detail)
        self.assertEqual(record["id"], "navarra-siun-allo-17235")
        self.assertEqual(record["fecha_aprob"], "2021-08-31")
        self.assertEqual(record["tipo"], "Plan General Municipal")
        self.assertEqual(record["documentos"][0]["url"], "https://example.navarra.es/plan.pdf")
        self.assertIsNone(record["geometry"])
        self.assertFalse(record["publication_ready"])


if __name__ == "__main__":
    unittest.main()
