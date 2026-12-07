import unittest

from municipio.adapters.hermigua import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(document_id, title, procedure, publication):
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{publication}</td>
      <td><a href="https://hermigua.sedelectronica.es/preview-document/{document_id}">PDF</a></td></tr>'''


class HermiguaAdapterTests(unittest.TestCase):
    def test_notice_capture_keeps_non_urbanism_notice_and_paginates(self):
        first = '<html><table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Anuncio de convocatoria de Junta de Gobierno Local",
            "Convocatoria de La Junta de Gobierno Local",
            "03/12/2026",
        ) + '''</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2',null,null,function(){})">Mostrar más</button></div></html>'''
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222",
            "Aprobación inicial del plan especial del cementerio",
            "Planeamiento urbanístico",
            "02/12/2026",
        ) + "</table>"
        pages = iter((first, second))
        result = read_board(
            "https://hermigua.sedelectronica.es/board/",
            delay_s=0,
            sleep=lambda _: None,
            fetch=lambda request: next(pages),
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Anuncio de convocatoria de Junta de Gobierno Local")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["procedimiento"], "Convocatoria de La Junta de Gobierno Local")

    def test_planning_inventory_dates_and_stable_ids(self):
        html = '''<a href="/core/documentos/948.html">Aprobación Definitiva de Plan General de Ordenación de Hermigua, publicado el 17/01/2007 en BOC y el 12/03/2007 en BOP (948)</a>
          <a href="/core/documentos/1028.html">Aprobación Definitiva de la Revisión Parcial en el Ámbito Cementerio publicado el 21/10/2015 en el BOC 205/15 (1028)</a>
          <a href="https://example.org/core/documentos/3.html">fuente externa</a>'''
        records = parse_planning_inventory(html)
        self.assertEqual([r["id"] for r in records], ["hermigua-plan-grafcan-948", "hermigua-plan-grafcan-1028"])
        self.assertEqual(records[0]["fecha_publicacion"], "2007-01-17")
        self.assertEqual(records[0]["fechas_publicacion"], ["2007-01-17", "2007-03-12"])
        self.assertEqual(records[1]["fecha"], "2015-10-21")
        self.assertTrue(all(r["url"].startswith("https://") for r in records))


if __name__ == "__main__":
    unittest.main()
