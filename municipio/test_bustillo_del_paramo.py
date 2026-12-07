import unittest
from unittest.mock import patch

from municipio.adapters.bustillo_del_paramo import BustilloDelParamoAdapter, parse_planning
from municipio.gestiona_board import read_board


class BustilloDelParamoTests(unittest.TestCase):
    def test_planning_page_produces_explicit_dates_and_official_documents(self):
        html = '''<h1>NORMAS URBANÍSTICAS MUNICIPALES: APROBACIÓN DEFINITIVA</h1>
        Con fecha 12-12-2012 se publica la aprobación definitiva; ratificadas
        en Sesión Plenaria Municipal del 21-06-2012.
        <a href="/normas.pdf">Normativa Urbanística Municipio de Bustillo del Páramo</a>
        <a href="/catalogo.pdf">Catálogo Definitivo del Municipio</a>'''
        row = parse_planning(html)[0]
        self.assertEqual(row["fecha_aprobacion"], "2012-06-21")
        self.assertEqual(row["fecha_publicacion"], "2012-12-12")
        self.assertEqual(row["url"], "https://www.aytobustillodelparamo.es/normas.pdf")

    def test_shared_reader_walks_multiple_notice_pages(self):
        first = '''<table><tr><td class="class_name">Aulas de Deporte y Salud</td></tr></table>
        <a class="more_results" onclick="wicketAjaxGet('?page=two')">Más</a>'''
        second = '''<table><tr><td class="class_name">Publicidad del Plan de Ocupabilidad</td></tr></table>'''
        calls = []
        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://aytobustillodelparamo.sedelectronica.es/board/",
                            fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(any(a["titulo"].startswith("Publicidad del Plan") for a in result.anuncios))

    def test_adapter_uses_board_reader_without_subject_filter(self):
        adapter = BustilloDelParamoAdapter("bustillo-del-paramo")
        expected = object()
        with patch("municipio.adapters.bustillo_del_paramo.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios("https://example.org/board/"), expected)
            reader.assert_called_once()


if __name__ == "__main__":
    unittest.main()
