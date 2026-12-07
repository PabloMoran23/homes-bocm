"""Deterministic tests for Lourenzá's Gestiona notice board contract."""
from __future__ import annotations

import unittest
from pathlib import Path

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


BOARD = "https://concellodelourenza.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, description: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://concellodelourenza.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Bandos Servicios Sociales</td>
      <td class="class_boardCategory">Bandos</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class LourenzaNoticeTests(unittest.TestCase):
    def test_manifest_uses_official_shared_gestiona_board(self):
        manifest = load_yaml(Path(__file__).resolve().parents[1] / "data/municipios/lourenza/manifest.yaml")
        self.assertEqual(manifest["codigo_ine"], "27027")
        self.assertEqual(manifest["provincia"], "Lugo")
        self.assertEqual(manifest["comunidad_autonoma"], "galicia")
        self.assertEqual(manifest["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertNotIn("lector", manifest["anuncios"])

    def test_non_urbanism_notice_is_preserved(self):
        notice = _row("11111111-1111-4111-8111-111111111111", "Bando termalismo 2027 Imserso", "BANDO TERMALISMO SOCIAL ANO 2027", "05/11/2026")
        html = f'<table><tbody>{notice}</tbody></table>'
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        row = result.anuncios[0]
        self.assertEqual(row["titulo"], "Bando termalismo 2027 Imserso")
        self.assertEqual(row["categoria"], "Bandos")
        self.assertEqual(row["procedimiento"], "Bandos Servicios Sociales")
        self.assertEqual(row["fecha_publicacion"], "2026-11-05")
        self.assertTrue(row["url"].startswith("https://"))

    def test_reader_follows_additional_pages_and_returns_union(self):
        first_row = _row("11111111-1111-4111-8111-111111111111", "Bando termalismo 2027 Imserso", "Bando social", "05/11/2026")
        second_row = _row("22222222-2222-4222-8222-222222222222", "Publicación padrón", "Anuncio padrón", "03/12/2026")
        first = f'''<table><tbody>{first_row}</tbody></table>
          <a class="more_results" onclick="wicketAjaxGet('/next',null)">Mostrar más</a>'''
        pages = {"https://concellodelourenza.sedelectronica.gal/board/": first,
                 "https://concellodelourenza.sedelectronica.gal/next": f"<table><tbody>{second_row}</tbody></table>"}
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return pages[request.full_url]

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(seen, [BOARD, "https://concellodelourenza.sedelectronica.gal/next"])


if __name__ == "__main__":
    unittest.main()
