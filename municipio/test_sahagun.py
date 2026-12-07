import unittest
from unittest.mock import patch

from municipio.adapters.sahagun import (
    SahagunAyuntamientoAdapter,
    parse_municipal_archive,
    parse_planning_inventory,
)
from municipio.gestiona_board import BoardResult


class SahagunAdapterTests(unittest.TestCase):
    def test_municipal_archive_keeps_non_urbanism_notice_and_date(self):
        html = """
        <div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/2025/bolsa.html">Bases de la bolsa de empleo de auxiliar administrativo</a></h3>
        <strong>Fecha de publicación:</strong> Tue Jul 28 00:00:00 CEST 2020<br></div>
        """
        rows, next_pages = parse_municipal_archive(
            html, "https://www.aytosahagun.es/ayuntamiento/tablon-de-anuncios/index1.html"
        )
        self.assertEqual(next_pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases de la bolsa de empleo de auxiliar administrativo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2020-07-28")
        self.assertEqual(rows[0]["fuente"], "web_municipal")

    def test_read_anuncios_follows_all_exposed_municipal_pages(self):
        page1 = """
        <div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/2026/notice-a.html">Anuncio de la convocatoria de empleo</a></h3>
        <strong>Fecha de publicación:</strong> Tue Jul 28 00:00:00 CEST 2020</div>
        <a rel="next" href="index1.html?page=2">Siguiente</a>
        """
        page2 = """
        <div class="impar"><h3><a href="/_contenidos/tablon-de-anuncios/2025/notice-b.html">Aprobación inicial del presupuesto municipal</a></h3>
        <strong>Fecha de publicación:</strong> Tue Feb 18 00:00:00 CET 2020</div>
        """
        adapter = SahagunAyuntamientoAdapter(
            "sahagun", {"municipal_board_url": "https://www.aytosahagun.es/ayuntamiento/tablon-de-anuncios/index1.html"}
        )
        calls = []

        def fake_get(url):
            calls.append(url)
            if "/_contenidos/" in url:
                return "<html></html>"
            return page1 if "page=2" not in url else page2

        adapter._get = fake_get
        board_result = BoardResult("https://sahagun.sedelectronica.es/board/", [], 0, False)
        with patch("municipio.adapters.sahagun.read_board", return_value=board_result):
            result = adapter.read_anuncios("https://sahagun.sedelectronica.es/board/")
        self.assertEqual(sum("/_contenidos/" not in url for url in calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertIn("Aprobación inicial del presupuesto municipal", {row["titulo"] for row in result.anuncios})

    def test_planning_inventory_preserves_documented_dates_and_links(self):
        html = """
        <table class="cuadroAplicacion">
        <tr><th>Libro</th></tr>
        <tr><td><span title="Planeamiento urbanístico">PU</span></td>
        <td><span title="Normas Urbanísticas Municipales">NUM</span></td>
        <td><a>29/02/2024</a></td><td>29/10/2020</td>
        <td>MODIFICACIÓN Nº 6 DE LAS NUM</td>
        <td><a href="/PlanPublica/ldoc_files.do?cDocId=299673"><img title="Listado de ficheros"></a></td></tr>
        </table>
        """
        rows = parse_planning_inventory(html, "https://servicios.jcyl.es/PlanPublica/search.do")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-02-29")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2020-10-29")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=299673")


if __name__ == "__main__":
    unittest.main()
