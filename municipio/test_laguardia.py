import unittest
from unittest.mock import patch

from municipio.adapters.laguardia import (
    BANDOS,
    BOARD,
    LaguardiaAyuntamientoAdapter,
    parse_bandos_page,
    read_bandos_archive,
)
from municipio.gestiona_board import BoardResult


class LaguardiaAdapterTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notices_and_absolute_links(self):
        html = '''<article class="uk-article">
          <h1 class="uk-article-title"><a href="/index.php/es/avisos/12-fiesta.html">Fiesta local</a></h1>
          <p class="uk-article-meta">Escrito <time datetime="2026-03-04">04 Marzo 2026</time></p>
          <p>Horario del acto cultural.</p><p><a href="/images/programa.pdf">Programa</a></p>
        </article>'''
        rows, offsets = parse_bandos_page(html, BANDOS)
        self.assertEqual(offsets, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Fiesta local")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.laguardiaparticipa.eus/images/programa.pdf")

    def test_archive_follows_every_published_page(self):
        first = '''<article class="uk-article"><h1><a href="/index.php/es/avisos/1-one.html">Uno</a></h1>
          <time datetime="2026-01-01">01 Enero 2026</time><p>Texto</p></article>
          <a href="/index.php/es/avisos.html?start=10">2</a>'''
        second = '''<article class="uk-article"><h1><a href="/index.php/es/avisos/2-two.html">Aviso de biblioteca</a></h1>
          <time datetime="2026-01-02">02 Enero 2026</time><p>Horario biblioteca.</p></article>'''
        visited = []

        def fetch(url):
            visited.append(url)
            return first if "start=" not in url else second

        result = read_bandos_archive(fetch)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Uno", "Aviso de biblioteca"])

    def test_combines_shared_gestiona_board_with_bandos(self):
        adapter = LaguardiaAyuntamientoAdapter("laguardia")
        gestiona = BoardResult(BOARD, [{"id": "shared-1", "titulo": "Edicto"}], 2, False)
        archive = BoardResult(BANDOS, [{"id": "laguardia-avisos-1", "titulo": "Aviso"}], 1, False)
        with patch("municipio.adapters.laguardia.read_board", return_value=gestiona) as read_gest, \
             patch("municipio.adapters.laguardia.read_bandos_archive", return_value=archive):
            result = adapter.read_anuncios(BOARD)
        read_gest.assert_called_once_with(BOARD, delay_s=0.4)
        self.assertEqual({row["id"] for row in result.anuncios}, {"shared-1", "laguardia-avisos-1"})
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
