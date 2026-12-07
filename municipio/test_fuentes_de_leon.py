from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.fuentes_de_leon import parse_cms_atom, parse_sitex_register
from municipio.gestiona_board import read_board


def _notice(title: str, doc_id: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<td><a href="https://fuentesdeleon.sedelectronica.es/preview-document/' + doc_id + '">doc</a></td></tr>'
    )


class FuentesDeLeonTests(unittest.TestCase):
    def test_shared_gestiona_reader_keeps_non_urbanism_notice_across_pages(self):
        first = (
            '<table><tbody>' + _notice("Bando de fiestas locales", "11111111-1111-4111-8111-111111111111")
            + '</tbody></table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _notice("Anuncio de presupuesto", "22222222-2222-4222-8222-222222222222", "Hacienda") + '</tbody></table>'
        responses = iter([first, second])
        with patch("municipio.gestiona_board._opener"):
            result = read_board(
                "https://fuentesdeleon.sedelectronica.es/board/",
                delay_s=0,
                fetch=lambda request: next(responses),
                sleep=lambda _: None,
            )
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando de fiestas locales", "Anuncio de presupuesto"])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")

    def test_cms_atom_empty_official_feed_is_complete(self):
        xml = '<feed xmlns="http://www.w3.org/2005/Atom"><title>Tablón</title></feed>'
        self.assertEqual(parse_cms_atom(xml), [])

    def test_sitex_register_extracts_all_municipal_rows_and_explicit_deposit_dates(self):
        html = '''<table id="registros"><tbody>
        <tr id="figura_10"><td>BA/001/2021</td><td>05/07/2021</td><td>NNSS.M-012</td><td>Fuentes de León</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=10">Ver</a></td></tr>
        <tr id="figura_11"><td>BA/002/2021</td><td>12/11/2018</td><td>NNSS.ED-002</td><td>Fuentes de León</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=11">Ver</a></td></tr>
        <tr id="figura_12"><td>BA/003/2021</td><td>12/11/2018</td><td>ED Otro</td><td>Fuentes de Cantos</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=12">Ver</a></td></tr>
        </tbody></table>'''
        with patch("municipio.adapters.fuentes_de_leon.SITEX_BASE", "https://sitex.juntaex.es"):
            rows = parse_sitex_register(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_deposito"], "2021-07-05")
        self.assertEqual(rows[1]["fecha_deposito"], "2018-11-12")
        self.assertTrue(all(row["fecha_publicacion"] is None for row in rows))


if __name__ == "__main__":
    unittest.main()
