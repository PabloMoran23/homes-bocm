import unittest

from municipio.adapters.obejo import (
    ARCHIVE_URLS,
    DOCUMENTS_URL,
    TABLON_URL,
    ObejoAyuntamientoAdapter,
    _iso_date,
    parse_archive_page,
    parse_document_section,
    parse_post,
    parse_projects,
)


class ObejoAdapterTests(unittest.TestCase):
    def test_archive_parser_keeps_non_urbanism_notices_and_follows_pagination(self):
        first = '''<div id="left-area"><article class="et_pb_post">
          <h2 class="entry-title"><a href="https://obejo.es/feria/">Feria local</a></h2>
          <p class="post-meta"><span class="published">16 Abr 2026</span></p>
        </article><a href="/ayuntamiento/tablon_de_anuncios/page/2/?et_blog">« Entradas más antiguas</a></div>'''
        second = '''<div id="left-area"><article class="et_pb_post">
          <h2 class="entry-title"><a href="https://obejo.es/empleo/">Convocatoria de empleo</a></h2>
          <p class="post-meta"><span class="published">7 Mar 2025</span></p>
        </article></div>'''
        rows, older = parse_archive_page(first, TABLON_URL, "Tablón de anuncios")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-16")
        self.assertEqual(older, "https://obejo.es/ayuntamiento/tablon_de_anuncios/page/2/?et_blog")
        second_rows, no_older = parse_archive_page(second, older, "Tablón de anuncios")
        self.assertEqual(second_rows[0]["titulo"], "Convocatoria de empleo")
        self.assertIsNone(no_older)

        detail = parse_post(
            '<article class="category-empleo"><h1 class="entry-title">Bolsa de empleo</h1>'
            '<p class="post-meta"><span class="published">Abr 16, 2026</span></p>'
            '<div class="entry-content">Bases municipales</div></article>',
            "https://obejo.es/bolsa/",
            "Tablón de anuncios",
        )
        self.assertEqual(detail["fecha_publicacion"], "2026-04-16")
        self.assertEqual(detail["categoria"], "empleo")
        self.assertEqual(_iso_date("BANDO de 21/septiembre/2020"), "2020-09-21")

    def test_live_reader_contract_unions_pages_and_official_documents(self):
        page2 = "https://obejo.es/ayuntamiento/tablon_de_anuncios/page/2/?et_blog"
        post1 = "https://obejo.es/feria/"
        post2 = "https://obejo.es/empleo/"
        pages = {
            TABLON_URL: f'''<div id="left-area"><article class="et_pb_post"><h2><a href="{post1}">Feria local</a></h2><time datetime="2026-04-16">16 Abr 2026</time></article><a href="{page2}">« Entradas más antiguas</a></div>''',
            page2: f'''<div id="left-area"><article class="et_pb_post"><h2><a href="{post2}">Convocatoria de empleo</a></h2><time datetime="2025-03-07">7 Mar 2025</time></article></div>''',
            post1: '<article><h1 class="entry-title">Feria local</h1><div class="entry-content">Actividad cultural abierta a todo el municipio.</div><time datetime="2026-04-16">16 Abr 2026</time></article>',
            post2: '<article><h1 class="entry-title">Convocatoria de empleo</h1><div class="entry-content">Bases y plazo de solicitudes.</div><time datetime="2025-03-07">7 Mar 2025</time></article>',
            ARCHIVE_URLS[1][1]: '<div class="entry-content"><p><a href="https://obejo.es/wp-content/uploads/2025/bando.pdf">Bando municipal</a></p></div>',
            ARCHIVE_URLS[2][1]: '<div class="entry-content"><p><a href="https://obejo.es/wp-content/uploads/2025/ayuda.pdf">Ayuda municipal</a></p></div>',
            DOCUMENTS_URL: '<div class="entry-content"><h2>Bandos</h2><p><a href="https://obejo.es/wp-content/uploads/2025/bando.pdf">Bando municipal</a></p><h2>Documentos económicos</h2><p><a href="https://obejo.es/wp-content/uploads/2025/otro.pdf">Otro</a></p></div>',
        }

        def fetch(url):
            return pages[url]

        adapter = ObejoAyuntamientoAdapter("obejo")
        result = adapter.read_anuncios(TABLON_URL, fetch=fetch)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Feria local", titles)  # non-urbanism notice is retained
        self.assertIn("Convocatoria de empleo", titles)
        self.assertIn("Bando municipal", titles)
        self.assertEqual(adapter.last_capture_report["archive_pages"], 2)
        self.assertEqual(len(adapter.last_capture_report["pages_visited"]), 7)
        bandos = parse_document_section(pages[DOCUMENTS_URL], DOCUMENTS_URL, "Bandos")
        self.assertEqual([row["titulo"] for row in bandos], ["Bando municipal"])

    def test_planning_inventory_groups_documents_without_inventing_dates(self):
        page = '''<div class="entry-content"><h2>Documentos urbanísticos</h2>
          <p><a href="/wp-content/uploads/2023/12/01.pdf">Innovación del PGOU OBEJO incorporación «Pozo de las Pilas» – 01 Planos</a></p>
          <p><a href="/wp-content/uploads/2023/12/02.pdf">Innovación del PGOU OBEJO incorporación «Pozo de las Pilas» – 02 Estudio ambiental</a></p>
          <p><a href="/wp-content/uploads/2022/05/memoria.pdf">Memoria diligenciada. MODIFICACIÓN DE PLANEAMIENTO REGULARIZACIÓN DE LA SITUACIÓN URBANÍSTICA</a></p>
          <p><a href="/wp-content/uploads/2022/05/planos.pdf">Planos diligenciados firmado.</a></p>
          <h3>Solicitudes de urbanismo y obra</h3><p><a href="/wp-content/uploads/2026/05/solicitud.pdf">Solicitud Licencia Obra Mayor</a></p></div>'''
        projects = parse_projects(page)
        self.assertEqual(len(projects), 2)
        self.assertEqual(sorted(len(project["documentos"]) for project in projects), [2, 2])
        self.assertTrue(all(project["fecha_publicacion"] is None for project in projects))
        self.assertTrue(all(project["tipo"] == "planeamiento_urbanistico" for project in projects))


if __name__ == "__main__":
    unittest.main()
