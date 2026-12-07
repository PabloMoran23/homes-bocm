import unittest
from datetime import date

from municipio.adapters.carnota import BOARD_URL, MUNICIPAL_BOARD_URL, CarnotaAyuntamientoAdapter


class _Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class _FixtureSession:
    def __init__(self):
        self.get_urls = []
        self.post_calls = []

    @staticmethod
    def _listing(category, notice_date, title, href, pages=""):
        return f'''<html><div class="noticia"><h3><a href="{href}">{category}</a></h3>
            <p class="fecha">{notice_date}</p><p>{title}</p></div>
            <div id="pagination">{pages}</div></html>'''

    def get(self, url, **kwargs):
        self.get_urls.append(url)
        if url == BOARD_URL:
            return _Response(self._listing(
                "Alcaldía", "05/02/2025", "Bases para contratar personal municipal",
                "/sxc/es/informacion/tablon/2025/ANUNCIO_1.html",
                '<a href="/sxc/es/informacion/tablon/index.html?page=2">2</a>',
            ))
        if url.endswith("page=2"):
            return _Response(self._listing(
                "Pleno", "06/02/2025", "Convocatoria de sesión plenaria",
                "/sxc/es/informacion/tablon/2025/ANUNCIO_2.html",
            ))
        if "/ANUNCIO_" in url:
            number = "1" if "ANUNCIO_1" in url else "2"
            title = "Bases para contratar personal municipal" if number == "1" else "Convocatoria de sesión plenaria"
            return _Response(f'''<html><h2>Alcaldía</h2><p class="top40">{title}</p>
                <div class="article"><contenido><p>EXP: 2025/ABC/{number}</p>
                <p>Texto oficial del anuncio.</p></contenido></div></html>''')
        if url == MUNICIPAL_BOARD_URL:
            return _Response('''<html><a href="https://www.carnota.gal/anuncios/aviso-de-obras/">Aviso de obras</a></html>''')
        if url == "https://www.carnota.gal/anuncios/aviso-de-obras/":
            return _Response('''<html><article><h1>Aviso de obras</h1><time datetime="2025-03-01T10:00:00+00:00"></time>
                <p>Descripción de obras municipales</p></article></html>''')
        raise AssertionError(f"Unexpected URL: {url}")

    def post(self, url, **kwargs):
        self.post_calls.append((url, kwargs["data"]))
        return _Response('<html><p class="avisoNoticia">0 resultados encontrados para la búsqueda</p></html>')


class CarnotaAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notices_and_follows_board_pagination(self):
        session = _FixtureSession()
        result = CarnotaAyuntamientoAdapter().read_anuncios(session=session, today=date(2025, 3, 10))

        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Bases para contratar personal municipal", titles)
        self.assertIn("Convocatoria de sesión plenaria", titles)
        self.assertIn("Aviso de obras", titles)
        self.assertIn("https://sede.carnota.gal/sxc/es/informacion/tablon/index.html?page=2", session.get_urls)
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertTrue(all(row["id"].startswith("carnota-") for row in result.anuncios))

    def test_sede_metadata_uses_source_date_and_category(self):
        fixture = _FixtureSession._listing(
            "Alcaldía", "07/11/2024", "Aprobación de ayudas municipales",
            "/sxc/es/informacion/tablon/2024/AYUDAS.html",
        )
        from municipio.adapters.carnota import parse_sede_listing

        rows, pages, total, capped = parse_sede_listing(fixture, BOARD_URL)
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-11-07")
        self.assertEqual(rows[0]["categoria"], "Alcaldía")
        self.assertEqual(pages, [])
        self.assertIsNone(total)
        self.assertFalse(capped)


if __name__ == "__main__":
    unittest.main()
