from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.cortes_de_baza import BOARD_URL, parse_board_page, read_board


def result_page(number: str, title: str, publication: str, end: str, description: str, page: int, pages: int) -> str:
    pager = "".join(f'<a>{i}</a>' for i in range(1, pages + 1))
    return f'''
    <table><tbody id="idBandejaAnuncios:j_id104:tb">
      <tr class="rich-table-row">
        <td><a id="idBandejaAnuncios:j_id104:{page}:j_id112">N.º {number}</a>
        <a id="idBandejaAnuncios:j_id104:{page}:j_id116">{title}</a>
        <label>Publicado el</label><span>{publication}</span>
        <label>Fecha fin el</label><span>{end}</span>
        <label>{description}</label><label>Descargar Documento</label></td>
      </tr>
    </tbody></table>
    <table id="idBandejaAnuncios:j_id104:ds_table">{pager}</table>
    '''


class CortesDeBazaAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_explicit_dates(self):
        html = result_page(
            "2026/0000000013", "BANDO ELECCIONES 29 DE NOVIEMBRE DE 2026",
            "09/10/2026 13:35:21", "09/11/2026 00:00:00",
            "BANDO ELECCIONES 29 DE NOVIEMBRE DE 2026", 1, 1,
        )
        records, pages = parse_board_page(html)
        self.assertEqual(pages, 1)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "BANDO ELECCIONES 29 DE NOVIEMBRE DE 2026")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-10-09")
        self.assertEqual(records[0]["fecha_fin"], "2026-11-09")
        self.assertTrue(records[0]["id"].startswith("cortes-de-baza-tab-"))
        self.assertEqual(records[0]["url"], BOARD_URL)

    def test_read_board_visits_every_declared_page(self):
        advanced = '<form id="idBandejaAnuncios"><input type="hidden" name="javax.faces.ViewState" value="j_id1"></form>'
        first = result_page("2026/0000000002", "ANUNCIO CALIFICACION AMBIENTAL", "16/06/2026 14:00:01", "14/07/2026 00:00:00", "Exposición pública", 1, 2)
        second = result_page("2026/0000000001", "CONVOCATORIA PLENO", "01/06/2026 09:00:00", "10/06/2026 00:00:00", "Convocatoria", 2, 2)
        session = type("Session", (), {})()
        session.get = lambda *args, **kwargs: type("Response", (), {"url": BOARD_URL, "text": "G·TABLÓN", "raise_for_status": lambda self: None})()
        with patch("municipio.adapters.cortes_de_baza._post_ajax", side_effect=[advanced, first, second]) as post:
            result = read_board(BOARD_URL, session=session)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(post.call_count, 3)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"2026/0000000002", "2026/0000000001"})


if __name__ == "__main__":
    unittest.main()
