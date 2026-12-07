from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.poblete import (
    BOARD_URL,
    PobleteAyuntamientoAdapter,
    parse_listing,
    parse_notice,
)


PAGE_ONE = """
<div class="controlesPaginacion"><div class="botonSiguiente" onclick="fncPaginacion(2);"></div></div>
<article class="ordenanza"><p class="fecha">01/12/2026</p>
<h1><a href="https://poblete.es/tablon/216/pleno">Pleno municipal</a></h1></article>
"""
PAGE_TWO = """
<div class="controlesPaginacion"><div class="botonSiguienteOff"></div></div>
<article class="ordenanza"><p class="fecha">05/10/2026</p>
<h1><a href="https://poblete.es/tablon/211/empleo">Programa de apoyo activo al empleo</a></h1></article>
"""
DETAIL_ONE = """
<div class="fichaOferta"><h1>Pleno municipal</h1><p class="fecha">Fecha: 01/12/2026</p>
<p>Sesión ordinaria del Pleno municipal.</p><div class="bloqueAdjuntos">
<a href="https://poblete.es/ARCHIVO/documentos/tablon/acta.pdf">Acta</a></div></div>
"""
DETAIL_TWO = """
<div class="fichaOferta"><h1>Programa de apoyo activo al empleo</h1>
<p class="fecha">Fecha: 05/10/2026</p></div>
"""


class PobleteNoticeTests(unittest.TestCase):
    def test_listing_and_detail_preserve_dates_and_attachments(self):
        rows, next_page, terminal = parse_listing(PAGE_ONE, BOARD_URL)
        self.assertEqual(next_page, 2)
        self.assertFalse(terminal)
        self.assertEqual(rows[0]["id"], "poblete-tablon-216")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")

        row = parse_notice(DETAIL_ONE, rows[0]["url"], rows[0])
        self.assertEqual(row["descripcion"], "Sesión ordinaria del Pleno municipal.")
        self.assertEqual(row["adjuntos"][0]["url"], "https://poblete.es/ARCHIVO/documentos/tablon/acta.pdf")

    def test_reader_visits_next_page_and_keeps_non_urbanism_notices(self):
        pages = {
            BOARD_URL: PAGE_ONE,
            f"{BOARD_URL}/2": PAGE_TWO,
            "https://poblete.es/tablon/216/pleno": DETAIL_ONE,
            "https://poblete.es/tablon/211/empleo": DETAIL_TWO,
        }
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return pages[url]

        adapter = PobleteAyuntamientoAdapter("poblete")
        with patch.object(adapter, "_fetch", side_effect=fake_fetch):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Programa de apoyo activo al empleo")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-10-05")
        self.assertIn(f"{BOARD_URL}/2", visited)


if __name__ == "__main__":
    unittest.main()
