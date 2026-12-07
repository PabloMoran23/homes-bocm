from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters import periana


def _page(record_id: str, title: str, next_url: str = "") -> str:
    next_link = f'<a href="{next_url}">Siguiente</a>' if next_url else ""
    return f"""<!doctype html><table class="grid"><thead><tr><th>Fecha</th></tr></thead>
    <tr><td>12/03/2026</td><td>{title}</td><td>Ayuntamiento de Periana</td>
    <td>{title} - descripción pública</td><td><form id="form_{record_id}">
    <input name="ID" value="{record_id}"><input id="ID_TKN{record_id}" value="token-{record_id}">
    </form></td></tr></table>{next_link}"""


class _Response:
    def __init__(self, text: str, url: str, payload=None):
        self.text, self.url, self._payload = text, url, payload
        self.status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


class _Session:
    def __init__(self):
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        if url == periana.BOARD_URL:
            return _Response(_page("notice-1", "Convocatoria de empleo temporal", "?page=2"), url)
        if url == periana.BOARD_URL + "?page=2":
            return _Response(_page("notice-2", "Aprobación de ordenanza municipal"), url)
        raise AssertionError(f"URL inesperada: {url}")

    def post(self, url, data, headers, timeout):
        return _Response("[]", url, [])


class PerianaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_and_multiple_pages_are_followed(self):
        session = _Session()
        municipal_site = _Response("", periana.MUNICIPAL_SITE_BOARD_URL)
        municipal_site.status_code = 404
        with patch.object(periana.requests, "Session", return_value=session), patch.object(
            periana.requests, "get", return_value=municipal_site
        ):
            result = periana.PerianaAyuntamientoAdapter("periana").read_anuncios(periana.BOARD_URL)

        self.assertEqual(len(session.visited), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatoria de empleo temporal",
            "Aprobación de ordenanza municipal",
        ])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-12")

    def test_parser_fails_closed_when_official_notice_table_disappears(self):
        with self.assertRaisesRegex(ValueError, "tabla oficial"):
            periana.parse_page("<html><body>Acceso denegado</body></html>")
