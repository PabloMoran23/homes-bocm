"""Deterministic tests for the Boborás Gestiona notice board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.boboras import BoborasAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://boboras.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + "</td>"
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class BoborasBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self):
        doc_id = "48b3de62-f487-413b-bfa9-5f4ff53558b8"
        page = '<table>' + _row(doc_id, "Cifras de electores", "Padrón Municipal de Habitantes", "11/11/2026") + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Cifras de electores")
        self.assertEqual(notice["procedimiento"], "Padrón Municipal de Habitantes")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-11")
        self.assertTrue(notice["url"].startswith("https://boboras.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_and_deduplicates(self):
        doc1 = "48b3de62-f487-413b-bfa9-5f4ff53558b8"
        doc2 = "f65e1483-3e54-430b-9dea-e40deb8ef546"
        first = (
            '<table>' + _row(doc1, "Edicto", "Procedemento Xenérico", "25/11/2026") + "</table>"
            '<a id="pager" class="more_results" href="#" '
            "onclick=\"wicketAjaxGet('/next-page')\">Mostrar máis</a>"
        )
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA[<table>"
            + _row(doc2, "Convocatoria de emprego", "Emprego Público", "24/11/2026")
            + "</table>]]></component><component id=\"pager\"><![CDATA["
            '<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        requests = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Edicto", "Convocatoria de emprego"])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertEqual(len(requests), 2)

    def test_pxom_inventory_preserves_distinct_official_documents(self):
        html = """
        <h1>Plan Xeral de Ordenación Municipal de Boborás</h1>
        <a href="http://boboras.gal/archivos/normas.pdf">Normas urbanísticas</a>
        <a href="https://boboras.gal/archivos/planos.pdf">Plano N1</a>
        <a href="https://example.invalid/archivos/outside.pdf">External</a>
        """
        rows = BoborasAyuntamientoAdapter.parse_pxom(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "32013")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual([doc["titulo"] for doc in rows[0]["documentos"]], ["Normas urbanísticas", "Plano N1"])
        self.assertTrue(all(doc["url"].startswith("https://boboras.gal/archivos/") for doc in rows[0]["documentos"]))


if __name__ == "__main__":
    unittest.main()
