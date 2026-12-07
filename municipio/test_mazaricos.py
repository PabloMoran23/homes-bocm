import unittest

from municipio.adapters.mazaricos import MazaricosAyuntamientoAdapter, parse_detail, parse_listing


class MazaricosParserTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_archive_page(self):
        page = """
        <div class="noticia"><h3><a href="/sxc/es/informacion/tablon/2026/notice.html">SECRETARÍA</a></h3>
        <p class="fecha">11/02/2026</p><p>Labores de xestión de biomasa</p></div>
        <ul class="pagination"><li><a href="/sxc/es/informacion/tablon/index.html?page=2">2</a></li></ul>
        """
        rows, pages = parse_listing(page, "https://sede.mazaricos.gal/sxc/es/informacion/tablon/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "SECRETARÍA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-11")
        self.assertIn("biomasa", rows[0]["titulo"])
        self.assertEqual(pages, ["https://sede.mazaricos.gal/sxc/es/informacion/tablon/index.html?page=2"])

    def test_listing_page_two_parses_archived_notice(self):
        page = """
        <div class="noticia"><h3><a href="Noticia_Licitaciones_001.html">Licitaciones</a></h3>
        <p class="fecha">03/01/2014</p><p>Licitación del Contrato del Servicio de Ayuda a Domicilio.</p></div>
        """
        rows, pages = parse_listing(page, "https://sede.mazaricos.gal/sxc/es/informacion/tablon/index.html?page=2")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Licitaciones")
        self.assertEqual(rows[0]["fecha_publicacion"], "2014-01-03")
        self.assertEqual(pages, [])

    def test_detail_preserves_expediente_and_all_public_attachments(self):
        base = {
            "id": "mazaricos-test", "url": "https://sede.mazaricos.gal/sxc/es/informacion/tablon/2026/notice.html",
            "titulo": "PLAN ESTRATÉXICO SUBVENCIÓNS REFUNDIDO", "categoria": "INTERVENCIÓN",
            "fecha_publicacion": "2026-11-25",
        }
        detail = """
        <div class="col-md-9"><div class="col-md-9"><div class="row"><div><h2>INTERVENCIÓN</h2><div>25/11/2026</div></div></div>
        <p class="top40">PLAN ESTRATÉXICO SUBVENCIÓNS REFUNDIDO</p><div class="article"><contenido><p>EXP: 2025/A001/000001</p></contenido>
        <ul><li><a href="/files/plan.pdf" title="Plan aprobado">Plan aprobado</a></li></ul></div></div></div>
        """
        row = parse_detail(detail, base["url"], base)
        self.assertEqual(row["expediente"], "2025/A001/000001")
        self.assertEqual(row["fecha_publicacion"], "2026-11-25")
        self.assertEqual(row["adjuntos"], [{"titulo": "Plan aprobado", "url": "https://sede.mazaricos.gal/files/plan.pdf"}])

    def test_missing_date_stays_empty(self):
        rows, _ = parse_listing(
            '<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/x.html">Aviso</a></h3><p>Sin fecha publicada</p></div>',
            "https://sede.mazaricos.gal/sxc/es/informacion/tablon/",
        )
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_reader_visits_second_page_and_keeps_non_urbanism_item(self):
        root = "https://sede.mazaricos.gal/sxc/es/informacion/tablon/"
        p2 = root + "index.html?page=2"
        detail1 = root + "notice1.html"
        detail2 = root + "notice2.html"
        page1 = f'<div class="noticia"><h3><a href="{detail1}">SECRETARÍA</a></h3><p class="fecha">11/02/2026</p><p>Biomasa</p></div><div class="pagination"><a href="{p2}">2</a></div>'
        page2 = f'<div class="noticia"><h3><a href="{detail2}">Personal</a></h3><p class="fecha">03/07/2015</p><p>Proceso selectivo</p></div>'

        class FakeResponse:
            def __init__(self, url, text):
                self.url, self.text = url, text
            def raise_for_status(self):
                pass

        responses = {
            root: page1, p2: page2,
            detail1: '<div class="col-md-9"><div class="col-md-9"><h2>SECRETARÍA</h2><div>11/02/2026</div><p class="top40">Biomasa</p><div class="article"><p>EXP: 2026/X/7</p></div></div></div>',
            detail2: '<div class="col-md-9"><div class="col-md-9"><h2>Personal</h2><div>03/07/2015</div><p class="top40">Proceso selectivo</p><div class="article"></div></div></div>',
        }
        class FakeSession:
            def __init__(self):
                self.headers = {}
                self.visited = []
            def get(self, url, timeout):
                self.visited.append(url)
                return FakeResponse(url, responses[url])

        adapter = MazaricosAyuntamientoAdapter("mazaricos")
        fake_session = FakeSession()
        adapter.session = fake_session
        result = adapter.read_anuncios(root)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn(p2, fake_session.visited)
        self.assertEqual(result.anuncios[1]["categoria"], "Personal")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2015-07-03")


if __name__ == "__main__":
    unittest.main()
