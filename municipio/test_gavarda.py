from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://gavarda.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">Secretaría</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class GavardaBoardReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self) -> None:
        first_id = "6236751c-af22-4301-a1a9-f6806cec1a80"
        second_id = "7236751c-af22-4301-a1a9-f6806cec1a81"
        first = f'''<html><table>{_row(first_id, "Aprobación definitiva del presupuesto 2026", "21/01/2026")}</table>
          <a class="more_results" href="#" onclick="wicketAjaxGet('../?page=2')">Mostrar más</a></html>'''
        second = f'''<ajax-response><component id="id11"><![CDATA[<tbody>{_row(second_id, "Anuncio de concesión de ayuda", "03/02/2026", "Subvenciones")}</tbody>]]></component></ajax-response>'''
        requested: list[str] = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board("https://gavarda.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        by_title = {row["titulo"]: row for row in result.anuncios}
        budget = by_title["Aprobación definitiva del presupuesto 2026"]
        self.assertEqual(budget["categoria"], "Anuncios")
        self.assertEqual(budget["fecha_publicacion"], "2026-01-21")
        self.assertEqual(budget["procedimiento"], "Secretaría")
        self.assertEqual(budget["fuente"], "gestiona")
        self.assertIn("/preview-document/", budget["url"])
        self.assertTrue(by_title["Anuncio de concesión de ayuda"]["id"].startswith("gestiona-"))
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
