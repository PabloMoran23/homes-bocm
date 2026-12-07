"""Deterministic parser and reader tests for Navaconcejo sources."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.navaconcejo import parse_bandomovil_page, parse_planning_register


def _row(doc_id: str, title: str, expedition: str, day: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://navaconcejo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expedition}</td>
      <td class="class_folderName">Convocatoria de El Pleno</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Sesión municipal</td>
      <td class="class_dateFrom">{day}/12/2026</td>
    </tr>'''


class GestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de pleno", "PLN/2026/13", "01")
        rows = read_board(
            "https://navaconcejo.sedelectronica.es/board/",
            fetch=lambda request: page,
            delay_s=0,
        ).anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")

    def test_reads_next_wicket_page(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "A/1", "01")
        first += '''<a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = _row("22222222-2222-4222-8222-222222222222", "Otro aviso", "A/2", "02")
        pages = iter((first, second))
        result = read_board(
            "https://navaconcejo.sedelectronica.es/board/",
            fetch=lambda request: next(pages),
            delay_s=0,
            max_clicks=1,
        )
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso municipal", "Otro aviso"])


class PlanningRegisterTests(unittest.TestCase):
    def test_bandomovil_post_preserves_date_category_and_attachment(self):
        html = '''<ul class="post-list header-all cards"><li>
        <a href="/navaconcejo/12345/0"><div class="post-details"><h3>Bando de prueba</h3>
        <div class="post-publication"><p>04-Diciembre-2026 15:13</p></div><span class="badge">Info General</span>
        <div class="comunicadobody">Aviso municipal<ul class="adjuntos"><li><img src="https://www.bandomovil.com/userFiles/test.pdf"></li></ul></div>
        </div></a></li></ul><a class="numerador" onclick="window.location.href='/web.php?municipio=navaconcejo&amp;pag=2'">2</a>'''
        rows, pages = parse_bandomovil_page(html, "https://www.bandomovil.com/web.php?municipio=navaconcejo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["fuente_original"], "bandomovil_navaconcejo_informa")
        self.assertEqual(rows[0]["categoria"], "Info General")
        self.assertEqual(rows[0]["adjuntos"], ["https://www.bandomovil.com/userFiles/test.pdf"])
        self.assertEqual(pages, ["https://www.bandomovil.com/web.php?municipio=navaconcejo&pag=2"])

    def test_keeps_municipal_and_multimunicipal_instruments(self):
        html = '''<table><tr><th>Referencia</th><th>Fecha</th><th>Tipo</th><th>Municipio</th><th>Estado</th></tr>
        <tr><td>CC/046/2021</td><td>25/10/2021</td><td>PGM</td><td>Navaconcejo</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=37071">detalle</a></td></tr>
        <tr><td>CC/039/2019</td><td>28/08/2019</td><td>PT-012</td><td>Barrado - Navaconcejo</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=38293">detalle</a></td></tr>
        <tr><td>CC/001/2020</td><td>01/01/2020</td><td>PGM</td><td>Otro</td><td>Vigente</td></tr></table>'''
        rows = parse_planning_register(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_registro"], "2021-10-25")
        self.assertTrue(all(row["fecha"] is None for row in rows))


if __name__ == "__main__":
    unittest.main()
