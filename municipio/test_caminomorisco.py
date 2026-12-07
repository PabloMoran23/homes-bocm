"""Deterministic tests for Caminomorisco's official sources."""
import unittest
from urllib.request import Request

from municipio.adapters.caminomorisco import SITEX_URL, parse_bandomovil_page, parse_planning_record
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Ayudas y Subvenciones") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">19/03/2026</td></tr>'
    )


class CaminomoriscoAdapterTests(unittest.TestCase):
    def test_planning_record_preserves_official_dates_and_documents(self):
        html = """
        <h1>PROYECTO DE DELIMITACION DE SUELO URBANO : PEDANIA DE CAMINOMORISCO</h1>
        <table><tr><th>Ámbito territorial</th><td>Caminomorisco</td></tr>
        <tr><th>Estado</th><td>Vigente</td></tr><tr><th>Referencia</th><td>PDSU</td></tr></table>
        <p>Fecha AD 24/01/1986 Fecha de depósito Nº de depósito Fecha de publicación AD 05/02/1986 Diario de publicación AD BOP</p>
        <a href="/SITEX/ptofiguras/downloaddocumento/1100">Memoria justificativa</a>
        <a href="/SITEX/ptofiguras/downloaddocumento/1629">Memoria informativa</a>
        """
        record = parse_planning_record(html, SITEX_URL)
        self.assertEqual(record["codigo_ine"], "10041")
        self.assertEqual(record["fecha_aprob"], "1986-01-24")
        self.assertEqual(record["fecha_publicacion"], "1986-02-05")
        self.assertEqual(len(record["documentos"]), 2)

    def test_shared_gestione_reader_collects_non_urbanism_notice_across_pages(self):
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo") + '</table>'
            '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA[' + _row(
                "00000000-0000-0000-0000-000000000002", "Ayuda deportiva", "Subvenciones"
            ) + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        fetched: list[str] = []

        def fake_fetch(request: Request) -> str:
            fetched.append(request.full_url)
            return first if len(fetched) == 1 else second

        result = read_board(
            "https://caminomorisco.sedelectronica.es/board/",
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(fetched), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-19")

    def test_bandomovil_page_preserves_non_urbanism_archive_metadata(self):
        html = """
        <ul class="post-list"><li><a href="/caminomorisco/1682780/1"><div class="post">
        <div class="post-category"><h3>PLAN MUNICIPAL INUNDACIONES</h3></div>
        <div class="post-publication">18-Noviembre-2026 08:52</div><span class="badge">Info General</span>
        <div class="comunicadobody">Jornada municipal.<ul class="adjuntos"><li><img src="/userFiles/aviso.pdf"></li></ul></div>
        </div></a></li></ul>
        """
        rows = parse_bandomovil_page(html, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-18")
        self.assertEqual(rows[0]["categoria"], "Info General")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].endswith("/userFiles/aviso.pdf"))


if __name__ == "__main__":
    unittest.main()
