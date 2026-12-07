import unittest

from municipio.adapters.navas_del_madrono import (
    parse_bandomovil_page,
    parse_sitex_figure,
    parse_sitex_register,
    read_bandomovil_archive,
)


def _page(item_id: int, page: int, title: str, category: str, published: str) -> str:
    return f'''<html><body>
      <a href="/navasdelmadrono/{item_id}/{page}" class="external">
        <div class="post-category"><h3>{title}</h3></div>
        <div class="post-publication"><p>{published}</p></div>
        <span class="badge">{category}</span>
        <div class="comunicadobody"><div>Texto completo del aviso.</div></div>
      </a>
      <a onclick="window.location.href='/web.php?municipio=navasdelmadrono&amp;pag=2'"><div>2</div></a>
    </body></html>'''


class NavasDelMadronoAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_category(self):
        html = _page(101, 0, "Aviso de actividad cultural", "Cultura", "04-Diciembre-2026 15:46")
        rows, last_page = parse_bandomovil_page(html)
        self.assertEqual(last_page, 2)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Cultura")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["titulo"], "Aviso de actividad cultural")

    def test_archive_visits_each_advertised_page_and_deduplicates(self):
        pages = {
            "https://www.bandomovil.com/navasdelmadrono": _page(
                101, 0, "Aviso cultural", "Cultura", "04-Diciembre-2026 15:46"
            ),
            "https://www.bandomovil.com/web.php?municipio=navasdelmadrono&pag=1": _page(
                101, 1, "Aviso cultural", "Cultura", "04-Diciembre-2026 15:46"
            ),
            "https://www.bandomovil.com/web.php?municipio=navasdelmadrono&pag=2": _page(
                102, 2, "Bando de tráfico", "Avisos", "03-Diciembre-2026 10:00"
            ),
        }
        visited_urls = []

        def fetch(url):
            visited_urls.append(url)
            return pages[url]

        rows, visited, truncated = read_bandomovil_archive(fetch=fetch, sleep=lambda _: None)
        self.assertEqual(visited, 3)
        self.assertEqual(len(visited_urls), 3)
        self.assertEqual(len(rows), 2)
        self.assertFalse(truncated)
        self.assertEqual(rows[1]["categoria"], "Avisos")

    def test_sitex_register_matches_exact_municipal_rows(self):
        html = """<table>
          <tr><td>CC/026/2025</td><td>07/04/2025</td><td>NNSS.M-011</td>
          <td>Navas del Madroño</td><td>Vigente</td>
          <td><a href="/SITEX/planeamiento?ptofigura=40774">Detalle</a></td></tr>
          <tr><td>CC/027/2025</td><td>14/04/2025</td><td>PGM.ED-001</td>
          <td>Ceclavín</td><td>Vigente</td>
          <td><a href="/SITEX/planeamiento?ptofigura=123">Detalle</a></td></tr>
        </table>"""
        rows = parse_sitex_register(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["figure_id"], "40774")
        self.assertEqual(rows[0]["fecha_deposito"], "2025-04-07")

    def test_sitex_figure_preserves_process_dates_and_public_documents(self):
        html = """<table><tr><th>INFORMACIÓN GENERAL</th></tr>
          <tr><td>Figura urbanística</td><td>Modificación NNSS</td></tr>
          <tr><td>Estado</td><td>Vigente</td></tr></table>
          <table><tr><th>TRÁMITES</th></tr>
          <tr><td>27/02/2025</td><td>Acuerdo de la CUOTEX: aprobación definitiva</td></tr>
          <tr><td>16/04/2025</td><td>Publicación en DOE de la aprobación definitiva</td></tr></table>
          <a href="https://doe.juntaex.es/files/plan.pdf">Publicación DOE</a>"""
        row = parse_sitex_figure(html, "40774")
        self.assertEqual(row["fecha_acuerdo"], "2025-02-27")
        self.assertEqual(row["fecha_publicacion"], "2025-04-16")
        self.assertEqual(row["documentos"][0]["url"], "https://doe.juntaex.es/files/plan.pdf")


if __name__ == "__main__":
    unittest.main()
