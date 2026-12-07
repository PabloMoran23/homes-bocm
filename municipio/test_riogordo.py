import unittest
from unittest.mock import patch

from municipio.adapters.riogordo import BOARD_URL, RiogordoAyuntamientoAdapter, parse_page


def page(rows, next_url=None):
    links = f'<nav class="pagination"><a href="{next_url}">2</a></nav>' if next_url else ""
    return f'''<html><table class="grid card-list-table"><tr><th>Fecha</th></tr>{rows}</table>{links}</html>'''


def notice(document_id, date, title, desc):
    return f'''<tr><td>{date}</td><td>{title}</td><td>Ayuntamiento de Riogordo</td><td>{desc}</td>
    <td><form><input name="ID" value="{document_id}"></form></td></tr>'''


class FakeResponse:
    def __init__(self, text, url):
        self.text, self.url = text, url

    def raise_for_status(self):
        return None

    def json(self):
        return []


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        if url == BOARD_URL:
            html = page(notice("notice-a", "21/10/2026", "BANDO CAMPAÑA DE SACRIFICIOS", "Aviso sanitario"),
                        BOARD_URL + "?pagina=2")
        else:
            html = page(notice("notice-b", "13/02/2026", "Acta comisión de valoración", "Programa Activa"))
        return FakeResponse(html, url)

    def post(self, url, data, headers, timeout):
        return FakeResponse("[]", url)


class RiogordoParserTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_and_explicit_date(self):
        html = page(notice("notice-a", "21/10/2026", "BANDO CAMPAÑA DE SACRIFICIOS", "Aviso sanitario"))
        rows, links = parse_page(html)
        self.assertEqual(links, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO CAMPAÑA DE SACRIFICIOS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-21")
        self.assertEqual(rows[0]["descripcion"], "Aviso sanitario")
        self.assertTrue(rows[0]["id"].startswith("riogordo-notice-"))

    def test_read_follows_all_exposed_pages_and_deduplicates(self):
        session = FakeSession()
        adapter = RiogordoAyuntamientoAdapter("riogordo", config={})
        with patch("municipio.adapters.riogordo.requests.Session", return_value=session):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("BANDO CAMPAÑA DE SACRIFICIOS", [x["titulo"] for x in result.anuncios])
        self.assertEqual(session.visited, [BOARD_URL, BOARD_URL + "?pagina=2"])


if __name__ == "__main__":
    unittest.main()
