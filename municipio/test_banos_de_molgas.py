from __future__ import annotations

import unittest

from municipio.adapters.banos_de_molgas import (
    BOARD_URL,
    BanosDeMolgasAyuntamientoAdapter,
    parse_board_page,
    parse_municipal_page,
)


def board_page(title: str, document_id: str, date: str, next_url: str | None = None) -> str:
    next_link = f'<a rel="next" href="{next_url}">Seguinte</a>' if next_url else ""
    return f'''<html><table class="AdvertisementBoardListPanel"><tbody>
      <tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">Anuncios</td><td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{date}</td></tr></tbody></table>{next_link}</html>'''


class FakeResponse:
    def __init__(self, text: str, url: str):
        self.text = text
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages: dict[str, str]):
        self.pages = pages
        self.headers = {}
        self.visited: list[str] = []

    def get(self, url: str, timeout: int):
        self.visited.append(url)
        if url not in self.pages:
            raise AssertionError(f"Unexpected URL: {url}")
        return FakeResponse(self.pages[url], url)


class BanosDeMolgasAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_source_category_and_document_url(self):
        page = board_page("Bando de información veciñal", "11111111-1111-4111-8111-111111111111", "03/12/2026")
        records = parse_board_page(page, BOARD_URL)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Bando de información veciñal")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(records[0]["url"], "https://concellodemolgas.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_linked_board_pages(self):
        second = BOARD_URL + "?page=2"
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        pages = {
            BOARD_URL: board_page("Bando", first_id, "03/12/2026", second),
            second: board_page("Anuncio de actividade cultural", second_id, "02/12/2026"),
            "https://concellodemolgas.gal/descargas/": "<html><main id='main-content'></main></html>",
            "https://concellodemolgas.gal/emprego-publico/": "<html><main id='main-content'></main></html>",
            "https://concellodemolgas.gal/noticias/": "<html><main id='main-content'></main></html>",
        }
        adapter = BanosDeMolgasAyuntamientoAdapter("banos-de-molgas")
        adapter.session = FakeSession(pages)
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn(second, adapter.pages_visited)

    def test_municipal_mirror_parser_keeps_undated_notice_and_pagination(self):
        html = '''<html><main id="main-content"><ul class="dlm-downloads">
        <li><a href="/download/45/?tmstv=123">Bando de aviso de obras</a></li></ul>
        <a rel="next" href="/descargas/page/2/">Entradas anteriores</a></main></html>'''
        rows, next_url = parse_municipal_page(html, "https://concellodemolgas.gal/descargas/", "bandos", "Bandos")
        self.assertEqual(rows[0]["titulo"], "Bando de aviso de obras")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["url"], "https://concellodemolgas.gal/download/45/")
        self.assertEqual(next_url, "https://concellodemolgas.gal/descargas/page/2/")


if __name__ == "__main__":
    unittest.main()
