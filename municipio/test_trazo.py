from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.trazo import BOARD_URL, TrazoAyuntamientoAdapter, parse_planning_records


def listing(cards: str, pages: str = "") -> str:
    return f"""<html><h2>Tablón de anuncios</h2>{cards}<div id="pagination">{pages}</div></html>"""


def card(code: str, category: str, date: str, title: str) -> str:
    return f'''<div class="noticia"><h3><a href="/sxc/es/informacion/tablon/{code[:4]}/ANUNCIO_PROG_{code}.html">{category}</a></h3><p class="fecha">{date}</p><p>{title}</p></div>'''


def detail(category: str, date: str, content: str, attachment: str = "") -> str:
    return f'''<html><h2>{category}</h2><div>{date}</div><contenido>{content}</contenido>{attachment}</html>'''


class FakeResponse:
    def __init__(self, url: str, text: str):
        self.url = url
        self.text = text

    def raise_for_status(self):
        pass


class FakeSession:
    pages: dict[str, str] = {}
    visited: list[str] = []

    def get(self, url, **kwargs):
        self.visited.append(url)
        return FakeResponse(url, self.pages[url])


class TrazoAdapterTests(unittest.TestCase):
    def setUp(self):
        FakeSession.visited = []

    def test_reads_all_pages_and_non_urbanism_notice(self):
        first = listing(
            card("20261202133000109", "SERVICIOS SOCIALES", "02/12/2026", "Publicación baremo provisional diciembre"),
            '<a href="/sxc/es/informacion/tablon/index.html?page=1">1</a><a href="/sxc/es/informacion/tablon/index.html?page=2">2</a>',
        )
        second = listing(
            card("20220513140000111", "Urbanismo", "13/05/2022", "Expediente de inmatriculación de finca"),
            '<a href="/sxc/es/informacion/tablon/index.html?page=1">1</a><a href="/sxc/es/informacion/tablon/index.html?page=2">2</a><a href="/sxc/es/informacion/tablon/index.html?page=3">3</a>',
        )
        empty_last_page = listing("", '<a href="/sxc/es/informacion/tablon/index.html?page=1">1</a><a href="/sxc/es/informacion/tablon/index.html?page=2">2</a>')
        one = "https://sede.concellodetrazo.es/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20261202133000109.html"
        two = "https://sede.concellodetrazo.es/sxc/es/informacion/tablon/2022/ANUNCIO_PROG_20220513140000111.html"
        attachment = '<a href="/sxc/export/sites/trazo/recursos/downloads/Tablon/2026/notice.pdf">Notice PDF</a>'
        FakeSession.pages = {
            BOARD_URL: first,
            "https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html?page=2": second,
            "https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html?page=3": empty_last_page,
            one: detail("SERVICIOS SOCIALES", "02/12/2026", "EXP: 2026/X998/000208", attachment),
            two: detail("Urbanismo", "13/05/2022", "EXP: 2022/123"),
        }
        adapter = TrazoAyuntamientoAdapter(slug="trazo")
        with patch("municipio.adapters.trazo.requests.Session", FakeSession):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertIn("https://sede.concellodetrazo.es/sxc/es/informacion/tablon/index.html?page=2", FakeSession.visited)
        social, planning = result.anuncios
        self.assertEqual(social["categoria"], "SERVICIOS SOCIALES")
        self.assertEqual(social["fecha_publicacion"], "2026-12-02")
        self.assertEqual(social["expediente"], "2026/X998/000208")
        self.assertEqual(social["adjuntos"][0]["url"], "https://sede.concellodetrazo.es/sxc/export/sites/trazo/recursos/downloads/Tablon/2026/notice.pdf")
        self.assertEqual(planning["categoria"], "Urbanismo")
        self.assertEqual(planning["fecha_publicacion"], "2022-05-13")

    def test_bad_date_is_not_invented(self):
        from municipio.adapters.trazo import _iso

        self.assertIsNone(_iso("31/02/2026"))
        self.assertIsNone(_iso(None))

    def test_planning_inventory_dates_and_stable_ids(self):
        rows = parse_planning_records([
            {"id": "28088", "docnome": "PLAN XERAL DE ORDENACIÓN MUNICIPAL DO CONCELLO DE TRAZO",
             "figura": "Plan Xeral de Ordenación Municipal", "fechaaddef": "2017-10-26",
             "fechadog": "2017-11-22", "fechabop": "2017-12-07", "incidencias_iuris": None},
            {"id": "22543", "docnome": "PLAN XERAL DE ORDENACIÓN MUNICIPAL",
             "figura": "Histórico: Plan Xeral de Ordenación Municipal", "fechaaddef": "2000-06-17"},
        ])
        self.assertEqual([row["id"] for row in rows], ["trazo-siotuga-28088", "trazo-siotuga-22543"])
        self.assertEqual(rows[0]["fecha_acuerdo"], "2017-10-26")
        self.assertEqual(rows[0]["fecha_publicacion"], "2017-11-22")
        self.assertIsNone(rows[1]["fecha_publicacion"])
        self.assertEqual(rows[0]["codigo_ine"], "15086")


if __name__ == "__main__":
    unittest.main()
