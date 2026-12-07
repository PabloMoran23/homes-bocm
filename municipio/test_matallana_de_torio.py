from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.matallana_de_torio import MatallanaDeTorioAyuntamientoAdapter
from municipio.adapters.matallana_de_torio import parse_planning_csv
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytomatallanadetorio.sedelectronica.es/board/"
DOC_ONE = "11111111-1111-4111-8111-111111111111"
DOC_TWO = "22222222-2222-4222-8222-222222222222"


def row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td>
    <td class="class_dateFrom">{date}</td></tr>
    '''


def board_page(rows: str, more: bool = False) -> str:
    pager = '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('/more',null,null)">Mostrar más</button></div>''' if more else ""
    return f'<table class="AdvertisementBoardListPanel">{rows}</table>{pager}'


class MatallanaDeTorioAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_fields_and_absolute_url(self):
        source = board_page(row(DOC_ONE, "Convocatoria de pleno", "Órganos colegiados", "Comunicación de la convocatoria", "03/12/2026"))

        (notice,) = parse_rows(source, BOARD)

        self.assertEqual(notice["titulo"], "Convocatoria de pleno")
        self.assertEqual(notice["categoria"], "Órganos colegiados")
        self.assertEqual(notice["procedimiento"], "Comunicación de la convocatoria")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["url"], f"https://aytomatallanadetorio.sedelectronica.es/preview-document/{DOC_ONE}")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_more_and_collects_all_pages(self):
        first = board_page(row(DOC_ONE, "Convocatoria de pleno", "Órganos colegiados", "Comunicación de la convocatoria", "03/12/2026"), more=True)
        second_row = row(DOC_TWO, "Anuncio de información pública", "Anuncios", "Procedimiento Genérico", "04/12/2026")
        continuation = (
            '<ajax-response>'
            f'<component id="rows"><![CDATA[{board_page(second_row)}]]></component>'
            '<component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component>'
            '</ajax-response>'
        )
        responses = iter((first, continuation))
        requests_seen = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests_seen.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _delay: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests_seen[1].get_header("Wicket-ajax"), "true")
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {DOC_ONE, DOC_TWO})

    def test_adapter_uses_shared_reader(self):
        adapter = MatallanaDeTorioAyuntamientoAdapter("matallana-de-torio", {"request_delay_s": 0.1})
        expected = object()

        with patch("municipio.adapters.matallana_de_torio.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD), expected)

        reader.assert_called_once_with(BOARD, insecure_ssl=False, delay_s=0.1)

    def test_planning_inventory_returns_current_official_instrument_without_coordinates(self):
        source = (
            '"Código\nmun.";Provincia;Municipio;"Tipo de \nplaneam.";"Año aprobación Plan";'
            '"Fecha actualización\nmapa SIUCyL";"Enlace_ mapa";Enlace_PLAU;Hab2025;Supkm2\n'
            '24098;LEÓN;Matallana de Torío;NUT;2024;46357;'
            'https://idecyl.jcyl.es/siur/index.html?id=24098;'
            'http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=098;1214;65\n'
        )

        record = parse_planning_csv(source)

        self.assertEqual(record["codigo_ine"], "24098")
        self.assertEqual(record["tipo"], "NUT")
        self.assertEqual(record["anio_aprobacion"], 2024)
        self.assertIsNone(record["fecha_aprob"])
        self.assertIsNone(record["geometry"])
        self.assertIsNone(record["lat"])
        self.assertIsNone(record["lon"])


if __name__ == "__main__":
    unittest.main()
