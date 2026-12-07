from __future__ import annotations

import unittest

from municipio.adapters.siruela import (
    MUNICIPAL_BOP,
    SiruelaAyuntamientoAdapter,
    parse_legacy_list,
    parse_municipal_bop,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "General") -> str:
    return f'''<tr><td class="class_name"><a href="https://siruela.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class SiruelaAdapterTests(unittest.TestCase):
    def test_legacy_non_urbanism_notice_and_date(self):
        page = '''<ul class="link-list"><li><a class="abrirModal" href="ver.php?pag=118" title="Corte de agua">
        <span class="opacity-25">19-04-2021</span><p>Corte de agua</p></a></li></ul>'''
        records = parse_legacy_list(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Corte de agua")
        self.assertEqual(records[0]["fecha_publicacion"], "2021-04-19")
        self.assertEqual(records[0]["url"], "https://siruela.es/ver.php?pag=118")
        bop = parse_municipal_bop('''<li>13-11-26 <a title="[4499/2026] Aprobación inicial del expediente de modificación de créditos"
        href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165233&amp;FechaSolicitada=202611130000">texto</a></li>''')
        self.assertEqual(len(bop), 1)
        self.assertEqual(bop[0]["fecha_publicacion"], "2026-11-13")
        self.assertEqual(bop[0]["referencia"], "4499/2026")

    def test_gestiona_pagination_and_deduplicated_union(self):
        board_url = "https://siruela.sedelectronica.es/board/"
        first_url = "https://siruela.sedelectronica.es/?x=next"
        first = f'''<table><tbody>{_row('11111111-1111-4111-8111-111111111111','AVISO GENERAL')}
        </tbody></table><a class="more_results" onclick="wicketAjaxGet('{first_url}')">Mostrar más</a>'''
        second = f'''<table><tbody>{_row('22222222-2222-4222-8222-222222222222','CORTE DE AGUA','Servicios')}</tbody></table>'''
        pages = [first, second]

        def fetch(_request):
            return pages.pop(0)

        primary = read_board(board_url, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(primary.clicks, 1)
        self.assertFalse(primary.truncated)
        self.assertEqual(len(primary.anuncios), 2)

        legacy = '''<a class="abrirModal" href="ver.php?pag=118" title="Corte de agua">
        <span class="opacity-25">19-04-2021</span><p>Corte de agua</p></a>'''
        bop = '''<a title="[4499/2026] Aprobación inicial" href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=165233&amp;FechaSolicitada=202611130000">13-11-26</a>'''
        adapter = SiruelaAyuntamientoAdapter("siruela")
        result = adapter.read_anuncios(
            board_url,
            fetch_legacy=lambda url: bop if url == MUNICIPAL_BOP else legacy,
            gestiona_reader=lambda *_args, **_kwargs: primary,
        )
        self.assertEqual(len(result.anuncios), 4)
        self.assertEqual(result.clicks, 1)
        self.assertTrue(any(row["titulo"] == "Corte de agua" and row.get("fuente") == "web_municipal_tablon"
                            for row in result.anuncios))
        self.assertTrue(any(row["id"] == "siruela-bop-165233" for row in result.anuncios))
        self.assertIn("categoria", next(row for row in result.anuncios if row.get("categoria") == "Servicios"))


if __name__ == "__main__":
    unittest.main()
