from __future__ import annotations

import unittest

from municipio.adapters.san_amaro import PLANNING_URL, parse_planning
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://sanamaro.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">69/2026</td>
      <td class="class_folderName">Padrón Municipal de Habitantes</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">16/11/2026</td>
    </tr>'''


def _page(row: str, next_url: str | None = None) -> str:
    more = (f'<a class="more_results" onclick="wicketAjaxGet(\'{next_url}\')">Mostrar más</a>'
            if next_url else "")
    return f'<table class="AdvertisementBoardListPanel"><tbody>{row}</tbody></table>{more}'


class SanAmaroTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_wicket_pages(self) -> None:
        first = _page(_row("dc98cf80-e22a-4f05-9b1e-eda9f116cceb", "Censo pechado 01.10.2026"), "?ajax=2")
        second = ('<ajax-response>' + _page(
            _row("d29ddd47-a5a7-4366-a1b3-f25d9841d4d1", "LISTA DEFINITIVA CANDIDATOS A JURADO"),
            "?ajax=3") + '</ajax-response>')
        third = ('<ajax-response>' + _page(
            _row("61345678-a5a7-4366-a1b3-f25d9841d4d1", "Bando de festas locais"))
            + '</ajax-response>')
        responses = iter((first, second, third))

        result = read_board(
            "https://sanamaro.sedelectronica.gal/board/",
            delay_s=0,
            max_clicks=5,
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )

        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.anuncios[0]["titulo"], "Censo pechado 01.10.2026")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Padrón Municipal de Habitantes")
        self.assertEqual(result.anuncios[0]["url"], "https://sanamaro.sedelectronica.gal/preview-document/dc98cf80-e22a-4f05-9b1e-eda9f116cceb")

    def test_parses_xunta_planning_entry_and_links(self) -> None:
        body = '''<p><strong>Plan básico municipal do Concello de San Amaro (Ourense)</strong></p>
        <div><ul>
          <li><a href="https://www.xunta.gal/dog/Publicados/2025/20251016/AnuncioG0765-031025-0002_gl.html">Anuncio de información pública (DOG) 16/10/2025</a></li>
          <li>Prazo: 2 meses</li>
          <li><a href="https://descargas.xunta.es/d9862627-d09e-409b-a6df-32300ff74c021760596668258">Documentación</a></li>
        </ul></div>'''
        rows = parse_planning(body)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-10-16")
        self.assertEqual(rows[0]["url"], PLANNING_URL)
        self.assertEqual(rows[0]["url_anuncio"], "https://www.xunta.gal/dog/Publicados/2025/20251016/AnuncioG0765-031025-0002_gl.html")
        self.assertIsNone(rows[0]["lat"])
        self.assertIsNone(rows[0]["lon"])


if __name__ == "__main__":
    unittest.main()
