import unittest
from urllib.request import Request

from municipio.adapters.macotera import MacoteraAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://macotera.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Certificados o Informes</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">17/12/2024</td></tr>'''


class MacoteraAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        document_id = "6592606b-6b94-4f11-8bfc-53da9fc5d4ac"
        html = _row(document_id, "Listado definitivo candidatos a tribunal del jurado", "Anuncios")
        records = parse_rows(html, "https://macotera.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertIn("tribunal del jurado", records[0]["titulo"])
        self.assertEqual(records[0]["fecha_publicacion"], "2024-12-17")

    def test_shared_reader_visits_all_pages(self):
        first = (_row("6592606b-6b94-4f11-8bfc-53da9fc5d4ac", "Aviso", "Anuncios")
                 + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null,null)\">Mostrar más</a>")
        second = _row("02b2cd14-6c8c-4c7f-8fc7-279610e03930", "Reglamento", "Normativa")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://macotera.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")

    def test_planning_archive_metadata_and_stable_ids(self):
        html = '''<div>Código INE: 37174</div><div>Listado de Documentos</div><table>
        <tr><th>Título</th></tr><tr>
        <td class="textoTabla">PU</td><td class="textoTabla">NUM</td>
        <td class="textoTablaN">19/11/2013</td><td class="textoTabla">25/07/2013</td>
        <td class="textoTablaIzquierda">MODIFICACIÓN PUNTUAL Nº 5 DE LAS NUM</td>
        <td><a href="/PlanPublica/openDocuIndice.do?cDocId=290013">Abrir</a>
        <a href="/PlanPublica/ldoc_files.do?cDocId=290013">Ficheros</a></td></tr></table>'''
        records = MacoteraAyuntamientoAdapter.parse_projects(html)
        self.assertEqual(records[0]["id"], "macotera-plau-290013")
        self.assertEqual(records[0]["fecha_publicacion"], "2013-11-19")
        self.assertEqual(records[0]["fecha_aprob"], "2013-07-25")
        self.assertTrue(records[0]["url_documento"].startswith("https://servicios.jcyl.es/"))


if __name__ == "__main__":
    unittest.main()
