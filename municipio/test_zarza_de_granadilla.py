import unittest
from urllib.request import Request

from municipio.adapters.zarza_de_granadilla import (
    BOARD_URL,
    SITEX_URL,
    ZarzaDeGranadillaAyuntamientoAdapter,
    parse_sitex_register,
)
from municipio.gestiona_board import read_board


class ZarzaDeGranadillaAdapterTests(unittest.TestCase):
    def test_sitex_register_keeps_planning_records_and_registered_dates(self):
        page = """
        <table><tr><th>Registro</th><th>Fecha registro</th><th>Figura</th><th>Municipio</th><th>Estado</th><th>Enlace</th></tr>
        <tr id='figura_32043'><td>CC/025/2021</td><td>27/07/2021</td><td>NNSS.ED-008</td><td>Zarza de Granadilla</td><td>Vigente</td><td><a href='/SITEX/planeamiento?ptofigura=32043'>Ver</a></td></tr>
        <tr id='figura_39819'><td>CC/022/2019</td><td>30/04/2019</td><td>NNSS.M-008</td><td>Zarza de Granadilla</td><td>Vigente</td><td><a href='/SITEX/planeamiento?ptofigura=39819'>Ver</a></td></tr>
        <tr><td>CC/999/2020</td><td>01/01/2020</td><td>OTRA</td><td>Otro municipio</td><td>Vigente</td><td><a href='/SITEX/planeamiento?ptofigura=1'>Ver</a></td></tr></table>
        """
        rows = parse_sitex_register(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_registro"], "2021-07-27")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["url"], "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=32043")

    def test_notice_capture_keeps_non_urbanism_notice_and_paginates(self):
        row_one = '''<tr><td class="class_name">Anuncio</td><td class="class_folderCode">12/2026</td><td class="class_folderName">Otros</td><td class="class_boardCategory">Anuncios</td><td class="class_description">Acta de requerimiento para declaración de herederos</td><td class="class_dateFrom">20/11/2026</td><td><a href="/preview-document/11111111-1111-4111-8111-111111111111">PDF</a></td></tr>'''
        row_two = '''<tr><td class="class_name">Bando de fiestas</td><td class="class_folderCode">13/2026</td><td class="class_folderName">Avisos</td><td class="class_boardCategory">Anuncios</td><td class="class_description">Calendario de fiestas locales</td><td class="class_dateFrom">21/11/2026</td><td><a href="/preview-document/22222222-2222-4222-8222-222222222222">PDF</a></td></tr>'''
        first = f'''<table>{row_one}</table><div class="more_results" onclick="wicketAjaxGet('/next', null, null)">más</div>'''
        second = f"<table>{row_two}</table>"
        responses = iter((first, second))
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD_URL, fetch=fake_fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        non_urbanism = next(item for item in result.anuncios if item["titulo"] == "Anuncio")
        self.assertEqual(non_urbanism["categoria"], "Anuncios")
        self.assertEqual(non_urbanism["procedimiento"], "Otros")
        self.assertEqual(non_urbanism["descripcion"], "Acta de requerimiento para declaración de herederos")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-11-20")
        self.assertEqual(requests[1].get_header("Wicket-ajax"), "true")

    def test_notice_reader_uses_the_municipal_gestiona_board(self):
        adapter = ZarzaDeGranadillaAyuntamientoAdapter("zarza-de-granadilla")
        self.assertEqual(adapter.base_url, "https://zarzadegranadilla.sedelectronica.es")
        self.assertEqual(SITEX_URL, "https://sitex.juntaex.es/SITEX/ptofiguras/ripu")


if __name__ == "__main__":
    unittest.main()
