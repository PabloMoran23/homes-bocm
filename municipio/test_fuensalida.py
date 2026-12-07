import unittest
from unittest.mock import patch

from municipio.adapters.fuensalida import FuensalidaAyuntamientoAdapter, parse_page


def page(identifier, title, next_href=None):
    next_link = f'<a rel="next" href="{next_href}">Siguiente</a>' if next_href else ''
    return f'''<html><body><div class="togglet">Urbanismo 1</div><table><tr>
    <td><a href="javascript:abrirOriginal('token')">PDF</a>
    <a href="./Tablon.do?action=verAnuncio&id={identifier}">+ info</a></td>
    <td>{title}</td><td>Periodo: 01/12/2026 - 20/12/2026</td>
    </tr></table>{next_link}</body></html>'''


class FuensalidaTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_dates_and_category(self):
        html = page('ABC123', 'Anuncio aprobación inicial presupuesto').replace('Urbanismo 1', 'Anuncios 1')
        rows, next_url = parse_page(html)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['titulo'], 'Anuncio aprobación inicial presupuesto')
        self.assertEqual(row['categoria'], 'Anuncios')
        self.assertEqual(row['fecha_inicio_exposicion'], '2026-12-01')
        self.assertEqual(row['fecha_fin_exposicion'], '2026-12-20')
        self.assertTrue(row['url'].startswith('https://carpeta.fuensalida.com/'))

    def test_follows_all_pages_and_deduplicates_by_stable_source_id(self):
        p1 = page('ABC123', 'Convocatoria de empleo', '/page/2')
        p2 = page('DEF456', 'Aprobación de ordenanza')
        class Response:
            def __init__(self, content, url): self.content, self.url = content.encode(), url
            def raise_for_status(self): pass
        class Session:
            def __init__(self): self.headers = {}; self.calls = []
            def get(self, url, timeout):
                self.calls.append(url)
                content = p2 if '/page/2' in url else p1
                return Response(content, url)
        session = Session()
        with patch('municipio.adapters.fuensalida.requests.Session', return_value=session):
            result = FuensalidaAyuntamientoAdapter().read_anuncios('https://carpeta.fuensalida.com/eAdmin/Tablon.do?action=inicioTablon')
        self.assertEqual(len(session.calls), 4)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)


if __name__ == '__main__':
    unittest.main()
