from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">91/2023</td>
      <td class="class_folderName">Liquidación</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Notice description</td>
      <td class="class_dateFrom">04/12/2026</td>
    </tr>'''


def _page(row: str, more_url: str | None = None) -> str:
    more = (
        f'<div id="pager"><a class="more_results" '
        f'onclick="wicketAjaxGet(\'{more_url}\')">Más publicaciones</a></div>'
        if more_url else ""
    )
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{more}'


class VianaDeCegaNoticeReaderTests(unittest.TestCase):
    def test_manifest_uses_official_gestiona_board_and_required_flags(self):
        path = Path(__file__).resolve().parents[1] / "data/municipios/viana-de-cega/manifest.yaml"
        manifest = load_yaml(path)
        self.assertEqual(manifest["codigo_ine"], "47193")
        self.assertEqual(manifest["anuncios"]["board_url"], "https://vianadecega.sedelectronica.es/board/")
        self.assertTrue(manifest["anuncios"]["enabled"])
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_reader_collects_non_urbanism_notice_across_pages(self):
        first = _page(
            _row("11111111-1111-4111-8111-111111111111", "COEFICIENTES IIVTNU", "Anuncios"),
            "/next-page",
        )
        second = _page(_row("22222222-2222-4222-8222-222222222222", "ELECTORES VIANA DE CEGA"))
        responses = iter((first, second))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(
            "https://vianadecega.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://vianadecega.sedelectronica.es/preview-document/"))
        self.assertEqual(requests[1].full_url, "https://vianadecega.sedelectronica.es/next-page")


if __name__ == "__main__":
    unittest.main()
