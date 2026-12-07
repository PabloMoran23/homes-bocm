import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.la_victoria import parse_bandos_index, parse_board_page, read_public_board


class Response:
    def __init__(self, url, text="", payload=None):
        self.url = url
        self.text = text
        self.payload = payload
        self.headers = {}

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


class LaVictoriaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_documented_metadata(self):
        html = '''<article class="bulletin" data-category="Cultura" data-procedure="Ayudas culturales"
          data-file="2026/18" data-date="04/12/2026" data-description="Convocatoria de apoyo.">
          <a href="/victoria/tablon-de-edictos/edicto/7001">Ayudas culturales 2026</a>
          <a href="/documentos/bases.pdf">Bases</a></article>'''
        rows, next_page = parse_board_page(html, "https://sede.eprinsa.es/victoria/tablon-de-edictos")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Cultura")
        self.assertEqual(row["procedimiento"], "Ayudas culturales")
        self.assertEqual(row["expediente"], "2026/18")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["url"], "https://sede.eprinsa.es/victoria/tablon-de-edictos/edicto/7001")
        self.assertEqual(row["adjuntos"][0]["url"], "https://sede.eprinsa.es/documentos/bases.pdf")
        self.assertTrue(row["id"].startswith("la-victoria-"))

    def test_explicit_bandos_list_records_documented_date_and_attachment(self):
        html = '''<div class="et_pb_row"><h2>BANDOS</h2></div>
          <div class="et_pb_row"><a href="#2025">2025</a>
          <a href="/wp-content/uploads/bando.pdf">BANDO RECOGIDA DE ENSERES 11/05/2026</a></div>'''
        rows = parse_bandos_index(html, "https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-documentos/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-11")
        self.assertEqual(rows[0]["categoria"], ["Bandos"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://lavictoria.es/wp-content/uploads/bando.pdf")

    def test_reads_all_pages_and_deduplicates_across_current_and_archive(self):
        base = "https://sede.eprinsa.es/victoria/tablon-de-edictos"
        first = '''<article class="et_pb_post type-post category-tablon post-10"><h2><a href="https://lavictoria.es/aviso-general/">Aviso general</a></h2></article>
          <a rel="next" href="/ayuntamiento/ayuntamiento-tablon-ayuntamiento-tablon/page/2/">Siguiente</a>'''
        second = '''<article class="et_pb_post type-post category-tablon post-11"><h2><a href="https://lavictoria.es/tasa-municipal/">Tasa municipal</a></h2></article>
          <article class="et_pb_post type-post category-tablon post-10"><h2><a href="https://lavictoria.es/aviso-general/">Aviso general</a></h2></article>'''
        calls = []

        def fake_get(url, **kwargs):
            calls.append(url)
            query = parse_qs(urlparse(url).query)
            if url.startswith("https://lavictoria.es/wp-json/wp/v2/categories"):
                return Response(url, payload=[{"id": 117, "slug": "tablon"}])
            if url.startswith("https://lavictoria.es/wp-json/wp/v2/posts?"):
                page = query.get("page", ["1"])[0]
                if page == "1":
                    return Response(url, payload=[{
                        "id": 10, "link": "https://lavictoria.es/aviso-general/",
                        "title": {"rendered": "Aviso general"}, "date": "2026-12-01T10:00:00",
                        "content": {"rendered": "<p>Aviso de actividad cultural.</p>"},
                        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "Cultura", "slug": "cultura"}] ]},
                    }])
                if page == "2":
                    return Response(url, payload=[{
                        "id": 11, "link": "https://lavictoria.es/tasa-municipal/",
                        "title": {"rendered": "Tasa municipal"}, "date": "2026-11-30T10:00:00",
                        "content": {"rendered": "<p>Exposición pública de tasa.</p><a href='/wp-content/tasa.pdf'>Tasa</a>"},
                        "_embedded": {"wp:term": [[{"taxonomy": "category", "name": "Hacienda", "slug": "hacienda"}] ]},
                    }])
                return Response(url, payload=[])
            if url == "https://lavictoria.es/ayuntamiento/ayuntamiento-tablon-ayuntamiento-documentos/":
                return Response(url, '''<div class="et_pb_row"><h2>BANDOS</h2></div>
                  <div class="et_pb_row"><a href="https://lavictoria.es/tasa-municipal/">BANDO TASA 2026</a></div>''')
            return Response(url, "<html><body><main id='ember-app'></main></body></html>")

        result = read_public_board(base, get=fake_get)
        self.assertEqual(len(calls), 7)
        self.assertEqual(result.clicks, 2)
        self.assertTrue(result.truncated)  # Eprinsa current and expired lists are JS-only.
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"wp-post-10", "wp-post-11"})
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertEqual(by_title["Tasa municipal"]["categoria"], ["Hacienda"])
        self.assertEqual(by_title["Tasa municipal"]["fecha_publicacion"], "2026-11-30")
        self.assertEqual(by_title["Tasa municipal"]["adjuntos"][0]["url"], "https://lavictoria.es/wp-content/tasa.pdf")


if __name__ == "__main__":
    unittest.main()
