import unittest

from municipio.adapters.irurtzun import (
    ANIMSA,
    IrurtzunAyuntamientoAdapter,
    _archive_rows,
    parse_animsa_archive,
    parse_sedipualba_detail,
)


class _Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        return _Response(self.pages[url])


class IrurtzunAdapterTests(unittest.TestCase):
    def test_sedipualba_all_categories_and_explicit_dates(self):
        html = '''<table class="tabla gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td>04/11/2026 - 20/11/2026</td><td><a href="anuncio.aspx?id=123">Bando de la fiesta local</a></td></tr></table>'''
        rows = _archive_rows(__import__("bs4").BeautifulSoup(html, "html.parser"), "Bando")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-11-20")
        self.assertEqual(rows[0]["categoria"], "Bando")
        detail = '''<div id="contenido"><h2>Bando de la fiesta local</h2><p>Horario de actos municipales.</p>
        <a href="documento.aspx?id=77&amp;modo=guardar">Bando PDF</a></div>'''
        result = parse_sedipualba_detail(detail, rows[0])
        self.assertIn("Horario de actos municipales", result["descripcion"])
        self.assertEqual(result["adjuntos"][0]["url"], "https://sedeelectronica.irurtzun.eus/tablondeanuncios/documento.aspx?id=77&modo=guardar")

    def test_animsa_pagination_keeps_non_urbanism_notice(self):
        page1 = '''<div class="col-xs-12"><h3><a href="/anuncios/urbanismo/">Plan municipal</a></h3>
        <a href="/anuncios-type/acuerdos/">Acuerdos municipales</a> 21-06-2026</div>
        <a href="https://irurtzun.animsa.es/anuncios/page/2/">Siguiente</a>'''
        page2 = '''<div class="col-xs-12"><h3><a href="/anuncios/bando-verano/">Bando de fiestas de verano</a></h3>
        <a href="/anuncios-type/bandos/">Bando</a> 03-07-2026</div>'''
        rows1, next_pages = parse_animsa_archive(page1, ANIMSA)
        rows2, next_pages2 = parse_animsa_archive(page2, next_pages[0])
        self.assertEqual(next_pages, ["https://irurtzun.animsa.es/anuncios/page/2/"])
        self.assertEqual(next_pages2, [])
        self.assertEqual(rows1[0]["fecha_publicacion"], "2026-06-21")
        self.assertEqual(rows2[0]["titulo"], "Bando de fiestas de verano")
        self.assertEqual(rows2[0]["categoria"], "Bando")

        detail1 = "<main><h1>Plan municipal</h1><p>Aprobación municipal</p></main>"
        detail2 = "<main><h1>Bando de fiestas de verano</h1><p>Horario de actos municipales.</p></main>"
        adapter = IrurtzunAyuntamientoAdapter("irurtzun")
        adapter.session = _Session({
            ANIMSA: page1, next_pages[0]: page2,
            "https://irurtzun.animsa.es/anuncios/urbanismo/": detail1,
            "https://irurtzun.animsa.es/anuncios/bando-verano/": detail2,
        })
        adapter._get = lambda url, _evidence: adapter.session.get(url, timeout=1).text
        result = adapter._animsa()
        self.assertEqual(len(result), 2)
        self.assertEqual(adapter.session.visited[:2], [ANIMSA, next_pages[0]])
        self.assertTrue(any("Bando" in row["titulo"] for row in result))


if __name__ == "__main__":
    unittest.main()
