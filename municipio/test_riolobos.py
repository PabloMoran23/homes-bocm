"""Deterministic tests for Riolobos sources and shared Gestiona pagination."""
import unittest
from urllib.parse import urlparse

from municipio.adapters.riolobos import RiolobosAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">{title}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def _page(row: str, next_page: bool = False) -> str:
    more = '<div class="more_results" id="id1c"><button onclick="wicketAjaxGet(\'../?x=next\')">Mostrar más</button></div>' if next_page else ""
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{more}'


class RiolobosAdapterTests(unittest.TestCase):
    def test_notice_capture_keeps_non_urbanism_and_paginates(self):
        first = _page(_row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo temporal", "Empleo", "03/12/2026"), True)
        second = _page(_row("22222222-2222-4222-8222-222222222222", "Aprobación de padrón", "Hacienda", "02/12/2026"))
        pages = iter((first, second))
        result = read_board("https://riolobos.sedelectronica.es/board/", fetch=lambda request: next(pages), sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertTrue(all(urlparse(row["url"]).scheme == "https" for row in result.anuncios))

    def test_sitex_record_has_documented_date_and_official_attachments(self):
        page = '''<h1>Riolobos Proyecto de Delimitación de Suelo Urbano</h1>
        <p>PROYECTO DE DELIMITACION DE SUELO URBANO Estado Vigente
        17/06/1983 Aprobación Definitiva</p>
        <a download="Memoria informativa - c155i.pdf" href="/SITEX/ptofiguras/downloaddocumento/1701">PDF</a>'''
        rows = RiolobosAyuntamientoAdapter.parse_planning(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "1983-06-17")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/1701")


if __name__ == "__main__":
    unittest.main()
