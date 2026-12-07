import hashlib
import unittest
from urllib.request import Request

from bs4 import BeautifulSoup

from municipio.adapters.fuencaliente import FuencalienteAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
      <td class="class_folderCode">12/2026</td><td class="class_folderName">General</td>
      <td class="class_boardCategory">{category}</td><td class="class_dateFrom">07/12/2026</td></tr>'''


class FuencalienteTests(unittest.TestCase):
    def test_shared_gestiona_reader_keeps_non_urbanism_notice_and_paginates(self):
        # A two-page fixture exercises the shared reader's "Mostrar más" path.
        pages = [
            '<table>' + _row(
                '11111111-1111-4111-8111-111111111111',
                'Convocatoria monitor de verano', 'Empleo Público',
            ) + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>',
            '<table>' + _row(
                '22222222-2222-4222-8222-222222222222',
                'Bando horario municipal', 'Anuncios',
            ) + '</table>',
        ]
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return pages[min(len(calls) - 1, 1)]

        result = read_board(
            'https://fuencaliente.sedelectronica.es/board/',
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]['categoria'], 'Empleo Público')
        self.assertEqual(result.anuncios[1]['titulo'], 'Bando horario municipal')
        self.assertEqual(result.anuncios[0]['fecha_publicacion'], '2026-12-07')

    def test_archive_record_preserves_source_fields_and_attachment(self):
        html = '''<div><a href="/preview-document/33333333-3333-4333-8333-333333333333">Bando</a></div>'''
        row = FuencalienteAyuntamientoAdapter._archive_record(
            '437/2024 [BANDO] Sobre el aprovechamiento cinegético',
            'BANDOS AÑO 2024',
            'https://fuencaliente.sedelectronica.es/transparency/item/',
            BeautifulSoup(html, 'html.parser'),
        )
        self.assertIsNotNone(row)
        self.assertEqual(row['expediente'], '437/2024')
        self.assertEqual(row['categoria'], 'BANDOS AÑO 2024')
        self.assertIsNone(row['fecha_publicacion'])
        self.assertEqual(
            row['adjuntos'][0]['url'],
            'https://fuencaliente.sedelectronica.es/preview-document/33333333-3333-4333-8333-333333333333',
        )
        self.assertTrue(row['id'].startswith('gestiona-'))

    def test_same_document_uses_shared_gestiona_identity(self):
        url = 'https://fuencaliente.sedelectronica.es/preview-document/33333333-3333-4333-8333-333333333333'
        self.assertEqual(
            FuencalienteAyuntamientoAdapter._archive_record(
                'Bando municipal', 'BANDOS AÑO 2024',
                'https://fuencaliente.sedelectronica.es/transparency/item/',
                BeautifulSoup(f'<a href="{url}">Bando</a>', 'html.parser'),
            )['id'],
            'gestiona-' + hashlib.sha1(
                'fuencaliente.sedelectronica.es|33333333-3333-4333-8333-333333333333'.encode()
            ).hexdigest()[:20],
        )

    def test_legacy_board_archive_keeps_employment_announcement(self):
        source = '''<section class="article-content" itemprop="articleBody">
          <p>ESTE TABLÓN DEJA DE ACTUALIZARSE A PARTIR DEL 16/03/2022.</p>
          <p><strong>CONVOCATORIA DE EMPLEO</strong></p>
          <p><a href="/images/bases.pdf">BASES MONITOR ESCUELA DE VERANO</a></p>
        </section>'''
        rows = FuencalienteAyuntamientoAdapter.parse_legacy_archive(
            source,
            'https://fuencaliente.es/component/content/article/tablon-de-anuncios',
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['categoria'], 'CONVOCATORIA DE EMPLEO')
        self.assertEqual(rows[0]['titulo'], 'BASES MONITOR ESCUELA DE VERANO')
        self.assertEqual(rows[0]['adjuntos'][0]['url'], 'https://fuencaliente.es/images/bases.pdf')
        self.assertIsNone(rows[0]['fecha_publicacion'])


if __name__ == '__main__':
    unittest.main()
