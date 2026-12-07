from __future__ import annotations

import unittest

from municipio.adapters.palomeque import (
    BANDOS, BOARD, EMPLOYMENT_INDEX, EMPLOYMENT_LISTS, PalomequeAyuntamientoAdapter, _date,
)
from municipio.gestiona_board import BoardResult


def category_page(rows: str, pagination: str = "") -> str:
    return f'''<html><table><tbody>{rows}</tbody></table><div class="pagination">{pagination}</div></html>'''


class PalomequeBoardTests(unittest.TestCase):
    def test_two_digit_source_date_is_iso(self):
        self.assertEqual(_date("26/09/19"), "2019-09-26")

    def test_reads_non_urbanism_notice_and_all_archive_pages(self):
        page1 = category_page(
            '<tr><td class="list-title"><a href="/ayuntamiento/bandos/1">Aviso de corte de agua 03/04/2025</a></td></tr>',
            '<a class="pagenav" href="/ayuntamiento/bandos?start=15">2</a>')
        page2 = category_page(
            '<tr><td class="list-title"><a href="/ayuntamiento/bandos/2">Anuncio de información pública 04/04/2025</a></td></tr>')
        pages = {
            BOARD: '<div itemprop="articleBody"><p><a href="/images/notices/pliego.pdf">Pliego municipal</a></p></div>',
            BANDOS: page1,
            BANDOS + '?start=15': page2,
            EMPLOYMENT_INDEX: '<div itemprop="articleBody"></div>',
            EMPLOYMENT_LISTS[0][0]: '<div itemprop="articleBody"></div>',
            EMPLOYMENT_LISTS[1][0]: '<div itemprop="articleBody"></div>',
            'https://ayuntamientodepalomeque.es/ayuntamiento/bandos/1': '<h2 itemprop="headline">Aviso de corte de agua 03/04/2025</h2><div itemprop="articleBody"><p>Aviso de suministro.</p><a href="/images/aviso.pdf">Aviso</a></div>',
            'https://ayuntamientodepalomeque.es/ayuntamiento/bandos/2': '<h2 itemprop="headline">Anuncio de información pública 04/04/2025</h2><div itemprop="articleBody"><p>Información pública del proyecto urbanístico.</p></div>',
        }

        def fetch(url, user_agent):
            return pages[url]

        mirror_notice = {
            "id": "gestiona-stable-test-id", "titulo": "Aviso de corte de agua 03/04/2025",
            "fecha_publicacion": "2025-04-03", "url": "https://palomeque.sedelectronica.es/preview-document/test",
            "fuente_lista": "gestiona", "adjuntos": [],
        }

        adapter = PalomequeAyuntamientoAdapter(
            "palomeque", {"fetch": fetch,
                          "gestiona_read": lambda url: BoardResult(url, [mirror_notice], 0, False)})
        result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertIn(BANDOS + '?start=15', adapter.pages_visited)
        water = next(row for row in result.anuncios if "corte de agua" in row["titulo"].lower())
        self.assertEqual(water["fecha_publicacion"], "2025-04-03")
        self.assertEqual(water["categoria"], "Bandos y notas informativas")
        self.assertEqual(water["fuentes_lista"], ["bandos-y-notas", "gestiona"])
        self.assertEqual(water["adjuntos"][0]["url"], "https://ayuntamientodepalomeque.es/images/aviso.pdf")


if __name__ == "__main__":
    unittest.main()
