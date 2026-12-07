import unittest
from urllib.error import URLError
from unittest.mock import patch

from municipio.adapters.o_paramo import (
    EMPLOYMENT_URL,
    EDICTOS_URL,
    ORDENANZAS_URL,
    REGULAMENTOS_URL,
    TAXAS_URL,
    OParamoAyuntamientoAdapter,
    parse_notice_detail,
    parse_plan,
)


def listing(title: str, content_id: int, page: int | None = None, next_page: int | None = None) -> str:
    link = (f'<a href="p_156_contenedor1_ayto_paramo.jsp?seccion=s_fdoc_d4_v1.jsp&'
            f'contenido={content_id}&tipo=5">{title}</a>')
    pager = ""
    if page is not None:
        pager = f'<a href="?seccion=s_ldoc_d11_v1.jsp&codbusqueda=739&numeroPagina={page}">&lt; Anterior</a>'
    if next_page is not None:
        pager += f'<a href="?seccion=s_ldoc_d11_v1.jsp&codbusqueda=739&numeroPagina={next_page}">Seguinte</a>'
    return f"<html><body><h1>Oferta de Emprego Municipal</h1>{link}{pager}</body></html>"


def detail(content_id: int, title: str, published: str) -> str:
    return f'''<html><body><h1>{title}</h1>
      <p>Data de creación: {published}</p><p>Data de publicación: {published}</p>
      <p>Entrada en vigor: {published}</p>
      <a href="/portal_localweb/RecursosWeb/DOCUMENTOS/8/{content_id}.pdf">Bases</a>
      </body></html>'''


class OParamoAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_dates_category_and_attachment(self):
        row = parse_notice_detail(
            detail(9001, "Aprobación de lista de persoas admitidas", "21 de mayo de 2026"),
            "http://www.concellodeparamo.es/documento?contenido=9001",
            "Aprobación de lista de persoas admitidas",
            "Oferta de Emprego Municipal",
        )
        self.assertEqual(row["categoria"], "Oferta de Emprego Municipal")
        self.assertEqual(row["fecha_publicacion"], "2026-05-21")
        self.assertEqual(row["adjuntos"][0]["url"], "http://www.concellodeparamo.es/portal_localweb/RecursosWeb/DOCUMENTOS/8/9001.pdf")
        self.assertEqual(row["documento_id"], "9001")

    def test_read_anuncios_follows_all_archive_pages_and_marks_seat_gap(self):
        page1 = listing("Proceso selectivo", 9001, next_page=2)
        page2 = listing("Bando de festas", 9002, page=1)

        def fake_fetch(url):
            if url == "https://concellodeparamo.sedelectronica.gal/":
                raise URLError("redirect loop")
            if url == EDICTOS_URL:
                return "<html><body><h1>Edictos</h1></body></html>", EDICTOS_URL
            if url == ORDENANZAS_URL:
                return listing("Ordenanza reguladora de taxa municipal", 9003), ORDENANZAS_URL
            if url == REGULAMENTOS_URL:
                return "<html><body><h1>Regulamentos</h1></body></html>", REGULAMENTOS_URL
            if url == TAXAS_URL:
                return "<html><body><h1>Taxas</h1></body></html>", TAXAS_URL
            if "numeroPagina=2" in url:
                return page2, url
            if "codbusqueda=739" in url:
                return page1, url
            if "contenido=9001" in url:
                return detail(9001, "Proceso selectivo", "21/05/2026"), url
            if "contenido=9002" in url:
                return detail(9002, "Bando de festas", "22/05/2026"), url
            if "contenido=9003" in url:
                return detail(9003, "Ordenanza reguladora de taxa municipal", "23/05/2026"), url
            raise AssertionError(f"Unexpected source request: {url}")

        with patch("municipio.adapters.o_paramo._fetch", side_effect=fake_fetch):
            result = OParamoAyuntamientoAdapter("o-paramo").read_anuncios("https://concellodeparamo.sedelectronica.gal/")
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"9001", "9002", "9003"})
        self.assertTrue(result.truncated)
        self.assertEqual(result.clicks, 8)  # archive lists and details, excluding the initial request

    def test_plan_requires_the_official_ine_row_and_explicit_date(self):
        html = "<table><tr><td>27043</td><td>Páramo, O</td><td>Plan Básico Municipal</td><td>2023-02-13</td></tr></table>"
        row = parse_plan(html)[0]
        self.assertEqual(row["codigo_ine"], "27043")
        self.assertEqual(row["fecha_aprob"], "2023-02-13")
        with self.assertRaises(ValueError):
            parse_plan("<table><tr><td>27043</td><td>Plan Básico Municipal</td></tr></table>")


if __name__ == "__main__":
    unittest.main()
