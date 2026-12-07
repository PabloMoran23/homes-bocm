from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.vilarmaior import VilarmaiorAyuntamientoAdapter, parse_notice


def listing(page: int, notice_name: str) -> str:
    return f"""<html><h2>Tablón de anuncios</h2>
    <div id='pagination'><ul class='pagination'><li><a href='/sxc/es/informacion/tablon/index.html?page=1'>1</a></li><li><a href='/sxc/es/informacion/tablon/index.html?page=2'>2</a></li></ul></div>
    <a href='/sxc/es/informacion/tablon/2026/{notice_name}.html'>Secretaría-intervención</a>
    </html>"""


def detail(category: str, title: str, date: str, body: str, attachment: str) -> str:
    return f"""<html><div class='container'><div class='fondoContendor'><div class='col-md-9'><div class='row'><div class='col-md-9'>
      <h2>{category}</h2><div>{date}</div><p class='top40'>{title}</p>
      <div class='article'><contenido><p>{body}</p></contenido><div class='listado-pag'>
      <ul><li><a href='/sxc/export/sites/vilarmaior/recursos/downloads/Tablon/2026/{attachment}' title='{attachment}'>{attachment}</a></li></ul>
      </div></div></div></div></div></div></html>"""


class FakeResponse:
    def __init__(self, text: str):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        return FakeResponse(self.responses[url])


class VilarmaiorTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_explicit_metadata(self):
        url = "https://sede.vilarmaior.es/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20260101090000001.html"
        record = parse_notice(
            detail("Secretaría-intervención", "Bases para bolsa de empleo temporal", "02/01/2026",
                   "EXP: 2026/E001/000004 Convocatoria e bases.", "bases.pdf"), url
        )
        self.assertEqual(record["titulo"], "Bases para bolsa de empleo temporal")
        self.assertEqual(record["categoria"], "Secretaría-intervención")
        self.assertEqual(record["fecha_publicacion"], "2026-01-02")
        self.assertEqual(record["expediente"], "2026/E001/000004")
        self.assertEqual(record["descripcion"], "Convocatoria e bases.")
        self.assertEqual(record["adjuntos"][0]["url"], "https://sede.vilarmaior.es/sxc/export/sites/vilarmaior/recursos/downloads/Tablon/2026/bases.pdf")
        self.assertTrue(record["id"].startswith("vilarmaior-"))

    def test_reads_all_listed_pages_and_deduplicates(self):
        base = "https://sede.vilarmaior.es/sxc/es/informacion/tablon/index.html"
        url1 = "https://sede.vilarmaior.es/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20260101090000001.html"
        url2 = "https://sede.vilarmaior.es/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20260102090000002.html"
        responses = {
            base: listing(1, "ANUNCIO_PROG_20260101090000001"),
            base + "?page=2": listing(2, "ANUNCIO_PROG_20260102090000002"),
            url1: detail("Secretaría-intervención", "Aprobación inicial dunha ordenanza", "01/01/2026", "EXP: 2026/O001/1", "ordenanza.pdf"),
            url2: detail("Secretaría-intervención", "Bases para bolsa de emprego temporal", "02/01/2026", "EXP: 2026/E001/2", "bases.pdf"),
        }
        fake_session = FakeSession(responses)
        with patch("municipio.adapters.vilarmaior.requests.Session", return_value=fake_session):
            result = VilarmaiorAyuntamientoAdapter("vilarmaior").read_anuncios(base)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertIn(base + "?page=2", fake_session.visited)
        self.assertEqual(result.anuncios[1]["titulo"], "Bases para bolsa de emprego temporal")


if __name__ == "__main__":
    unittest.main()
