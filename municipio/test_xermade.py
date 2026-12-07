import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.xermade import XermadeAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://concelloxermade.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedemento municipal</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">' + date + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class XermadeBoardTests(unittest.TestCase):
    def setUp(self):
        self.adapter = XermadeAyuntamientoAdapter("xermade")

    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        html = "<table>" + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de selección de persoal",
            "Anuncios",
            "01/12/2026",
        ) + "</table>"

        with patch(
            "municipio.adapters.xermade.read_board",
            side_effect=lambda url: read_board(url, fetch=lambda request: html, delay_s=0),
        ):
            result = self.adapter.read_anuncios(BOARD)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de selección de persoal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["url"], "https://concelloxermade.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_more_results_and_keeps_union(self):
        first = (
            "<table>"
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria", "Anuncios", "01/12/2026")
            + '</table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?page=2\')">Mostrar máis</button></div>'
        )
        second = "<table>" + _row(
            "22222222-2222-4222-8222-222222222222",
            "Aprobación de acta de pleno",
            "Órganos de goberno",
            "02/12/2026",
        ) + "</table>"
        pages = [first, second]
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return pages.pop(0)

        with patch(
            "municipio.adapters.xermade.read_board",
            side_effect=lambda url: read_board(url, fetch=fetch, delay_s=0),
        ):
            result = self.adapter.read_anuncios(BOARD)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatoria", "Aprobación de acta de pleno"
        ])


if __name__ == "__main__":
    unittest.main()
