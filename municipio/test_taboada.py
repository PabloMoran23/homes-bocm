"""Deterministic tests for the Taboada notice board reader."""
import io
import unittest
from unittest.mock import patch

from municipio.adapters.taboada import TaboadaAyuntamientoAdapter, parse_notice_page


def page(title, href, date, next_link=""):
    return f'''<!doctype html><html><body>
      <article class="publication-item"><h3><a href="{href}">{title}</a></h3>
      <span class="date">{date}</span><p>Texto oficial do anuncio.</p>
      <a href="{href}.pdf">Bases e documentación</a></article>{next_link}
    </body></html>'''


class _Response(io.BytesIO):
    def __init__(self, body, url):
        super().__init__(body.encode())
        self.headers = type("Headers", (), {"get_content_charset": lambda self: "utf-8"})()
        self._url = url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def geturl(self):
        return self._url


class TaboadaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = page("Aprobación inicial do regulamento de honras e distincións", "/anuncios/regulamento-1", "13/07/2026")
        rows, next_url, more = parse_notice_page(html, "https://taboada.sedelectronica.gal/")
        self.assertEqual(len(rows), 1)
        self.assertIn("regulamento", rows[0]["titulo"].lower())
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-07-13")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://taboada.sedelectronica.gal/anuncios/regulamento-1.pdf")
        self.assertIsNone(next_url)
        self.assertFalse(more)

    def test_follows_all_linked_pages_and_deduplicates(self):
        first_url = "https://taboada.sedelectronica.gal/"
        next_url = "https://taboada.sedelectronica.gal/info.1"
        first = page("Bases dunha convocatoria", "/anuncios/emprego", "02/06/2026", f'<a rel="next" href="{next_url}">Máis publicacións</a>')
        second = page("Aprobación do orzamento municipal", "/anuncios/orzamento", "2026-06-03")
        with patch("municipio.adapters.taboada.BANDOS_URL", first_url), patch("municipio.adapters.taboada.urlopen", side_effect=[_Response(first, first_url), _Response(second, next_url)]) as fetch:
            result = TaboadaAyuntamientoAdapter("taboada").read_anuncios(first_url)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bases dunha convocatoria", "Aprobación do orzamento municipal"})
        self.assertEqual({row["fecha_publicacion"] for row in result.anuncios}, {"2026-06-02", "2026-06-03"})


if __name__ == "__main__":
    unittest.main()
