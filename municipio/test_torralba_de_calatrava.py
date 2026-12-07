import unittest
from urllib.parse import urlparse

from municipio.adapters.torralba_de_calatrava import (
    DIPUTACION_BOARD,
    MUNICIPAL_BOARD,
    TorralbaDeCalatravaAyuntamientoAdapter,
    parse_diputacion_board,
    parse_municipal_archive,
)


ETABLON = '''<html><table id="j_id20:tabla_publicaciones"><tbody>
<tr><td><a class="publicacion" onclick="jsfcljs(document.getElementById('j_id20'),{'j_id20:tabla_publicaciones:0:j_id65':'j_id20:tabla_publicaciones:0:j_id65','nombreArchivo':'39155.pdf'},'');return false">3ª Convocatoria Plan Empleo Extraordinario Local 2026</a></td>
<td>3ª Convocatoria Plan Empleo Extraordinario Local 2026</td><td>Administración Local</td><td>Empleo público</td><td>03 Dec 2026 → 10 Dec 2026</td></tr>
</tbody></table></html>'''


class FakeResponse:
    def __init__(self, url, text, status=200):
        self.url, self.text, self.status_code = url, text, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class FakeSession:
    def __init__(self, responses):
        self.responses = responses
        self.headers = {}
        self.visited = []

    def get(self, url, **kwargs):
        self.visited.append(url)
        return self.responses[url]


class TorralbaNoticeAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_dates(self):
        rows = parse_diputacion_board(ETABLON)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Empleo público")
        self.assertEqual(row["fecha_publicacion"], "2026-12-03")
        self.assertEqual(row["fecha_fin"], "2026-12-10")
        self.assertEqual(row["url"], "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/046/39155.pdf")

    def test_archive_pagination_is_followed_and_results_are_unioned(self):
        first = MUNICIPAL_BOARD
        second = MUNICIPAL_BOARD + "?start=10"
        page1 = f'''<html><table><tbody><tr class="cat-list-row0"><td class="list-title"><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios/1-aviso">Aviso cultural</a></td><td class="list-date">01 Diciembre 2026</td></tr></tbody></table>
        <a href="{MUNICIPAL_BOARD}?start=10">2</a><p>Página 1 de 2</p></html>'''
        page2 = '''<html><table><tbody><tr class="cat-list-row1"><td class="list-title"><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios/2-ordenanza">Aprobación ordenanza</a></td><td class="list-date">02 Diciembre 2026</td></tr></tbody></table><p>Página 2 de 2</p></html>'''
        # eTablon contributes a non-urbanism item; no source is filtered by subject.
        session = FakeSession({
            first: FakeResponse(first, page1),
            second: FakeResponse(second, page2),
            DIPUTACION_BOARD: FakeResponse(DIPUTACION_BOARD, ETABLON),
        })
        adapter = TorralbaDeCalatravaAyuntamientoAdapter()
        adapter.session = session
        result = adapter.read_anuncios(first)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual(len(result.anuncios), 3)
        self.assertIn(second, session.visited)
        self.assertTrue(any(x["titulo"] == "Aprobación ordenanza" for x in result.anuncios))
        self.assertTrue(any(x["categoria"] == "Empleo público" for x in result.anuncios))

    def test_archive_parser_reports_exposed_page_count(self):
        html = '''<table><tr class="cat-list-row0"><td class="list-title"><a href="/ayuntamiento/tabl%C3%B3n-de-anuncios/44-edict">Edicto</a></td><td class="list-date">21 Octubre 2025</td></tr></table><p>Página 1 de 12</p>'''
        rows, total_pages = parse_municipal_archive(html, MUNICIPAL_BOARD)
        self.assertEqual(total_pages, 12)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-10-21")


if __name__ == "__main__":
    unittest.main()
