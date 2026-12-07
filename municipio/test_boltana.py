"""Deterministic tests for the Boltaña Gestiona notice board configuration."""
import unittest

from municipio.adapters.boltana import BoltanaAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://boltana.sedelectronica.es/board/"


def row(doc_id, title, description, date="02/12/2026"):
    return f'''<tr>
      <td class="class_name"><a href="https://boltana.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Convocatoria de El Pleno</td>
      <td class="class_boardCategory">Órganos de gobierno</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BoltanaBoardTests(unittest.TestCase):
    def test_municipal_archive_publication_dates_are_iso(self):
        self.assertEqual(BoltanaAyuntamientoAdapter._published_date("martes, 15 marzo 2022"), "2022-03-15")
        self.assertEqual(BoltanaAyuntamientoAdapter._published_date("viernes, 12 febrero 2021"), "2021-02-12")

    def test_non_urbanism_notice_preserves_metadata(self):
        html = row("95bb4f95-fdfd-402b-8e59-e842aa95b8c6", "Convocatoria sesión ordinaria", "Pleno de 09/12/26")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Convocatoria sesión ordinaria")
        self.assertEqual(notice["categoria"], "Órganos de gobierno")
        self.assertEqual(notice["procedimiento"], "Convocatoria de El Pleno")
        self.assertEqual(notice["expediente"], "EXP/1")
        self.assertEqual(notice["descripcion"], "Pleno de 09/12/26")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["url"], "https://boltana.sedelectronica.es/preview-document/95bb4f95-fdfd-402b-8e59-e842aa95b8c6")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_ajax_pagination_collects_all_rows(self):
        first = '<table><tbody>' + row("95bb4f95-fdfd-402b-8e59-e842aa95b8c6", "Aviso municipal", "Uno") + '''</tbody></table>
          <div id="pager"><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = row("11ab49ff-0eeb-4b65-8fb6-852c160513d0", "Subvención deportiva", "Dos")
        ajax = ('<ajax-response><component id="rows"><![CDATA[' + second + ']]></component>'
                '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        responses = iter((first, ajax))

        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["Aviso municipal", "Subvención deportiva"])


if __name__ == "__main__":
    unittest.main()
