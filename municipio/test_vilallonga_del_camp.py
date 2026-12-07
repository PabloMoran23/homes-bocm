"""Deterministic tests for the Vilallonga del Camp municipal adapter."""
from __future__ import annotations

import unittest
from html import escape
from urllib.request import Request

from municipio.adapters.vilallonga_del_camp import parse_etauler, parse_projects
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://vilallongadelcamp.eadministracio.cat/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procediment</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Descripció</td>
      <td class="class_dateFrom">04/12/2026</td>
    </tr>'''


def _page(doc_id: str, title: str, more: bool) -> str:
    control = ('<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'../?page=2\')">Mostrar més</a></div>' if more else '')
    return f'<table>{_row(doc_id, title)}</table>{control}'


class VilallongaPlanningTests(unittest.TestCase):
    def test_project_parser_keeps_municipal_rpuc_records_and_metadata(self):
        records = parse_projects({"llistat": [
            {"codi": "250404", "municipi": "Vilallonga del Camp", "instrumentca": "POUM", "tema": "Pla d'ordenació", "data": "2015-05-04 00:00:00.0", "vigencia": "SI", "nomComplet": "2008 / 000001 / T"},
            {"codi": "999", "municipi": "Una altra població", "tema": "No incluir"},
        ]})
        self.assertEqual(len(records), 1)
        self.assertIsNone(records[0]["fecha_publicacion"])
        self.assertEqual(records[0]["data_rpuc"], "2015-05-04")
        self.assertEqual(records[0]["rpuc_codigo"], "250404")
        self.assertTrue(records[0]["url_documento"].startswith("https://"))

    def test_etauler_archive_parser_keeps_non_urbanism_and_original_classification(self):
        records = parse_etauler({"edictes": [{
            "id_edicte": "235410", "titol": "Prova teòrica plaça auxiliar administratiu",
            "descripcio": "Resultat del procés selectiu", "data_publicacio": "2020-01-09",
            "data_retirada": "2020-02-19", "tags": ["HISTORIC"],
            "classificacions": [{"concepte": "Matèries", "categoria": "Ocupació", "subcategoria": None, "tipus": 2}],
        }]})
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2020-01-09")
        self.assertIn("Ocupació", records[0]["categoria"])
        self.assertTrue(records[0]["id"].startswith("etauler-4316650006-"))


class VilallongaBoardPaginationTests(unittest.TestCase):
    def test_shared_gestiona_reader_collects_multiple_pages_and_all_categories(self):
        calls = []
        first_id = "cbd499ff-5720-4270-b7c6-15cb5e689a18"
        second_id = "786eb0fd-8d6f-433d-9b31-4e2dcb58692a"

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return _page(first_id, "Padró fiscal", True)
            contents = _page(second_id, "Anunci d'ocupació", False)
            return (f'<ajax-response><component id="rows">{escape(contents)}</component>'
                    '<component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component></ajax-response>')

        result = read_board(
            "https://vilallongadelcamp.eadministracio.cat/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Padró fiscal", {row["titulo"] for row in result.anuncios})
        self.assertIn("Anunci d'ocupació", {row["titulo"] for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
