from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.santa_cruz_de_mudela import (
    BOARD_URL,
    SantaCruzDeMudelaAyuntamientoAdapter,
    parse_board_page,
    parse_municipal_archive,
)


def _page(number: int, filename: str, title: str, category: str, next_page: bool) -> str:
    next_class = "rich-datascr-button" if next_page else "rich-datascr-button rich-datascr-button-dsbld"
    return f'''<!doctype html><html><body>
    <form id="j_id20" action="/eTablon/tablon.jsf;jsessionid=SESSION" method="post">
      <input type="hidden" name="javax.faces.ViewState" value="view-{number}" />
      <table class="rich-table" id="j_id20:tabla_publicaciones"><tbody>
        <tr class="rich-table-row">
          <td class="rich-table-cell"><a class="publicacion" href="#" onclick="jsfcljs(document.getElementById('j_id20'),{{'j_id20:tabla_publicaciones:0:j_id65':'j_id20:tabla_publicaciones:0:j_id65','nombreArchivo':'{filename}'}});">{title}</a></td>
          <td class="rich-table-cell">{title} descripción</td><td class="rich-table-cell">Ayuntamiento</td>
          <td class="rich-table-cell">{category}</td><td class="rich-table-cell">11 Nov 2026 → 30 Nov 2026</td>
        </tr></tbody></table>
      <div class="rich-datascr" id="j_id20:scroll"><table><tbody><tr>
        <td class="rich-datascr-button rich-datascr-button-dsbld">«</td>
        <td class="rich-datascr-act">{number}</td>
        <td class="{next_class}" onclick="next()">»</td>
      </tr></tbody></table></div>
    </form></body></html>'''


class _Response:
    def __init__(self, text: str):
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self, first: str, second: str):
        self.first = first
        self.second = second
        self.posts = []

    def get(self, url, **kwargs):
        self.get_url = url
        if "anuncios-oficiales" in url:
            return _Response("<html><body></body></html>")
        return _Response(self.first)

    def post(self, url, **kwargs):
        self.posts.append((url, kwargs))
        return _Response(self.second)


class SantaCruzDeMudelaNoticeBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        html = _page(1, "38816.pdf", "EDICTO", "Notarías y Registros de la Propiedad", False)
        record = parse_board_page(html)[0]
        self.assertEqual(record["categoria"], "Notarías y Registros de la Propiedad")
        self.assertEqual(record["titulo"], "EDICTO")
        self.assertEqual(record["fecha_desde"], "2026-11-11")
        self.assertEqual(record["fecha_hasta"], "2026-11-30")
        self.assertEqual(record["archivo"], "38816.pdf")
        self.assertTrue(record["url"].startswith("https://"))

    def test_reader_follows_pagination_and_deduplicates_records(self):
        first = _page(1, "32888.pdf", "Acta bolsa", "Empleo público", True)
        second = _page(2, "38816.pdf", "EDICTO", "Notarías y Registros de la Propiedad", False)
        session = _Session(first, second)
        with patch("municipio.adapters.santa_cruz_de_mudela.requests.Session", return_value=session):
            result = SantaCruzDeMudelaAyuntamientoAdapter("santa-cruz-de-mudela").read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Notarías y Registros de la Propiedad")
        self.assertEqual(session.posts[0][1]["data"]["j_id20:scroll"], "2")

    def test_parser_keeps_official_archive_pdf(self):
        html = '''<div class="wp-block-file"><a href="https://ayuntamiento.stacruzmudela.org/wp-content/uploads/2026/11/cuenta.pdf">MEMORIA CUENTA GENERAL 2025</a></div>'''
        record = parse_municipal_archive(html)[0]
        self.assertEqual(record["titulo"], "MEMORIA CUENTA GENERAL 2025")
        self.assertEqual(record["adjuntos"][0]["url"], "https://ayuntamiento.stacruzmudela.org/wp-content/uploads/2026/11/cuenta.pdf")


if __name__ == "__main__":
    unittest.main()
