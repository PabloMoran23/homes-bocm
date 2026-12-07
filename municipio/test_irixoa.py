import unittest

from municipio.adapters.irixoa import collect_listings, dedupe_listings, parse_detail, parse_listing


class IrixoaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_captured_with_source_date(self):
        html = '''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/notice_1.html">EMPLEO</a></h3>
        <p class="fecha">07/10/2026</p><p>Propuesta de contratación de peón forestal</p></div>'''
        rows = parse_listing(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "EMPLEO")
        self.assertEqual(rows[0]["titulo"], "Propuesta de contratación de peón forestal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-07")
        self.assertEqual(rows[0]["url"], "https://sede.irixoa.es/sxc/es/informacion/tablon/2026/notice_1.html")
        self.assertTrue(rows[0]["id"].startswith("sxc-irixoa-"))

    def test_detail_keeps_expediente_description_and_attachment(self):
        row = {"titulo": "Aviso", "fecha_publicacion": "2026-10-07"}
        html = '''<div class="fondoContendor"><div class="article"><contenido>
        <p>EXP: 2026/E001/12</p><p>Aviso</p><p>Información del proceso.</p>
        </contenido><div class="listado-pag"><a title="Bases proceso" href="/sxc/export/sites/irixoa/recursos/downloads/Tablon/2026/a.pdf">Bases</a></div></div></div>'''
        result = parse_detail(html, row, "https://sede.irixoa.es/sxc/es/informacion/tablon/2026/a.html")
        self.assertEqual(result["expediente"], "2026/E001/12")
        self.assertIn("Información del proceso.", result["descripcion"])
        self.assertEqual(result["adjuntos"][0]["titulo"], "Bases proceso")
        self.assertEqual(result["procedimiento"], None)

    def test_all_archive_pages_are_visited_and_deduplicated(self):
        first_url = "https://sede.irixoa.es/sxc/es/informacion/tablon/index.html"
        first = '''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/a.html">CULTURA</a></h3>
        <p class="fecha">05/11/2026</p><p>Concurso municipal</p></div>
        <a href="?page=2">2</a>'''
        second = '''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/b.html">EMPLEO</a></h3>
        <p class="fecha">22/10/2026</p><p>Selección de personal</p></div>'''
        visited = []

        def fetch(url):
            visited.append(url)
            return second

        rows, clicks, truncated = collect_listings(first, first_url, fetch)
        self.assertEqual(len(rows), 2)
        self.assertEqual(clicks, 1)
        self.assertEqual(visited, ["https://sede.irixoa.es/sxc/es/informacion/tablon/index.html?page=2"])
        self.assertFalse(truncated)

    def test_failed_archive_page_marks_partial_coverage(self):
        first_url = "https://sede.irixoa.es/sxc/es/informacion/tablon/index.html"
        first = '<a href="?page=2">2</a>'

        def fail(_url):
            raise OSError("temporary failure")

        rows, clicks, truncated = collect_listings(first, first_url, fail)
        self.assertEqual(rows, [])
        self.assertEqual(clicks, 1)
        self.assertTrue(truncated)

    def test_localized_archives_are_unioned_without_duplicate_notices(self):
        spanish_only = {"id": "sxc-irixoa-a", "titulo": "Aviso A"}
        shared_es = {"id": "sxc-irixoa-b", "titulo": "Aviso B"}
        shared_gl = {"id": "sxc-irixoa-b", "titulo": "Aviso B traducido"}
        galician_only = {"id": "sxc-irixoa-c", "titulo": "Aviso C"}
        rows = dedupe_listings([spanish_only, shared_es], [shared_gl, galician_only])
        self.assertEqual([row["id"] for row in rows], ["sxc-irixoa-a", "sxc-irixoa-b", "sxc-irixoa-c"])
        self.assertEqual(rows[1]["titulo"], "Aviso B")


if __name__ == "__main__":
    unittest.main()
