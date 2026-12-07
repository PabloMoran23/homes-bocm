import unittest

from municipio.adapters.abrucena import AbrucenaAyuntamientoAdapter, parse_legacy_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">ver</a></td></tr>'
    )


class AbrucenaAdapterTests(unittest.TestCase):
    def test_shared_reader_visits_multiple_pages_and_keeps_non_urbanism(self):
        first = (
            '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Resolución de ayudas', 'Subvenciones')
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/ajax/next\')">Mostrar más</a>'
        )
        second = '<table>' + _row('22222222-2222-4222-8222-222222222222', 'Convocatoria de empleo', 'Empleo Público') + '</table>'
        requests_seen = []

        def fetch(request):
            requests_seen.append(request.full_url)
            return first if len(requests_seen) == 1 else second

        result = read_board('https://abrucena.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]['categoria'], 'Subvenciones')
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-12-02')
        self.assertIn('Convocatoria de empleo', {x['titulo'] for x in result.anuncios})

    def test_legacy_parser_uses_stable_document_identity_and_explicit_date(self):
        html = '''<table><tr><td><a href="/Servicios/cmsdipro/index.nsf/tablon.xsp?documentId=abc123&p=abrucena">Anuncio de aprobación del presupuesto</a> 29/01/2024</td></tr></table>'''
        rows = parse_legacy_page(html, 'https://www.abrucena.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123.xsp?p=abrucena')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 'abrucena-legacy-' + __import__('hashlib').sha256(b'abc123').hexdigest()[:20])
        self.assertEqual(rows[0]['fecha_publicacion'], '2024-01-29')
        self.assertIn('presupuesto', rows[0]['titulo'].lower())


if __name__ == '__main__':
    unittest.main()
