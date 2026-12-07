"""Deterministic tests for Bande's shared Gestiona notice-board setup."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


MANIFEST = Path(__file__).resolve().parents[1] / "data" / "municipios" / "bande" / "manifest.yaml"
BOARD = "https://concellobande.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">{doc_id[:4]}/2026</td><td class="class_folderName">Procedemento municipal</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicación oficial</td>
<td class="class_dateFrom">{date}</td></tr>'''


class BandeBoardTests(unittest.TestCase):
    def test_manifest_uses_shared_gestiona_reader(self) -> None:
        manifest = load_yaml(MANIFEST)
        self.assertEqual(manifest["codigo_ine"], "32006")
        self.assertEqual(manifest["provincia"], "Ourense")
        self.assertEqual(manifest["comunidad_autonoma"], "galicia")
        self.assertEqual(manifest["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_non_urbanism_notice_and_second_page_are_kept(self) -> None:
        first_id = "058bdbd8-4f0f-49ba-9a0e-b2434cafcbe0"
        second_id = "076c0bd4-fa6c-44cc-95d2-7729590ea192"
        initial = f'''<table class="AdvertisementBoardListPanel"><tbody>
{_row(first_id, "Programa Garantía Xuvenil 2026", "Axudas e Subvencións", "08/09/2026")}
</tbody></table><a class="more_results" href="#" onclick="wicketAjaxGet('?page=2')">Máis</a>'''
        second = f'''<ajax-response><component id="id1"><![CDATA[{_row(second_id, "Publicación BOP Aprobacion definitiva orzamento 2026", "Orzamento", "01/06/2026")}]]></component></ajax-response>'''
        calls: list[Request] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request)
            return initial if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        by_title = {row["titulo"]: row for row in result.anuncios}
        non_urbanism = by_title["Programa Garantía Xuvenil 2026"]
        self.assertEqual(non_urbanism["categoria"], "Axudas e Subvencións")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-09-08")
        self.assertIn("/preview-document/", non_urbanism["url"])
        self.assertEqual(by_title["Publicación BOP Aprobacion definitiva orzamento 2026"]["categoria"], "Orzamento")


if __name__ == "__main__":
    unittest.main()
