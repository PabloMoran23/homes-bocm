from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.mallen import parse_projects
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://mallen.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">10/2026</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class MallenAdapterTests(unittest.TestCase):
    def test_planning_inventory_uses_only_official_documents_and_no_dates(self):
        html = '''<h2>PGOU</h2>
          <a href="/wp-content/uploads/2016/02/Modificacion-2-PGOU.pdf">MODIFICACIÓN PUNTUAL 2</a>
          <a href="/wp-content/uploads/2016/02/PGOU-Marzo-2010.rar">DESCARGAR</a>
          <a href="https://example.org/PGOU.pdf">external</a>'''
        rows = parse_projects(html)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["url_documento"].startswith("https://mallen.es/") for row in rows))
        self.assertTrue(all(row["fecha"] is None for row in rows))

    def test_reads_all_pages_and_includes_non_urbanism_notice(self):
        board = "https://mallen.sedelectronica.es/board/"
        first_url = "https://mallen.sedelectronica.es/?x=page-two"
        first = (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de pleno", "Convocatoria sesión ordinaria", "01/12/2026")
            + '</tbody></table>'
            + f'''<a class="more_results" onclick="wicketAjaxGet('{first_url}')">Mostrar más</a>'''
        )
        second = '<ajax-response><component id="table"><![CDATA[' + (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000002", "Aprobación de presupuesto", "Información pública del presupuesto", "02/12/2026")
            + '</tbody></table>') + ']]></component></ajax-response>'
        responses = iter((first, second))
        requests_seen = []

        def fake_fetch(request):
            requests_seen.append(request.full_url)
            return next(responses)

        with patch("municipio.gestiona_board._opener"):
            result = read_board(board, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests_seen, [board, first_url])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de pleno")


if __name__ == "__main__":
    unittest.main()
