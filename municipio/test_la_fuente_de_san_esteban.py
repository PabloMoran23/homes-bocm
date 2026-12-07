from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.la_fuente_de_san_esteban import parse_planning_archive
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lafuentedesanesteban.sedelectronica.es/board/"


def row(title: str, doc_id: str, published: str, category: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        + (f'<td class="class_boardCategory">{category}</td>' if category else "")
        + f'<td class="class_dateFrom">{published}</td>'
        + f'<td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'
    )


class LaFuenteDeSanEstebanNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_and_explicit_metadata(self):
        page = row("Convocatoria de empleo público", "11111111-1111-1111-1111-111111111111", "03/11/2026", "Empleo")
        [notice] = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-03")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertEqual(notice["procedimiento"], "Procedimiento municipal")
        self.assertTrue(notice["url"].startswith("https://lafuentedesanesteban.sedelectronica.es/preview-document/"))

    def test_shared_reader_visits_second_page(self):
        first = (
            '<table>' + row("Bando municipal", "11111111-1111-1111-1111-111111111111", "01/11/2026") + '</table>'
            '<a class="more_results" id="pager" href="#" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = '<ajax-response><component><![CDATA[<table>' + row(
            "Convocatoria cultural", "22222222-2222-2222-2222-222222222222", "02/11/2026"
        ) + '</table>]]></component></ajax-response>'
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertIn("/next-page", requested[1])
        self.assertEqual([a["titulo"] for a in result.anuncios], ["Bando municipal", "Convocatoria cultural"])
        self.assertFalse(result.truncated)

    def test_official_planning_archive_preserves_dates_and_documents(self):
        archive = '''<h1>Información Urbanística Municipal</h1>
        <div class="panel panel-default"><div class="panel-heading"><strong>Aprobación de Instrumentos Urbanísticos</strong></div>
        <table class="table"><tr><td><strong>Fecha</strong>: </td><td>06/02/2013</td></tr>
        <tr><td><strong>Titulo</strong>:</td><td>Documento de Información</td></tr>
        <tr><td><strong>Descripción</strong>:</td><td>Documento municipal</td></tr>
        <tr><td><strong>Tipo</strong>:</td><td>Aprobación</td></tr>
        <tr><td colspan="2"><a href="http://www.lasalina.es/docs/plan.pdf">Documento</a></td></tr></table></div>'''
        municipal = '''<h1>Urbanismo</h1><p>NORMAS URBANÍSTICAS</p>
        <p>Mayo 2014: Aprobación DEFINITIVA de Normas urbanísticas (19-Mayo-2014)</p>
        <a href="https://bocyl.jcyl.es/plan">Normas Urbanísticas Municipales en el BOCYL</a>'''
        [project] = [parse_planning_archive(archive, municipal)]
        self.assertEqual(project["fecha_aprob"], "2014-05-19")
        self.assertEqual(project["url_documento"], "https://bocyl.jcyl.es/plan")
        self.assertEqual(project["documentos"][0]["fecha"], "2013-02-06")
        self.assertEqual(project["documentos"][0]["categoria"], "Aprobación")


if __name__ == "__main__":
    unittest.main()
