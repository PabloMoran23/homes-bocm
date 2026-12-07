from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.villanueva_de_alcardete import (
    MUNICIPAL_BOARD,
    SEDE_BOARD,
    VillanuevaDeAlcardeteAyuntamientoAdapter,
    parse_municipal_archive_page,
)
from municipio.gestiona_board import BoardResult


def archive_page(page: int, article: str, next_page: int | None) -> str:
    pager = ""
    if next_page:
        pager = f'<a class="next page-numbers" href="{MUNICIPAL_BOARD}page/{next_page}/">Siguiente</a>'
    return f"""<html><body><main>
      <article class="post type-post category-tablon-de-anuncios category-empleo-formacion">
        <h2 class="entry-title"><a href="https://villanuevadealcardete.es/{article}/">{article}</a></h2>
        <div class="entry-meta"><a href="https://villanuevadealcardete.es/empleo-formacion/">Empleo y Formación</a>
        <time datetime="2026-03-02">2 marzo, 2026</time></div>
        <div class="entry-summary">Bases de selección municipal.</div>
      </article>{pager}</main></body></html>"""


class _Response:
    def __init__(self, text: str, url: str):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        if "/preview-document/" in url:
            return _Response('<a href="/download.pdf">Descargar una copia</a>', url)
        if url.endswith("/empleo-base/") or url.endswith("/empleo-segundo/"):
            return _Response("<article class='post'><div class='entry-content'>Contenido completo.</div></article>", url)
        return _Response(self.pages[url], url)


class VillanuevaDeAlcardeteAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_retained(self):
        html = archive_page(1, "empleo-base", None).replace("category-tablon-de-anuncios ", "")
        rows, next_page = parse_municipal_archive_page(
            html, require_board_category=False, source="web_municipal_empleo",
        )
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "empleo-base")
        self.assertEqual(rows[0]["categoria"], "Empleo y Formación")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(rows[0]["fuente"], "web_municipal_empleo")

    def test_read_anuncios_follows_all_archive_pages_and_unions_sources(self):
        first_url = MUNICIPAL_BOARD
        second_url = MUNICIPAL_BOARD + "page/2/"
        pages = {
            first_url: archive_page(1, "empleo-base", 2),
            second_url: archive_page(2, "empleo-segundo", None),
        }
        adapter = VillanuevaDeAlcardeteAyuntamientoAdapter("villanueva-de-alcardete", {
            "request_delay_s": 0,
            "archive_feeds": [("tablon", MUNICIPAL_BOARD, True)],
        })
        adapter.session = _Session(pages)
        managed_row = {
            "id": "gestiona-one", "titulo": "Aviso vigente",
            "url": "https://villanuevadealcardete.sedelectronica.es/preview-document/one",
        }
        with patch(
            "municipio.adapters.villanueva_de_alcardete.read_board",
            return_value=BoardResult(SEDE_BOARD, [managed_row], clicks=1, truncated=False),
        ):
            result = adapter.read_anuncios(SEDE_BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertIn(first_url, adapter.session.visited)
        self.assertIn(second_url, adapter.session.visited)
        self.assertIn("empleo-base", [row["titulo"] for row in result.anuncios])
        self.assertIn("empleo-segundo", [row["titulo"] for row in result.anuncios])


if __name__ == "__main__":
    unittest.main()
