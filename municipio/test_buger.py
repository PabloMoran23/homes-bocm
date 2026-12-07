import unittest

from municipio.adapters.buger import (
    ARCHIVE, BugerAyuntamientoAdapter, parse_archive_notice, parse_archive_page,
)


class BugerAdapterTest(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        body = '''<html><h1>Anunci tribunal del jurat</h1><article>
        Data de publicació 21/10/2026</article><a href="/sites/cilma_buger/files/2026-10/acta.pdf">Descarregar</a></html>'''
        row = parse_archive_notice(body, "https://ajbuger.net/ca/anuncis/jurat")
        self.assertEqual(row["titulo"], "Anunci tribunal del jurat")
        self.assertEqual(row["fecha_publicacion"], "2026-10-21")
        self.assertEqual(row["adjuntos"][0]["url"], "https://ajbuger.net/sites/cilma_buger/files/2026-10/acta.pdf")

    def test_archive_pagination_and_deduplicated_union(self):
        first = '<a href="/ca/anuncis/aviso-a">Aviso A</a><nav class="pager"><a href="?page=1">siguiente</a></nav>'
        second = '<a href="/ca/anuncis/aviso-b">Aviso B</a>'
        items, pages = parse_archive_page(first, ARCHIVE)
        self.assertEqual(items[0]["url"], "https://ajbuger.net/ca/anuncis/aviso-a")
        self.assertEqual(pages, ["https://ajbuger.net/ca/anuncis?page=1"])

        html_by_url = {ARCHIVE: first, "https://ajbuger.net/ca/anuncis?page=1": second,
            "https://ajbuger.net/ca/anuncis/aviso-a": '<h1>A</h1><p>Data de publicació 01/01/2025</p>',
            "https://ajbuger.net/ca/anuncis/aviso-b": '<h1>B</h1><p>Data de publicació 02/01/2025</p>'}
        class Board:
            anuncios = [{"id": "board-1", "titulo": "Current"}]
            clicks = 2
            truncated = False
        adapter = BugerAyuntamientoAdapter("buger", fetch=html_by_url.__getitem__, board_reader=lambda _: Board())
        result = adapter.read_anuncios("https://buger.sedelectronica.es/board/")
        self.assertEqual({x["titulo"] for x in result.anuncios}, {"Current", "A", "B"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
