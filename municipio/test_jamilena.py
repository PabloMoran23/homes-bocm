import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest

BOARD = 'https://jamilena.sedelectronica.es/board/'


def _row(title, document_id, date):
    return f'''<tr><td class="class_name"><a href="https://jamilena.sedelectronica.es/preview-document/{document_id}">{title}</a></td><td class="class_dateFrom">{date}</td></tr>'''


class JamilenaCaptureTests(unittest.TestCase):
    def test_manifest_configures_all_notices_and_disables_unverified_feeds(self):
        manifest = load_manifest('jamilena')
        self.assertEqual(manifest.provincia, 'Jaén')
        self.assertEqual(manifest.comunidad_autonoma, 'andalucia')
        self.assertEqual(manifest.portal.base_url, 'https://jamilena.sedelectronica.es')
        self.assertFalse(manifest.proyectos.enabled)
        self.assertFalse(manifest.licencias.enabled)
        self.assertEqual(manifest.path.name, 'manifest.yaml')

    def test_shared_gestiona_reader_collects_a_non_urbanism_notice_across_pages(self):
        id_one = '11111111-1111-4111-8111-111111111111'
        id_two = '22222222-2222-4222-8222-222222222222'
        first = f'''<table><tbody>{_row('Aviso a proveedores', id_one, '01/12/2026')}</tbody></table>
        <a class="more_results" id="more" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = f'''<ajax-response><component id="rows"><![CDATA[<table><tbody>{_row('Aviso a proveedores', id_two, '02/12/2026')}</tbody></table>]]></component>
        <component id="more"><![CDATA[<div id="more" style="display:none"></div>]]></component></ajax-response>'''
        responses = iter((first, second))
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {'Aviso a proveedores'})
        self.assertEqual({row['documento_id'] for row in result.anuncios}, {id_one, id_two})
        self.assertEqual({row['fecha_publicacion'] for row in result.anuncios}, {'2026-12-01', '2026-12-02'})


if __name__ == '__main__':
    unittest.main()
