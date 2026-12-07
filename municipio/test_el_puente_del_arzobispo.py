from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.el_puente_del_arzobispo import (
    BOARD_URL,
    ElPuenteDelArzobispoAyuntamientoAdapter,
    parse_archive_page,
)


def archive_page(page: int, article_id: int, category: str, title: str) -> str:
    return f'''<html><body><ul class="post-list">
      <li><a href="/puentedelarzobispo/{article_id}/{page}">
        <div class="post"><div class="post-category"><h3>{title}</h3></div>
        <div class="post-publication"><p>06-Diciembre-2026 10:30</p></div>
        <span class="badge">{category}</span>
        <div class="comunicadobody">Publicación municipal para todos.</div>
        <ul class="adjuntos"><li><a href="#"><img src="https://www.bandomovil.com/userFiles/doc.pdf" /></a></li></ul>
        </div></a></li>
      </ul></body></html>'''


class FakeResponse:
    def __init__(self, url: str, text: str):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.requested = []

    def get(self, url, timeout):
        self.requested.append(url)
        if "web.php" in url:
            if "pag=2" in url:
                return FakeResponse(url, archive_page(2, 222, "Normativa", "Ordenanza de convivencia"))
            if "pag=3" in url:
                return FakeResponse(url, '<html><body><ul class="post-list"></ul></body></html>')
            return FakeResponse(url, archive_page(1, 111, "Empleo", "Convocatoria de empleo"))
        return FakeResponse(url, '<html><body><div class="post-category">Notice</div><h2 class="post-title-content2">Texto íntegro</h2></body></html>')


class ElPuenteDelArzobispoTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_date(self):
        rows = parse_archive_page(
            archive_page(1, 123, "Empleo", "Convocatoria de empleo municipal"),
            BOARD_URL,
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertIn("bandomovil-el-puente-del-arzobispo-123", rows[0]["id"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.bandomovil.com/userFiles/doc.pdf")

    def test_reader_visits_all_archive_pages_and_unions_notices(self):
        fake_session = FakeSession()
        adapter = ElPuenteDelArzobispoAyuntamientoAdapter("el-puente-del-arzobispo")
        with patch("municipio.adapters.el_puente_del_arzobispo.requests.Session", return_value=fake_session):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["111", "222"])
        self.assertEqual(result.clicks, 2)
        # The public archive is exhausted, but the formally designated sede
        # board remains unavailable and is reflected as partial coverage.
        self.assertTrue(result.truncated)
        self.assertTrue(any("pag=2" in url for url in fake_session.requested))
        self.assertTrue(any("pag=3" in url for url in fake_session.requested))
        self.assertEqual(result.anuncios[1]["descripcion"], "Texto íntegro")


if __name__ == "__main__":
    unittest.main()
