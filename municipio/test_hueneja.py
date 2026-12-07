import unittest
from unittest.mock import Mock, patch

from municipio.adapters.hueneja import HuenejaAyuntamientoAdapter, parse_site_page


class HuenejaTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_date_and_absolute_url(self):
        page = '''<ul class="listado"><li><div class="contenido_elemento"><a class="enlace_elemento" href="/participacion/anuncios/jurado/">Ir al detalle</a><div class="fecha_elemento">2 noviembre 2026</div><h3 class="titulo_elemento">Listado provisional jurado 2027-2028</h3></div></li></ul>'''
        rows, next_page = parse_site_page(page, "https://hueneja.es/participacion/anuncios/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertIn("jurado", rows[0]["url"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-02")
        self.assertEqual(rows[0]["titulo"], "Listado provisional jurado 2027-2028")

    def test_pagination_collects_all_site_pages(self):
        first = '''<ul class="listado"><li><a class="enlace_elemento" href="/participacion/anuncios/primero/">Ir al detalle</a><h3 class="titulo_elemento">Primer bando</h3></li></ul><a class="next" href="?page=2">Siguiente</a>'''
        second = '''<ul class="listado"><li><a class="enlace_elemento" href="/participacion/anuncios/empleo/">Ir al detalle</a><h3 class="titulo_elemento">Oferta de empleo</h3></li></ul>'''
        a = HuenejaAyuntamientoAdapter("hueneja")
        session = Mock()
        session.get.side_effect = [Mock(text=first, url="https://hueneja.es/participacion/anuncios/", raise_for_status=lambda: None), Mock(text=second,url="https://hueneja.es/participacion/anuncios/?page=2",raise_for_status=lambda: None)]
        with patch("municipio.adapters.hueneja.read_board", return_value=Mock(anuncios=[], clicks=2, truncated=False)), patch("municipio.adapters.hueneja.requests.Session", return_value=session):
            result = a.read_anuncios("https://hueneja.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 4)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
