import unittest
from urllib.request import Request

from municipio.adapters.boveda import DETAIL_URL, parse_project_detail
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://test.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">1/2026</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BovedaTests(unittest.TestCase):
    def test_planning_record_keeps_only_documented_dates_and_links(self):
        page = """
        <h2>Datos do plan ou programa na base de datos</h2>
        <p>Nome Plan xeral de ordenación muncipal do Concello de Bóveda</p>
        <p>Tipoloxías Plan Xeral de Ordenación Municipal</p>
        <p>Código 0490/2008</p><p>Expediente 2010AAE0149</p>
        <p>Órgano promotor Concello de Bóveda</p><p>Estado: En curso</p>
        <p>Data de inicio do período de consulta 27/07/2010</p>
        <p>Data de remate do período de consulta 26/08/2010</p>
        <a href="/inicio.pdf">Documento de inicio 21/02/2008</a>
        <a href="/addenda.pdf">Addenda ó documento de inicio 21/07/2010</a>
        <a href="/referencia.pdf">Documento de referencia 10/09/2010</a>
        """
        row = parse_project_detail(page)[0]
        self.assertEqual(row["url"], DETAIL_URL)
        self.assertEqual(row["fecha_publicacion"], None)
        self.assertEqual(row["fecha_inicio_consulta"], "2010-07-27")
        self.assertEqual(len(row["documentos"]), 3)
        self.assertTrue(all(doc["url"].startswith("https://") for doc in row["documentos"]))

    def test_gestiona_non_urbanism_notice_and_pagination(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria bolsa SAF", "Emprego Público", "05/11/2026")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null)\">Mostrar más</a>"
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("00000000-0000-0000-0000-000000000002", "Anuncio de obras", "Anuncios", "03/11/2026")
            + '</table>'
        )
        visited = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(
            "https://test.sedelectronica.es/board/",
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Emprego Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-05")
        self.assertEqual(len(visited), 2)


if __name__ == "__main__":
    unittest.main()
