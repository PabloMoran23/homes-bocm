from __future__ import annotations

import urllib.request
import unittest

from municipio.adapters.migjorn_gran_es import (
    BOARD_URL,
    MIRROR_URL,
    MigjornGranAyuntamientoAdapter,
    _planning_records,
    _table_records,
)


class MigjornGranNoticeTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_and_original_dates_and_documents(self):
        page = """<h2><strong>TAULER D'ANUNCIS</strong></h2><table><tr>
        <th>Publicació de l'edicte de l'acta o disposició</th><th>Data de publicació al Diari Oficial</th>
        <th>Termini d'exposició pública</th><th>Document/s principal/s</th></tr><tr>
        <td>Aprovació dels Pressuposts i plantilla de personal exercici 2027</td>
        <td>23/11/2026</td><td>12/12/2026</td><td><a href="/pressupost.pdf">Pressupost 2027</a></td>
        </tr></table>"""
        rows = _table_records(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertIn("Pressuposts", row["titulo"])
        self.assertEqual(row["fecha_publicacion"], "2026-11-23")
        self.assertEqual(row["fecha_fin"], "2026-12-12")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.ajmigjorngran.org/pressupost.pdf")
        self.assertTrue(row["id"].startswith("migjorn-gran-"))

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = """<h2><strong>OFERTES DE TREBALL AMB PROCÉS DE SELECCIÓ VIGENT</strong></h2>
        <table><tr><th>Concepte</th><th>Darrer dia presentar sol·licituds</th></tr>
        <tr><td>Oferta de feina d'administratiu</td><td>20/12/2026</td></tr></table>
        <a rel="next" href="?page=2">Següent</a>"""
        second = """<h2><strong>OFERTES DE TREBALL ANTERIORS</strong></h2>
        <table><tr><th>Concepte</th><th>Darrer dia presentar sol·licituds</th></tr>
        <tr><td>Oferta de feina d'administratiu</td><td>20/12/2026</td></tr>
        <tr><td>Oferta de feina d'educador</td><td></td></tr></table>"""
        pages = {BOARD_URL: first, "https://www.ajmigjorngran.org/es/Tablon_de_anuncios/3146?page=2": second}
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            if request.full_url == MIRROR_URL:
                raise OSError("mirror not reachable in fixture")
            return pages[request.full_url]

        adapter = MigjornGranAyuntamientoAdapter("migjorn-gran-es", {"fetch": fetch}, "https://www.ajmigjorngran.org")
        result = adapter.read_anuncios(BOARD_URL)
        self.assertTrue(set(pages).issubset(requested))
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)  # Mirror failure is an explicit coverage gap.
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Oferta de feina d'administratiu", "Oferta de feina d'educador"
        })
        self.assertEqual(len(result.anuncios), 2)

    def test_extracts_official_current_planning_inventory_without_inventing_dates(self):
        page = """<h1>Planejaments del municipi de: es Migjorn Gran</h1>
        <form id="normativa_triar_pla"><input type="radio" checked value="nomesVigents">
        <label>Instruments de tipus: NORMES SUBSIDIÀRIES</label>
        <select name="comboPla_NORMES SUBSIDIÀRIES"><option>Tria un dels instruments</option>
        <option>Normes Subsidiàries (Text Refós) 2003</option></select></form>"""
        rows = _planning_records(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "NORMES SUBSIDIÀRIES")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertIsNone(rows[0]["lat"])
        self.assertEqual(rows[0]["codigo_ine"], "07902")


if __name__ == "__main__":
    unittest.main()
