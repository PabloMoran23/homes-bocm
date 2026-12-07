import unittest
import urllib.parse

from municipio.adapters.boimorto import (
    BOARD_URL,
    BoimortoAyuntamientoAdapter,
    parse_detail,
    parse_listing,
    parse_planning_inventory,
)


class BoimortoParserTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_source_metadata(self):
        html = '''<div class="noticia top40"><h3><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_17.html">Contratación</a></h3>
        <p class="fecha">04/11/2026</p><p>Contratos menores, tercer trimestre</p></div>'''
        rows = parse_listing(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Contratación")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
        self.assertEqual(rows[0]["titulo"], "Contratos menores, tercer trimestre")
        self.assertEqual(rows[0]["url"], "https://sede.boimorto.es/sxc/es/informacion/tablon/2026/ANUNCIO_17.html")

    def test_detail_keeps_expediente_and_all_official_attachments(self):
        source = '''<div class="article"><contenido><p>EXP: 2026/E001/000008</p><p>Lista publicada.</p>
        <ul><li><a href="/sxc/export/sites/boimorto/recursos/downloads/Tablon/2026/a.pdf">bases.pdf</a></li></ul></contenido></div>'''
        result = parse_detail(source, "https://sede.boimorto.es/detail.html", {"titulo": "Lista"})
        self.assertEqual(result["expediente"], "2026/E001/000008")
        self.assertEqual(result["descripcion"], "EXP: 2026/E001/000008 Lista publicada. bases.pdf")
        self.assertEqual(result["adjuntos"][0]["url"], "https://sede.boimorto.es/sxc/export/sites/boimorto/recursos/downloads/Tablon/2026/a.pdf")

    def test_date_searches_cover_multiple_archive_pages(self):
        pages = {
            2025: '''<p class="avisoNoticia">2 resultados encontrados para la búsqueda desde la fecha</p>
              <div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2025/a.html">Medio Ambiente</a></h3><p class="fecha">02/02/2025</p><p>Calidad da auga</p></div>
              <div id="pagination"><nav><a href="/sxc/es/informacion/tablon/index.html?page=2">2</a></nav></div>''',
            2026: '''<p class="avisoNoticia">1 resultados encontrados para la búsqueda desde la fecha</p>
              <div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/b.html">Bando de Alcaldía</a></h3><p class="fecha">03/03/2026</p><p>Información vecinal</p></div>''',
        }
        page_two = '''<p class="avisoNoticia">Resultados encontrados para la búsqueda</p>
          <div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2025/c.html">Contratación</a></h3><p class="fecha">04/05/2025</p><p>Contratos menores</p></div>'''
        calls = []

        def fake_fetch(request):
            if request.data is not None:
                form = urllib.parse.parse_qs(request.data.decode())
                year = int(form["startDate"][0][-4:])
                calls.append(("archive", year))
                return pages[year]
            if "page=2" in request.full_url:
                calls.append(("page", request.full_url))
                return page_two
            calls.append(("detail", request.full_url))
            return '<div class="article"><p>Texto oficial</p></div>'

        adapter = BoimortoAyuntamientoAdapter("boimorto", {"request_delay_s": 0})
        result = adapter.read_anuncios(BOARD_URL, fetch=fake_fetch, years=[2025, 2026])
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual([x[1] for x in calls if x[0] == "archive"], [2025, 2026])
        self.assertEqual(len([x for x in calls if x[0] == "page"]), 1)
        self.assertIn("2025-02-02", [x.get("fecha_publicacion") for x in result.anuncios])
        self.assertIn("Bando de Alcaldía", [x["categoria"] for x in result.anuncios])

    def test_planning_inventory_yields_municipal_pgoms(self):
        html = '''<table><caption>PGOM</caption><tr><td><a href="/es/boimorto">Boimorto</a></td></tr>
        <tr><td><a href="/es/normativa-urban%C3%ADstica">Normativa Urbanística</a></td></tr>
        <tr><td><a href="/es/solo-urbano">Solo Urbano</a></td></tr></table>'''
        rows = parse_planning_inventory(html)
        self.assertEqual([r["titulo"] for r in rows], ["Boimorto", "Normativa Urbanística", "Solo Urbano"])
        self.assertTrue(all(r["id"].startswith("boimorto-pgom-") for r in rows))


if __name__ == "__main__":
    unittest.main()
