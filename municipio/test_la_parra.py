from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.la_parra import (
    enrich_bop_notice,
    parse_bop_list,
    parse_legacy_board,
    parse_planning_register,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/02/2026</td>'
        f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>'
    )


class LaParraParsingTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self) -> None:
        page = '''<ul><li>15-06-26 <a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=162992&amp;FechaSolicitada=202606150000">[2274/2026] Pliego de cláusulas para licencia de autotaxi</a></li></ul>'''
        records = parse_bop_list(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "la-parra-bop-2274-2026")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-06-15")
        self.assertIn("autotaxi", records[0]["titulo"])
        detail = '''<article class="bloque_anuncio"><header class="cabecera_anuncio">Administración Local Ayuntamientos Ayuntamiento de La Parra La Parra (Badajoz) Anuncio 2274/2026 lunes, 15 de junio de 2026 Pliego de condiciones para licencia municipal de autotaxi</header><div class="contenido_anuncio">Procedimiento de concurso público para licencia de taxi.</div></article>'''
        enriched = enrich_bop_notice(records[0], detail)
        self.assertIn("autotaxi", enriched["titulo"])
        self.assertIn("concurso público", enriched["descripcion"])

    def test_municipal_mirror_and_planning_register_parsers(self) -> None:
        legacy = '<a href="ver.php?pag=75">23-11-2015 . Violencia de Género</a>'
        self.assertEqual(parse_legacy_board(legacy)[0]["fecha_publicacion"], "2015-11-23")
        sitex = '''<table><tr><td>BA/003/2026</td><td>16/01/2026</td><td>PGM.M-006</td><td>Parra, La</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=40746">Ver</a></td></tr></table>'''
        plans = parse_planning_register(sitex)
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0]["fecha_registro"], "2026-01-16")
        self.assertEqual(plans[0]["url"], "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=40746")

    def test_gestiona_board_paginates_and_deduplicates(self) -> None:
        first = (
            '<table>' + _row("11111111-1111-1111-1111-111111111111", "Primer anuncio") + '</table>'
            '<div id="pager"><a class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next',function(){});return false;\">Mostrar más</a></div>"
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            '<table>' + _row("22222222-2222-2222-2222-222222222222", "Segundo anuncio") + '</table>'
            ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board("https://laparra.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, ["https://laparra.sedelectronica.es/board/", "https://laparra.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
