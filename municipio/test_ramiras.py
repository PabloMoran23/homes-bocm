from __future__ import annotations

import unittest

from municipio.adapters.ramiras import (
    MUNICIPAL_BANDOS,
    SEDE_BOARD,
    RamirasAyuntamientoAdapter,
    parse_municipal_bandos,
    parse_sede_board,
)


def _board_row(doc_id: str, title: str, category: str, procedure: str, description: str, published: str) -> str:
    return f"""<tr>
      <td class="class_name"><a class="gIconLink" href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">A-17/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>"""


def _board_page(rows: str, next_url: str | None = None) -> str:
    next_link = f'<a class="next" href="{next_url}">Seguinte</a>' if next_url else ""
    return f"""<html><table class="AdvertisementBoardListPanel"><tbody>{rows}</tbody></table>{next_link}</html>"""


class RamirasAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = _board_page(_board_row(
            "b73074ea-a39c-4bb9-a03c-38a5418ce5ea",
            "068-RAMIRÁS", "Anuncios", "Padrón Municipal de Habitantes",
            "Cifras Censo Electoral Novembro 2026", "10/11/2026",
        ))
        rows = parse_sede_board(html)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Padrón Municipal de Habitantes")
        self.assertEqual(row["descripcion"], "Cifras Censo Electoral Novembro 2026")
        self.assertEqual(row["fecha_publicacion"], "2026-11-10")
        self.assertEqual(row["url"], "https://ramiras.sedelectronica.gal/preview-document/b73074ea-a39c-4bb9-a03c-38a5418ce5ea")

    def test_read_anuncios_follows_all_exposed_pages_and_unions_sources(self):
        second_url = SEDE_BOARD + "?page=2"
        first = _board_page(_board_row(
            "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Notice 1", "Anuncios", "X", "One", "01/11/2026"
        ), second_url)
        second = _board_page(_board_row(
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Notice 2", "Orzamento", "Budget", "Two", "02/11/2026"
        ))
        municipal = '<html><div class="section-content"><h2>BANDOS E ANUNCIOS</h2></div></html>'
        pages = {SEDE_BOARD: first, second_url: second, MUNICIPAL_BANDOS: municipal}
        visited: list[str] = []

        def fetch(url: str) -> str:
            visited.append(url)
            return pages[url]

        result = RamirasAyuntamientoAdapter("ramiras", {"fetch": fetch}).read_anuncios(SEDE_BOARD)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [SEDE_BOARD, second_url, MUNICIPAL_BANDOS])

    def test_municipal_bandos_links_all_attachments_for_an_entry(self):
        html = """<html><div class="section-content"><h2>BANDOS E ANUNCIOS</h2></div>
        <div class="section-content"><h2>Proceso selectivo</h2>
        <p>Convocatoria de emprego público</p>
        <a href="/wp-content/uploads/go-x/base.pdf">Bases</a>
        <a href="/wp-content/uploads/go-x/instancia.pdf">Instancia</a></div></html>"""
        rows = parse_municipal_bandos(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Proceso selectivo")
        self.assertEqual(rows[0]["descripcion"], "Convocatoria de emprego público Bases Instancia")
        self.assertEqual(len(rows[0]["adjuntos"]), 2)
        self.assertTrue(all(a["url"].startswith("https://www.concelloderamiras.gal/") for a in rows[0]["adjuntos"]))


if __name__ == "__main__":
    unittest.main()
