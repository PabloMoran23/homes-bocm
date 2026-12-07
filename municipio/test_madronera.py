import unittest

from municipio.adapters.madronera import EXPECTED_TITLE, parse_planning_record
from municipio.gestiona_board import parse_rows, read_board


def _row(document_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<a href="/preview-document/' + document_id + '">Documento</a></tr>'
    )


class MadroneraAdapterTests(unittest.TestCase):
    def test_planning_record_has_explicit_dates_and_official_documents(self):
        html = """<h1>Madroñera</h1><h2>INFORMACIÓN GENERAL</h2>
        <p>Figura urbanística</p><p>Modificación puntual nº 10 de las Normas
        Subsidiarias de Planeamiento Municipal, consistente en modificar los
        artículos 69, 71, 175, 180, 182, 183 y 186, referentes a las
        determinaciones de uso y aprovechamiento urbanístico del suelo no
        urbanizable</p><p>Estado Vigente</p><p>Fecha AD 24/09/2015</p>
        <p>Fecha de publicación AD 29/06/2016</p>
        <a href="https://doe.juntaex.es/pdfs/doe/2015/590o/15081025.pdf">Información pública de la aprobación inicial en DOE</a>
        <a href="https://doe.juntaex.es/pdfs/doe/2016/1240o/16060928.pdf">Publicación en DOE de la aprobación definitiva</a>"""
        row = parse_planning_record(html)
        self.assertEqual(row["titulo"], EXPECTED_TITLE)
        self.assertEqual(row["fecha_aprob"], "2015-09-24")
        self.assertEqual(row["fecha_publicacion"], "2016-06-29")
        self.assertEqual(len(row["documentos"]), 2)

    def test_non_urbanism_notice_is_not_filtered(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Oficio de remisión", "Anuncios")
        rows = parse_rows(html, "https://madronera.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["titulo"], "Oficio de remisión")

    def test_shared_reader_follows_multiple_pages(self):
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios")
            + '</tbody></table><div id="pager"><a class="more_results" '
            "onclick=\"wicketAjaxGet('/more')\">Mostrar más</a></div>"
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Otra publicación", "Normativa")
            + ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://madronera.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")


if __name__ == "__main__":
    unittest.main()
