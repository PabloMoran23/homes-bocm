from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.zalamea_de_la_serena import (
    ARCHIVES,
    SEDE_BOARD,
    ZalameaDeLaSerenaAyuntamientoAdapter,
    _archive_posts,
)


def _article(post_id: int, title: str, url: str, date: str = "Nov 27, 2026") -> str:
    return f'''<article class="post-{post_id} post type-post status-publish">
      <h2 class="entry-title"><a href="{url}">{title}</a></h2>
      <p class="post-meta">{date} | <a href="https://zalamea.com/category/tablon-de-anuncios/">Información de Interés</a></p>
      <div class="post-content"><p>Aviso municipal: {title}</p></div>
    </article>'''


class ZalameaNoticeTests(unittest.TestCase):
    def test_archive_parser_keeps_non_urbanism_notice_and_date(self):
        html = _article(
            101, "Horario semanal de atención al público del Centro de Consumo",
            "https://zalamea.com/centro-consumo-horario/",
        )
        rows, older = _archive_posts(html, ARCHIVES[0])
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["titulo"].startswith("Horario semanal"))
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-27")
        self.assertEqual(rows[0]["categoria"], "Información de Interés")
        self.assertIsNone(older)

    def test_category_archive_uses_rel_next_pagination(self):
        next_page = "https://zalamea.com/category/tablon-de-anuncios/page/2/"
        html = _article(102, "Aviso municipal de horario", "https://zalamea.com/aviso-horario/")
        html = f'<head><link rel="next" href="{next_page}"></head>{html}'
        rows, older = _archive_posts(html, ARCHIVES[2])
        self.assertEqual(len(rows), 1)
        self.assertEqual(older, next_page)


    def test_reader_follows_archive_pagination_and_keeps_non_urbanism_notice(self):
        first_url = ARCHIVES[0]
        second_url = "https://zalamea.com/tablon-de-anuncios/page/2/?et_blog"
        first = _article(201, "Aviso de horario del Centro de Consumo", "https://zalamea.com/aviso-horario/")
        first += f'<a href="{second_url}">Entradas anteriores</a>'
        second = _article(202, "Bando sobre recogida de enseres", "https://zalamea.com/bando-enseres/")
        confirmed_empty = "<h1>Tablón virtual</h1><p>No se han encontrado expedientes.</p><p>No se han encontrado documentos.</p>"
        visited: list[str] = []

        class FakeResponse:
            def __init__(self, url: str):
                self.url = url
                self.text = confirmed_empty if url == SEDE_BOARD else (second if "page/2" in url else first)

            def raise_for_status(self):
                return None

        class FakeSession:
            headers = {}

            def get(self, url, **kwargs):
                visited.append(url)
                return FakeResponse(url)

        with tempfile.TemporaryDirectory() as tmp:
            with patch("municipio.adapters.zalamea_de_la_serena.requests.Session", FakeSession), \
                    patch("municipio.adapters.zalamea_de_la_serena.time.sleep", lambda _delay: None):
                adapter = ZalameaDeLaSerenaAyuntamientoAdapter(
                    "zalamea-de-la-serena", {"evidence_dir": tmp, "request_delay_s": 0},
                )
                result = adapter.read_anuncios(first_url)
        self.assertIn(second_url, visited)
        self.assertFalse(result.truncated)
        self.assertGreaterEqual({row["titulo"] for row in result.anuncios}, {
            "Aviso de horario del Centro de Consumo", "Bando sobre recogida de enseres",
        })
        self.assertEqual(len({row["id"] for row in result.anuncios}), len(result.anuncios))


if __name__ == "__main__":
    unittest.main()
