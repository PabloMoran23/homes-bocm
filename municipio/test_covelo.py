from __future__ import annotations

import unittest
from municipio.adapters.covelo import CoveloAyuntamientoAdapter
from municipio.gestiona_board import read_board


class CoveloAdapterTests(unittest.TestCase):
    def test_planning_export_is_empty_when_no_verified_feed(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'proyectos.jsonl'
            result = CoveloAyuntamientoAdapter('covelo').backfill_proyectos(out)
            self.assertEqual(result['status'], 'disabled')
            self.assertEqual(out.read_text(encoding='utf-8'), '')

    def test_reader_captures_non_urban_notice_and_pagination(self):
        first = '''<table><tr><td class="class_name">Anuncio torneo de verán</td><td class="class_folderCode">EXP-1</td><td class="class_folderName">Actividades municipais</td><td class="class_boardCategory">Anuncios</td><td class="class_description">Aviso de actividade</td></tr></table><a class="more_results" id="pager" href="/next" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<ajax-response><component id="rows"><![CDATA[<table><tr><td class="class_name">Aprobación normativa municipal</td><td class="class_folderCode">EXP-2</td><td class="class_boardCategory">Normativa</td></tr></table>]]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        calls = []
        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board('https://covelo.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x['titulo'] for x in result.anuncios], ['Anuncio torneo de verán', 'Aprobación normativa municipal'])
        self.assertEqual(result.anuncios[0]['categoria'], 'Anuncios')


if __name__ == '__main__':
    unittest.main()
