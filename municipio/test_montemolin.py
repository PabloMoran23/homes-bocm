import unittest

from municipio.adapters.montemolin import (
    BOARD,
    MontemolinAyuntamientoAdapter,
    parse_detail,
    parse_listing,
)


class MontemolinNoticeTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notices_and_explicit_dates(self):
        page = '''
        <a href="ver.php?pag=41">09-10-2026 . EXPOSICIÓN CENSO ELECTORAL</a>
        <a href="ver.php?pag=42">18-09-2026 . PLAN DE EMPLEO PROVINCIAL</a>
        <a href="/tablon.php?ini=0">1</a>
        <a href="/tablon.php?ini=10">2</a>
        <a href="/tablon.php?ini=10&amp;pag=2">Última [Pág 2]</a>
        '''
        rows, offsets, last = parse_listing(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["titulo"], "PLAN DE EMPLEO PROVINCIAL")
        self.assertEqual(rows[1]["fecha_publicacion"], "2026-09-18")
        self.assertEqual(offsets, [0, 10])
        self.assertEqual(last, 10)

    def test_detail_preserves_publication_text_and_attachments(self):
        notice = {
            "documento_id": "41",
            "titulo": "Bando de fiestas",
            "fecha_publicacion": "2026-09-18",
            "url": "https://montemolin.es/ver.php?pag=41",
            "url_tablero": BOARD,
        }
        page = '''<div>Contenido Principal. Para mostrar el contenido: Noticias, Anuncios, Eventosm etc. Ver
        Bando de fiestas Viernes 18 septiembre 2026 Se comunica horario y recorrido.
        <a href="/repositorio/bando.pdf">Descargar documento</a></div>
        <div>Pie de Página de la Entidad</div>'''
        row = parse_detail(page, notice)
        self.assertIn("Se comunica horario y recorrido", row["descripcion"])
        self.assertEqual(row["adjuntos"], [{"titulo": "Descargar documento", "url": "https://montemolin.es/repositorio/bando.pdf"}])
        self.assertNotIn("fecha_fin", row)

    def test_reader_visits_pagination_and_detail_for_each_notice(self):
        first = '''<a href="ver.php?pag=41">09-10-2026 . EXPOSICIÓN CENSO ELECTORAL</a>
        <a href="/tablon.php?ini=0">1</a><a href="/tablon.php?ini=10">2</a>
        <a href="/tablon.php?ini=10&amp;pag=2">Última [Pág 2]</a>'''
        second = '''<a href="ver.php?pag=40">18-09-2026 . PLAN DE EMPLEO PROVINCIAL</a>
        <a href="/tablon.php?ini=0">1</a><a href="/tablon.php?ini=10">2</a>
        <a href="/tablon.php?ini=10&amp;pag=2">Última [Pág 2]</a>'''
        detail = '''<div>Contenido Principal. Para mostrar el contenido: Noticias, Anuncios, Eventosm etc. Ver
        Anuncio Viernes 18 septiembre 2026 Descripción oficial.<a href="/repositorio/doc.pdf">PDF</a></div>'''
        responses = {
            BOARD: first,
            "https://montemolin.es/tablon.php?ini=10": second,
            "https://montemolin.es/ver.php?pag=41": detail,
            "https://montemolin.es/ver.php?pag=40": detail,
        }
        adapter = MontemolinAyuntamientoAdapter("montemolin")
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return responses[url]

        adapter._fetch = fake_fetch
        result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any("PLAN DE EMPLEO PROVINCIAL" in r["titulo"] for r in result.anuncios))
        self.assertIn("https://montemolin.es/tablon.php?ini=10", visited)


if __name__ == "__main__":
    unittest.main()
