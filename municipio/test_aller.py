import unittest

from municipio.adapters.aller import BOARD, AllerAyuntamientoAdapter


def page(title, doc_id, category="EDICTOS DEL AYUNTAMIENTO DE ALLER - Otros anuncios", next_link=""):
    return f'''<html><h2>{category}</h2><table class="listaPublicaciones" summary="Lista municipal"><tbody>
    <tr><td class="listaPublicacionesDescripcion">{title}</td><td>04/11/2026</td><td>22/12/2026</td>
    <td><a href="/informacionpublica/infopublica_ver.action?id={doc_id}">Mostrar</a></td></tr>
    </tbody></table>{next_link}</html>'''


class AllerParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_original_category(self):
        html = page("BANDO DE PADRÓN FISCAL", "991", "EDICTOS DEL AYUNTAMIENTO DE ALLER - Otros anuncios")
        rows = AllerAyuntamientoAdapter.parse_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO DE PADRÓN FISCAL")
        self.assertEqual(rows[0]["categoria"], "EDICTOS DEL AYUNTAMIENTO DE ALLER - Otros anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_all_municipal_categories_are_included_and_other_bodies_excluded(self):
        municipal = page("Acta de pleno", "992", "EDICTOS DEL AYUNTAMIENTO DE ALLER - Convocatorias de órganos colegiados y actas municipales")
        other = page("Edicto autonómico", "993", "Edictos administración autonómica")
        self.assertEqual([x["titulo"] for x in AllerAyuntamientoAdapter.parse_page(municipal + other)], ["Acta de pleno"])

    def test_pagination_visits_every_page_and_deduplicates(self):
        first = page("Primero", "1", next_link='<a rel="next" href="?page=2">Siguiente</a>')
        second = page("Segundo", "2")
        adapter = AllerAyuntamientoAdapter("aller")
        pages = {BOARD: first, "https://ayuntamientodealler.sede.e-ayuntamiento.es/informacionpublica/infopublica.action?page=2": second}
        visited = []

        class Response:
            def __init__(self, url): self.url = url; self.headers = type("H", (), {"get_content_charset": lambda self: "utf-8"})()
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return self.url
            def read(self, n): return pages[self.url].encode()

        class Opener:
            def open(self, request, timeout):
                visited.append(request.full_url)
                if request.full_url in pages:
                    return Response(request.full_url)
                return Response(request.full_url)

        # Detail endpoints return the publication metadata page too.
        original = Opener.open
        def open_with_details(self, request, timeout):
            if "infopublica_ver.action" in request.full_url:
                class DetailResponse(Response):
                    def read(self, n): return b'<html><div>Detalle Publicaci\xc3\xb3n</div></html>'
                visited.append(request.full_url)
                return DetailResponse(request.full_url)
            return original(self, request, timeout)
        Opener.open = open_with_details

        # Patch opener construction so the parser exercises its real paging loop.
        import unittest.mock
        with unittest.mock.patch("municipio.adapters.aller.build_opener", return_value=Opener()):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(sum("infopublica_ver.action" not in url for url in visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Primero", "Segundo"})


if __name__ == "__main__":
    unittest.main()
