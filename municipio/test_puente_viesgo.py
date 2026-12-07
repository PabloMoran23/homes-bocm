"""Deterministic tests for Puente Viesgo's official notice capture."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/4</td>
      <td class="class_folderName">Bando</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Consulta pública</td>
      <td class="class_dateFrom">03/11/2026</td>
      <td class="class_endDate">09/12/2026</td>
    </tr>'''


class PuenteViesgoBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        html = _row(
            "27266206-d0be-4413-b93c-e12cdf089d08",
            "Bando Convocatoria Ayudas al Estudio 2026",
            "Ayudas y Subvenciones",
        )
        result = read_board(
            "https://puenteviesgo.sedelectronica.es/board/",
            fetch=lambda request: html,
            sleep=lambda _: None,
        )

        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertIn("Ayudas al Estudio", notice["titulo"])
        self.assertEqual(notice["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(notice["procedimiento"], "Bando")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-03")
        self.assertEqual(notice["fecha_fin"], "2026-12-09")
        self.assertTrue(notice["url"].startswith("https://puenteviesgo.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = _row(
            "27266206-d0be-4413-b93c-e12cdf089d08",
            "Bando Convocatoria Ayudas al Estudio 2026",
            "Ayudas y Subvenciones",
        ) + '''<a class="more_results" onclick="wicketAjaxGet('/board/more?id=1')">Mostrar más</a>'''
        second = (
            _row(
                "2e185b09-08a0-41c1-a512-0a92fcf3e6a5",
                "Anuncio de aprobación del presupuesto",
                "Hacienda",
            )
            + _row(
                "27266206-d0be-4413-b93c-e12cdf089d08",
                "Bando Convocatoria Ayudas al Estudio 2026",
                "Ayudas y Subvenciones",
            )
        )
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://puenteviesgo.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["documento_id"] for notice in result.anuncios},
            {"27266206-d0be-4413-b93c-e12cdf089d08", "2e185b09-08a0-41c1-a512-0a92fcf3e6a5"},
        )


if __name__ == "__main__":
    unittest.main()
