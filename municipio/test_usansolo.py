import unittest
from unittest.mock import patch

from municipio.adapters.usansolo import BOARD_ES, BOARD_EU, UsansoloAyuntamientoAdapter, _records


class _Response:
    def __init__(self, text, url):
        self.text, self.url = text, url
    def raise_for_status(self):
        pass


class _Session:
    def __init__(self):
        self.calls = []
    def get(self, url, **kwargs):
        self.calls.append(url)
        return _Response(PAGES[url], url)


DOC1 = 'https://www.usansolo.eu/es-ES/ayuntamiento/tablon-anuncios/Documents/20260101-bando.pdf'
DOC2 = 'https://www.usansolo.eu/es-ES/ayuntamiento/tablon-anuncios/Documents/20260102-urbanismo.pdf'
PAGES = {
    BOARD_ES: f'<main><h1>Tablón de anuncios</h1><a href="{DOC1}" title="Bando municipal (PDF 20KB)">Bando municipal</a><a href="/es-ES/ayuntamiento/tablon-anuncios/Paginas/default.aspx?page=2" title="Siguiente">Siguiente</a></main>',
    BOARD_ES + '?page=2': f'<main><h1>Tablón de anuncios</h1><a href="{DOC2}">Anuncio de planeamiento urbanístico</a></main>',
    BOARD_EU: f'<main><h1>Iragarki taula</h1><a href="{DOC1}">Udaleko bandoa</a></main>',
}


class UsansoloAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = _records(f'<a href="{DOC1}">Bando de tráfico</a>', BOARD_ES)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['titulo'], 'Bando de tráfico')
        self.assertIsNone(rows[0]['fecha_publicacion'])

    @patch('municipio.adapters.usansolo.requests.Session', _Session)
    def test_reads_all_pages_and_preserves_non_urbanism(self):
        result = UsansoloAyuntamientoAdapter('usansolo').read_anuncios(BOARD_ES)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertIn('Bando municipal', {row['titulo'] for row in result.anuncios})


if __name__ == '__main__':
    unittest.main()
