from __future__ import annotations

import unittest

from municipio.adapters.villalobon import parse_mirror_list, parse_notice_detail, parse_plau_page


class VillalobonParserTests(unittest.TestCase):
    def test_mirror_keeps_non_urbanism_notice_and_original_category(self):
        page = '''<div class="section">
          <div class="item"><div class="post_title"><a href="/urbanismo/convocatoria-empleo/">Convocatoria de empleo público</a></div>
          <div class="post_excerpt">Fecha de publicación: 04/03/2024</div></div>
        </div>'''
        rows = parse_mirror_list(
            page,
            "https://villalobon.es/ayuntamiento/urbanismo/?g=10&st=1",
            "Empleo público",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-03-04")

    def test_plau_pagination_offsets_expose_all_pages(self):
        page = '''<div id="results"><table class="cuadroAplicacion">
          <tr><th>Libro</th></tr>
          <tr><td>PU</td><td>NUM</td><td>02/07/2024</td><td>20/06/2024</td>
          <td>MODIFICACIÓN Nº 17</td><td><a href="/PlanPublica/ldoc_files.do?cDocId=299982">PDF</a></td></tr>
        </table></div>
        <p>Mostrando resultados 1-15 de 34</p>
        <a onclick="doResults('results',unescape('searchVPubDocMuniPlau.do?pager.offset=15'))">16-30</a>
        <a onclick="doResults('results',unescape('searchVPubDocMuniPlau.do?pager.offset=30'))">31-34</a>'''
        rows, total, offsets = parse_plau_page(page)
        self.assertEqual(total, 34)
        self.assertEqual(offsets, [15, 30])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-07-02")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2024-06-20")
        self.assertIn("cDocId=299982", rows[0]["url"])

    def test_notice_detail_extracts_attachments_without_inferred_dates(self):
        html = '''<article><div class="entry-content"><p>Actuación municipal.</p>
          <a href="/files/2024/01/aviso.pdf">Edicto</a></div></article>'''
        record = {"id": "x", "titulo": "Aviso", "url": "https://villalobon.es/urbanismo/aviso/"}
        result = parse_notice_detail(html, record, record["url"])
        self.assertNotIn("fecha_publicacion", result)
        self.assertEqual(result["adjuntos"][0]["url"], "https://villalobon.es/files/2024/01/aviso.pdf")


if __name__ == "__main__":
    unittest.main()
