import unittest
from unittest.mock import patch

from municipio.adapters.cerdido import BOARD, CerdidoAyuntamientoAdapter


def listing(page, total=2):
    links = ''.join(f'<a href="?page={i}">{i}</a>' for i in range(1, total + 1))
    return (f'<html><title>Tablón de anuncios</title><div class="noticia top40">'
            f'<h3><a href="/sxc/es/informacion/tablon/2026/ANUNCIO_{page}.html">Alcaldía</a></h3>'
            f'<p class="fecha">0{page}/12/2026</p><p>Non urban notice {page}</p></div>{links}</html>')


class CerdidoTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urban_notice(self):
        urls = []

        def fake_fetch(url):
            urls.append(url)
            if 'ANUNCIO_' in url:
                return '<a href="/sxc/export/sites/cerdido/recursos/downloads/Tablon/2026/documento.pdf">documento.pdf</a>'
            page = int(url.split('page=')[-1]) if 'page=' in url else 1
            return listing(page)

        adapter = CerdidoAyuntamientoAdapter('cerdido')
        with patch('municipio.adapters.cerdido._fetch', side_effect=fake_fetch):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertIn('Non urban notice 1', [r['titulo'] for r in result.anuncios])
        self.assertIn(BOARD + '?page=2', urls)
        self.assertEqual(len({r['id'] for r in result.anuncios}), 2)
        self.assertTrue(all(r['fecha_publicacion'].startswith('2026-12-') for r in result.anuncios))
        self.assertEqual(len(result.anuncios[0]['adjuntos']), 1)


if __name__ == '__main__':
    unittest.main()
