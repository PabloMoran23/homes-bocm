from __future__ import annotations

import unittest

from municipio.adapters.el_real_de_la_jara import parse_board_page, parse_planning_page, read_board


def board_page(rows: str, next_page: str = "") -> str:
    pager = f'<a title="Go to page 2" href="{next_page}">2</a>' if next_page else ""
    return f"""<!doctype html><html><body>
    <div title="TABLÓN ELECTRÓNICO DE EDICTOS">REAL DE LA JARA (EL)</div>
    <table id="row"><tbody>{rows}</tbody></table>{pager}
    </body></html>"""


def board_row(ref: str, category: str, title: str, date: str = "06/12/2026 10:11:12") -> str:
    return f"""<tr class="odd">
    <td class="hidden">41080</td><td class="hidden">{ref}</td><td class="hidden">{category}</td>
    <td class="hidden">/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=doc-{ref}</td>
    <td class="hidden"></td><td>{title}</td><td>ALCALDIA</td><td>{date}</td>
    <td class="hidden">C</td><td class="hidden">permanent-{ref}</td><td>31/12/2026</td>
    </tr>"""


class ElRealDeLaJaraBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first_url = "https://sede.elrealdelajara.es/tablon-1.0/do/entradaPublica?ine=41080"
        second_url = "https://sede.elrealdelajara.es/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41080"
        pages = {
            first_url: board_page(board_row("500", "Empleo", "Acta bolsa auxiliar de ayuda a domicilio"),
                                  "/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41080"),
            second_url: board_page(board_row("499", "Bandos", "Bando sobre horario de agua", "05/12/2026 09:00:00")),
        }
        visited: list[str] = []

        def fetch(url: str) -> str:
            visited.append(url)
            return pages[url]

        result = read_board(first_url, fetch=fetch)
        self.assertEqual(visited, [first_url, second_url])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(item for item in result.anuncios if item["documento_id"] == "500")
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-06")
        self.assertTrue(employment["url"].startswith("https://"))
        self.assertIn("bando", next(item["titulo"] for item in result.anuncios if item["documento_id"] == "499").lower())

    def test_parser_rejects_non_board_html(self):
        with self.assertRaises(ValueError):
            parse_board_page("<html><body>maintenance</body></html>")

    def test_planning_record_has_stable_expediente_and_no_invented_coordinates(self):
        page = """<html><body><h1>Plan General</h1><p>PLAN BASICO DE ORDENACION MUNICIPAL
        EXPEDIENTE N.º: 92/2023 DENOMINACIÓN: Redacción del Plan Básico de Ordenación Municipal
        El Ayuntamiento Pleno, en sesión ordinaria celebrada el día 3 de septiembre de 2026,
        adoptó acuerdo de aprobación inicial.</p><h2>DOCUMENTOS PBOM</h2>
        <a href="/docs/resumen.pdf">0-Resumen ejecutivo</a></body></html>"""
        rows = parse_planning_page(page)
        self.assertEqual(rows[0]["expediente"], "92/2023")
        self.assertEqual(rows[0]["fecha_aprob"], "2026-09-03")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://transparencia.elrealdelajara.es/docs/resumen.pdf")
        self.assertNotIn("lat", rows[0])
        self.assertNotIn("lon", rows[0])


if __name__ == "__main__":
    unittest.main()
