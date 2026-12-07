import unittest
from unittest.mock import patch

from municipio.adapters.viznar import ViznarAyuntamientoAdapter, parse_notice_detail, parse_notice_listing, parse_planning_inventory


class ViznarParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_date_and_pdf(self):
        listing = '''<div class="SagaListado"><div class="cabecera"><h2 class="titulo">ANUNCIOS</h2></div>
        <ul><li class="elementoListado"><div class="contenido_elemento"><h3 class="titulo_elemento"><a href="/participacion/anuncios/fiestas/">Fiestas de San Blas</a></h3><span>lunes 12 de enero 2026</span></div></li></ul></div>'''
        cards, next_url = parse_notice_listing(listing, "https://viznar.es/participacion/anuncios/")
        self.assertIsNone(next_url)
        row = parse_notice_detail('''<div id="contenido"><h1>Fiestas de San Blas</h1><p>lunes 12 de enero 2026</p><a href="/doc/fiestas.pdf">Descargar en PDF</a></div>''', cards[0]["url"], cards[0])
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["fecha_publicacion"], "2026-01-12")
        self.assertEqual(row["adjuntos"], ["https://viznar.es/doc/fiestas.pdf"])

    def test_follows_explicit_pagination(self):
        first, next_url = parse_notice_listing('''<div class="SagaListado"><div class="cabecera"><h2 class="titulo">ANUNCIOS</h2></div><ul><li class="elementoListado"><h3 class="titulo_elemento"><a href="/uno">Aviso 1</a></h3></li></ul><nav class="paginacion"><a rel="next" href="?page=2">Siguiente</a></nav></div>''', "https://viznar.es/participacion/anuncios/")
        second, next_next = parse_notice_listing('''<div class="SagaListado"><div class="cabecera"><h2 class="titulo">ANUNCIOS</h2></div><ul><li class="elementoListado"><h3 class="titulo_elemento"><a href="/dos">Aviso 2</a></h3></li></ul></div>''', next_url)
        self.assertEqual(next_url, "https://viznar.es/participacion/anuncios/?page=2")
        self.assertEqual([x["titulo"] for x in first + second], ["Aviso 1", "Aviso 2"])
        self.assertIsNone(next_next)

    def test_reader_visits_all_linked_pages(self):
        first_url = "https://viznar.es/participacion/anuncios/"
        second_url = first_url + "?page=2"
        listing = lambda title, href, more="": f'''<div class="SagaListado"><div class="cabecera"><h2 class="titulo">ANUNCIOS</h2></div><ul><li class="elementoListado"><div class="contenido_elemento"><a href="{href}">Ir al detalle</a><h3 class="titulo_elemento">{title}</h3></div></li></ul>{more}</div>'''
        pages = {
            first_url: listing("Aviso uno", "/uno", '<a rel="next" href="?page=2">Siguiente</a>'),
            second_url: listing("Aviso dos", "/dos"),
            "https://viznar.es/uno": '<div class="formatter ContenidoSAGA"><h1>Aviso uno</h1><div class="metaFormatter"><div class="fecha">1 enero 2026</div></div></div>',
            "https://viznar.es/dos": '<div class="formatter ContenidoSAGA"><h1>Aviso dos</h1><div class="metaFormatter"><div class="fecha">2 enero 2026</div></div></div>',
        }

        class FakeResponse:
            def __init__(self, url):
                self.url = url
                self.text = pages[url]

            def raise_for_status(self):
                return None

        class FakeSession:
            headers = {}

            def get(self, url, timeout):
                return FakeResponse(url)

        adapter = ViznarAyuntamientoAdapter("viznar", config={
            "announcements_url": first_url,
        })
        adapter.session = FakeSession()
        result = adapter.read_anuncios("")
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso uno", "Aviso dos"])
        self.assertFalse(result.truncated)

    def test_planning_inventory_uses_stable_official_links(self):
        rows = parse_planning_inventory('''<a href="/docs/pgou-memoria.pdf">PLAN GENERAL DE ORDENACIÓN URBANÍSTICA DE VÍZNAR Memoria</a>''', "https://viznar.es/ayuntamiento/plan-de-ordenacion-urbana/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "18189")
        self.assertEqual(rows[0]["url"], "https://viznar.es/docs/pgou-memoria.pdf")


if __name__ == "__main__":
    unittest.main()
