import unittest
from unittest.mock import patch

from municipio.adapters.galvez import GalvezAyuntamientoAdapter, enrich_notice, parse_municipal_page
from municipio.gestiona_board import BoardResult


class GalvezParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = '''<h1>Tablón</h1><article><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios/789-lista-de-mesas-electorales">Lista de mesas electorales</a><p>09 Octubre 2026</p></article>'''
        rows, _ = parse_municipal_page(html, "https://ayto-galvez.es/ayuntamiento/tabl%C3%B3n-de-anuncios")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Lista de mesas electorales")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-09")

    def test_reader_visits_all_archive_pages_and_unions_sources(self):
        first = '''<article><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios/1-lista">Lista de mesas electorales</a></article><a href="?start=10">2</a>'''
        second = '''<article><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios/2-presupuesto">Aprobación del presupuesto</a></article>'''
        class Response:
            def __init__(self, url, text): self.url, self.text = url, text
            def raise_for_status(self): pass
        def get(url, **kwargs):
            return Response(url, first if "start=" not in url else second)
        managed = BoardResult("https://galvez.sedelectronica.es/board/", [{"id": "g-1", "titulo": "Convocatoria de pleno"}], 0, False)
        adapter = GalvezAyuntamientoAdapter("galvez", {"municipal_board_url": "https://ayto-galvez.es/ayuntamiento/tabl%C3%B3n-de-anuncios"})
        with patch("municipio.adapters.galvez.read_board", return_value=managed), patch("municipio.adapters.galvez.requests.get", side_effect=get):
            result = adapter.read_anuncios("https://galvez.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)

    def test_detail_metadata_and_attachment_are_preserved(self):
        record = {"id": "x", "titulo": "Bando", "descripcion": "Bando"}
        detail = '''<div class="article-details"><time itemprop="datePublished" datetime="2026-02-03T10:00:00+00:00">03 Febrero 2026</time><div class="article-fulltext">Texto completo del bando</div><a href="/images/bando.pdf">Ver documento</a></div>'''
        enrich_notice(record, detail, "https://ayto-galvez.es/aviso")
        self.assertEqual(record["fecha_publicacion"], "2026-02-03")
        self.assertIn("Texto completo", record["descripcion"])
        self.assertEqual(record["adjuntos"][0]["url"], "https://ayto-galvez.es/images/bando.pdf")


if __name__ == "__main__":
    unittest.main()
