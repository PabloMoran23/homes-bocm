"""Deterministic tests for Villagonzalo Pedernales notice capture."""

from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.adapters.villagonzalo_pedernales import VillagonzaloPedernalesAyuntamientoAdapter
from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


BOARD = "https://villagonzalopedernales.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Detalle</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def _more(href: str) -> str:
    return f'''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('{href}')">Mostrar más</button></div>'''


class VillagonzaloPedernalesNoticeTests(unittest.TestCase):
    def test_manifest_configures_all_required_capture_settings(self) -> None:
        manifest = load_yaml(Path("data/municipios/villagonzalo-pedernales/manifest.yaml"))
        self.assertEqual(manifest["codigo_ine"], "09434")
        self.assertEqual(manifest["provincia"], "Burgos")
        self.assertEqual(manifest["comunidad_autonoma"], "castilla-y-leon")
        self.assertEqual(manifest["anuncios"]["enabled"], True)
        self.assertEqual(manifest["anuncios"]["board_url"], BOARD)

    def test_reader_keeps_non_urbanism_notice_and_all_source_fields(self) -> None:
        html = _row("11111111-1111-1111-1111-111111111111", "Bando de fiestas", "Anuncios", "03/12/2026")
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bando de fiestas")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["url"], "https://villagonzalopedernales.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reader_follows_more_pages_and_unions_notice_categories(self) -> None:
        first = _row("11111111-1111-1111-1111-111111111111", "Bando de fiestas", "Anuncios", "03/12/2026") + _more("../?cursor=page2")
        second = _row("22222222-2222-2222-2222-222222222222", "Aprobación inicial del plan", "Urbanismo", "04/12/2026")
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Urbanismo"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
