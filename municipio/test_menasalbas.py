"""Deterministic tests for Menasalbas' Gestiona announcement capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.menasalbas import parse_bandos, parse_empleo
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://menasalbas.sedelectronica.es/board/"


def _row(document_id: str, title: str, description: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">42/2026</td>
    <td class="class_folderName">Anuncios</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">{description}</td>
    <td class="class_dateFrom">{date}</td></tr>
    '''


class MenasalbasGestionaTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        page = _row(
            "1b21c1c5-430d-4435-9913-bbf455f6ab80",
            "Acta de selección",
            "Acta relativa a la bolsa de empleo municipal.",
            "20/11/2026",
        )
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Acta de selección")
        self.assertEqual(record["procedimiento"], "Anuncios")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["fecha_publicacion"], "2026-11-20")
        self.assertEqual(record["url"], "https://menasalbas.sedelectronica.es/preview-document/1b21c1c5-430d-4435-9913-bbf455f6ab80")

    def test_reader_follows_more_results_and_marks_complete(self):
        first = f'''<table>{_row(
            "1b21c1c5-430d-4435-9913-bbf455f6ab80", "Bando de cortes de agua",
            "Aviso municipal.", "19/11/2026")}</table>
            <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Más</a></div>'''
        second = f'''<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>
            <component id="rows"><![CDATA[<table>{_row(
            "81a86b5f-3db5-4db4-b4b2-f9e2f5bec984", "Presupuesto general 2027",
            "Información pública del presupuesto.", "03/12/2026")}</table>]]></component></ajax-response>'''
        requested: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [BOARD, "https://menasalbas.sedelectronica.es/next"])
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Bando de cortes de agua", "Presupuesto general 2027"},
        )

    def test_bando_gallery_keeps_published_notices_and_explicit_dates(self):
        page = '''<section><div id="bandos"><h3>Bandos Municipales</h3>
            <img data-highres="images/bandos/bando-agua.jpg"
                 data-caption="Bando Municipal 10-Abril-2023 | En vigor">
            <img data-highres="images/bandos/aviso-navidad.jpg"
                 data-caption="Aviso Municipal Navidad-2018 | En vigor">
            </div></section>'''
        records = parse_bandos(page)
        self.assertEqual(len(records), 2)
        dated, undated = records
        self.assertEqual(dated["fecha_publicacion"], "2023-04-10")
        self.assertEqual(dated["categoria"], "Bando Municipal")
        self.assertEqual(dated["url"], "https://www.menasalbas.es/images/bandos/bando-agua.jpg")
        self.assertNotIn("fecha_publicacion", undated)
        self.assertEqual(undated["descripcion"], "Aviso Municipal Navidad-2018 | En vigor")

    def test_public_employment_page_keeps_notice_date_and_attachments(self):
        page = '''<div class="news-w3ls">
            <div><p class="news-agileits2">16 de Octubre 2026</p></div>
            <div><h3><a href="#">Cuidador del aula</a></h3>
            <p class="news-agileits3">Plazo de solicitudes de 10 días hábiles.</p>
            <a href="documentos/empleo/bases.pdf">Bases PDF</a>
            <a href="documentos/empleo/instancia.pdf">Instancia PDF</a></div>
            </div>'''
        records = parse_empleo(page)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["fecha_publicacion"], "2026-10-16")
        self.assertEqual(record["categoria"], "Ofertas de Empleo Público")
        self.assertEqual(record["url_documento"], "https://www.menasalbas.es/documentos/empleo/bases.pdf")
        self.assertEqual(len(record["adjuntos"]), 2)


if __name__ == "__main__":
    unittest.main()
