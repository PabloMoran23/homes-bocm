import unittest
from urllib.error import HTTPError
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.gestiona_board import BoardResult
from municipio.adapters.gimenells_i_el_pla_de_la_font import GimenellsIElPlaDeLaFontAdapter


def row(doc_id, title, category, folder, date):
    return f'''<tr><td class="class_name"><a href="https://demo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{folder}</td><td class="class_folderName">Procediment municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicació</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class GimenellsBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        first = '<table>' + row('00000000-0000-0000-0000-000000000001', 'Convocatòria de lloc de treball', 'Seleccions de Personal', '17/2026', '04/12/2026') + '</table>'
        first += '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('next-page',null,null)">Veure més</button></div>'''
        second = '<table>' + row('00000000-0000-0000-0000-000000000002', 'Aprovació d’ordenança fiscal', 'Edictes', '18/2026', '03/12/2026') + '</table>'
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board('https://demo.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(item for item in result.anuncios if 'Convocatòria' in item['titulo'])
        self.assertEqual(employment['categoria'], 'Seleccions de Personal')
        self.assertEqual(employment['fecha_publicacion'], '2026-12-04')
        self.assertIn('/preview-document/', employment['url'])

    def test_etauler_archive_paginates_and_preserves_original_metadata(self):
        lists = {
            0: [
                {'id_edicte': '501', 'titol': 'Convocatòria de personal', 'descripcio': 'Procés selectiu municipal',
                 'data_publicacio': '2026-09-10', 'data_retirada': '2026-09-25', 'tags': ['HISTORIC'],
                 'classificacions': [{'concepte': 'Tipus de documents', 'categoria': 'Publicació', 'subcategoria': 'Anunci'}]},
                {'id_edicte': '502', 'titol': 'Aprovació inicial del POUM', 'descripcio': 'Informació pública',
                 'data_publicacio': '2026-08-01', 'data_retirada': None, 'tags': ['HISTORIC'], 'classificacions': []},
            ],
            1: [
                {'id_edicte': '503', 'titol': 'Aprovació pressupost', 'descripcio': 'Anunci de pressupost',
                 'data_publicacio': '2026-07-12', 'data_retirada': '2026-07-30', 'tags': ['HISTORIC'], 'classificacions': []},
            ],
        }
        requested = []

        def api_fetch(url, data=None):
            requested.append(url)
            if '/api/edictes?' in url:
                page = int(url.split('page=')[1].split('&')[0])
                return {'totalEdictes': 3, 'edictes': lists[page]}
            doc_id = url.split('/api/edictes/')[1].split('?')[0]
            return {
                'id_edicte': doc_id,
                'classificacions': [
                    {'concepte': 'Matèries', 'categoria': 'Recursos Humans', 'subcategoria': 'Dotació de personal'},
                    {'concepte': 'Tipus de documents', 'categoria': 'Publicació', 'subcategoria': 'Anunci'},
                ],
                'documents': [{'uuidEdicte': '00000000-0000-0000-0000-000000000501'}],
                'adjunts': [],
            }

        adapter = GimenellsIElPlaDeLaFontAdapter('gimenells-i-el-pla-de-la-font')
        result = adapter.read_anuncios(
            'https://gimenellsielpladelafont.eadministracio.cat/board/',
            gestion_reader=lambda *_args, **_kwargs: BoardResult(
                board_url='https://gimenellsielpladelafont.eadministracio.cat/board/',
                anuncios=[], clicks=1, truncated=False,
            ),
            api_fetch=api_fetch,
            channel_fetch=lambda _url: None,
            page_size=2,
        )
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(sum('/api/edictes?' in url for url in requested), 2)
        self.assertFalse(result.truncated)
        employment = next(row for row in result.anuncios if row['documento_id'] == '501')
        self.assertEqual(employment['fecha_publicacion'], '2026-09-10')
        self.assertEqual(employment['categoria'], 'Recursos Humans / Dotació de personal')
        self.assertEqual(employment['procedimiento'], 'Publicació / Anunci')
        self.assertEqual(employment['adjuntos'][0]['id'], '00000000-0000-0000-0000-000000000501')
        self.assertTrue(employment['url'].startswith('https://'))

    def test_denied_official_mobile_feed_marks_union_truncated(self):
        def denied(_url):
            raise HTTPError(_url, 403, 'Forbidden', {}, None)

        adapter = GimenellsIElPlaDeLaFontAdapter('gimenells-i-el-pla-de-la-font')
        result = adapter.read_anuncios(
            'https://gimenellsielpladelafont.eadministracio.cat/board/',
            gestion_reader=lambda *_args, **_kwargs: BoardResult(
                board_url='https://gimenellsielpladelafont.eadministracio.cat/board/',
                anuncios=[], clicks=0, truncated=False,
            ),
            api_fetch=lambda _url, data=None: {'totalEdictes': 0, 'edictes': []},
            channel_fetch=denied,
        )
        self.assertTrue(result.truncated)

    def test_rpuc_inventory_keeps_only_municipal_records_and_explicit_dates(self):
        requested = []

        def fetch(url):
            requested.append(url)
            if url.endswith('/basica?municipi=25912&idioma=ca&firstRecord=0&rpp=100&sortDirection=desc'):
                return {'totals': 2, 'llistat': [
                    {'codi': '267686', 'municipi': 'Gimenells i el Pla de la Font',
                     'nomComplet': '2014 / 054058 / L', 'instrumentca': 'Modificació normes subsidiàries',
                     'tema': 'Modificació número 11', 'vigencia': 'SI'},
                    {'codi': '999999', 'municipi': 'Lleida', 'nomComplet': '2023 / 1 / L'},
                ]}
            return {'codintExp': 267686, 'municipi': 'Gimenells i el Pla de la Font',
                    'tema': 'Modificació número 11', 'dataAprovacio': '2016-06-30 00:00:00.0',
                    'dataPublicacio': '2016-08-11 00:00:00.0', 'documents': [
                        {'idDocument': 285002, 'nomDocument': 'Acord.pdf'},
                    ]}

        adapter = GimenellsIElPlaDeLaFontAdapter('gimenells-i-el-pla-de-la-font')
        rows = adapter.read_proyectos(fetch=fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['id'], 'rpuc-25912-267686')
        self.assertEqual(rows[0]['fecha_aprob'], '2016-06-30')
        self.assertEqual(rows[0]['fecha_publicacion'], '2016-08-11')
        self.assertEqual(rows[0]['fecha'], None)
        self.assertEqual(rows[0]['documentos'][0]['titulo'], 'Acord.pdf')
        self.assertTrue(rows[0]['url'].startswith('https://'))
        self.assertEqual(len(requested), 2)


if __name__ == '__main__':
    unittest.main()
