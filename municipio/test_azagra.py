import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.azagra import AzagraAyuntamientoAdapter, SIUN_PLAN_ID


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td></tr>'''


class AzagraAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo", "03/12/2026")
        rows = parse_rows(html, "https://azagra.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")

    def test_shared_reader_visits_all_exposed_pages(self):
        first = '''<table>''' + _row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios", "03/12/2026") + '''</table>
        <a class="more_results" onclick="wicketAjaxGet('../?page=2')">Más publicaciones</a>'''
        second = "<table>" + _row("22222222-2222-4222-8222-222222222222", "Bases de ayuda", "Subvenciones", "02/12/2026") + "</table>"
        pages = iter((first, second))
        result = read_board("https://azagra.sedelectronica.es/board/", fetch=lambda request: next(pages), sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Aviso municipal", "Bases de ayuda"})

    def test_siun_plan_requires_matching_official_current_record(self):
        detail = {
            "idInstrumento": SIUN_PLAN_ID, "denominacion": "HOMOLOGACIÓN PLAN MUNICIPAL",
            "vigencia": True, "planGeneralVigente": True, "fechaDefinitiva": "2010-03-05T00:00:00",
            "instrumentosAgentes": [{"persona": {"nombre": "AYUNTAMIENTO AZAGRA"}}],
            "instrumentosDocumentos": [{"denominacion": "Memoria", "rutaFichero": "https://administracionelectronica.navarra.es/SIUN_Consulta/plan.pdf"}],
        }
        row = AzagraAyuntamientoAdapter.parse_plan(detail)[0]
        self.assertEqual(row["fecha_aprob"], "2010-03-05")
        self.assertEqual(row["lat"], None)
        detail["planGeneralVigente"] = False
        with self.assertRaises(ValueError):
            AzagraAyuntamientoAdapter.parse_plan(detail)


if __name__ == "__main__":
    unittest.main()
