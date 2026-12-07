from __future__ import annotations

import unittest

from municipio.adapters.figaro_montmany import (
    ETAULER_BOARD,
    FigaroMontmanyAyuntamientoAdapter,
    parse_notice_list,
    parse_projects,
    read_widget_pages,
)


class FigaroMontmanyAdapterTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notices(self):
        markup = '''
        <ul><li class="article-item">
          <a href="https://tauler.seu-e.cat/detall?idEns=813470005&amp;idEdicte=12345">
            <p class="subtitle">Convocatòria d'ajuts al transport juvenil</p>
          </a>
          <div class="entradeta">Subvencions per a estudiants aprovades en sessió de 22 d’octubre de 2026.</div>
        </li></ul>'''
        rows = parse_notice_list(markup)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "etauler-813470005-12345")
        self.assertEqual(rows[0]["titulo"], "Convocatòria d'ajuts al transport juvenil")
        self.assertIn("Subvencions", rows[0]["descripcion"])
        self.assertEqual(rows[0]["fecha_referencia"], "2026-10-22")
        self.assertNotIn("fecha_publicacion", rows[0])

    def test_widget_pagination_reads_union_and_stops_at_empty_page(self):
        pages = {
            0: '''<li class="article-item"><a href="https://tauler.seu-e.cat/detall?idEns=813470005&amp;idEdicte=1"><p class="subtitle">Oferta de feina</p></a></li><a rel="next" href="?idpage=1">Next</a>''',
            1: '''<li class="article-item"><a href="https://tauler.seu-e.cat/detall?idEns=813470005&amp;idEdicte=2"><p class="subtitle">Aprovació d'ordenança</p></a></li><a rel="next" href="?idpage=2">Next</a>''',
            2: "<div class='empty'>No hi ha més anuncis</div>",
        }
        visited: list[int] = []

        def fetch(page: int) -> str:
            visited.append(page)
            return pages[page]

        rows, count, truncated = read_widget_pages(fetch)
        self.assertEqual(visited, [0, 1, 2])
        self.assertEqual(count, 3)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["1", "2"])

    def test_live_reader_uses_municipal_mirror_when_aoc_board_is_a_shell(self):
        calls: list[tuple[str, str, dict[str, str] | None]] = []
        board_shell = '<html><body><div id="root"></div><script src="./assets/index.js"></script></body></html>'
        home = '<div class="WidgetExternalRss" data-id="13"><div class="o-widget__title">e-Tauler</div></div>'
        widget = '''<li class="article-item"><a href="https://tauler.seu-e.cat/detall?idEns=813470005&amp;idEdicte=661353"><p class="subtitle">Ple extraordinari del dia 2 de novembre</p></a><div class="entradeta">Convocatòria de sessió pública.</div></li><a class="readMore" href="https://tauler.seu-e.cat/inici?idEns=813470005">Anar a l'e-Tauler</a>'''

        def fetch(method: str, url: str, data: dict[str, str] | None = None) -> str:
            calls.append((method, url, data))
            if url == ETAULER_BOARD:
                return board_shell
            if url == "https://www.figaro-montmany.cat/":
                return home
            if url.endswith("/widget"):
                return widget
            raise AssertionError(url)

        adapter = FigaroMontmanyAyuntamientoAdapter("figaro-montmany")
        adapter._request = lambda session, method, url, data=None: fetch(method, url, data)  # type: ignore[method-assign]
        result = adapter.read_anuncios(ETAULER_BOARD)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)
        self.assertEqual(result.anuncios[0]["documento_id"], "661353")
        self.assertEqual(calls[-1][2], {"id": "13", "idpage": "0"})

    def test_planning_inventory_has_stable_document_records(self):
        markup = '''<section id="page-documents"><a href="/media/poum.pdf">Modificació POUM - Escales de l'Àngelus 18/02/2020</a>
          <a href="/media/pmu3.pdf">Modificació puntual del POUM del PMU-3</a></section>
          <p>El ple de 31 de març de 2025 va aprovar inicialment la modificació del PMU-3 industrial.</p>
          <section id="page-links"><a href="https://planejamenturbanisme.territori.gencat.cat/rpucportal/#/consulta/detallExpedient/247945/documents">POUM</a></section>'''
        rows = parse_projects(markup)
        self.assertEqual(len(rows), 3)
        self.assertIn("2020-02-18", [row.get("fecha_documento") for row in rows])
        self.assertIn("2025-03-31", [row.get("fecha_aprob") for row in rows])
        self.assertTrue(any(row.get("rpuc_id") == "247945" for row in rows))


if __name__ == "__main__":
    unittest.main()
