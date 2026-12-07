"""Deterministic tests for Fuerte del Rey's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str, case: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{case}</td><td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicación</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class GestionaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urban_notice(self) -> None:
        first = '<table><tbody>' + _row(
            '11111111-1111-4111-8111-111111111111', 'Convocatoria de pleno',
            'Órganos de gobierno', '02/12/2026', 'PLN/2026/15',
        ) + """</tbody></table><div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Mostrar más</button></div>"""
        final_row = _row(
            '22222222-2222-4222-8222-222222222222', 'Aprobación inicial del presupuesto',
            'Anuncios', '03/12/2026', '251/2026',
        )
        final = ('<ajax-response><component id="pager">'
                 '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                 '</component><component id="rows">' + final_row.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;') +
                 '</component></ajax-response>')
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else final

        result = read_board('https://fuertedelrey.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row['titulo']: row for row in result.anuncios}
        notice = by_title['Convocatoria de pleno']
        self.assertEqual(notice['categoria'], 'Órganos de gobierno')
        self.assertEqual(notice['procedimiento'], 'Procedimiento municipal')
        self.assertEqual(notice['expediente'], 'PLN/2026/15')
        self.assertEqual(notice['fecha_publicacion'], '2026-12-02')
        self.assertTrue(notice['url'].startswith('https://fuertedelrey.sedelectronica.es/preview-document/'))
        self.assertEqual(by_title['Aprobación inicial del presupuesto']['fecha_publicacion'], '2026-12-03')


if __name__ == '__main__':
    unittest.main()
