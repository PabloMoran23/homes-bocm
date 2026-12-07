import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.fuenmayor import BANDOS_URL, FuenmayorAyuntamientoAdapter, parse_bandos_page
from municipio.gestiona_board import BoardResult, parse_rows, read_board


class FuenmayorBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table><tr><td class="class_name">Convocatoria de empleo público</td>
        <td class="class_folderCode">EXP-2026-4</td><td class="class_boardCategory">Personal</td>
        <td class="class_dateFrom">05/12/2026</td><td class="class_description">Una plaza</td>
        <td class="class_folderName">Selección</td></tr></table>'''
        rows = parse_rows(page, "https://fuenmayor.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Personal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(rows[0]["expediente"], "EXP-2026-4")

    def test_reads_multiple_pages(self):
        first = '''<table><tr><td class="class_name">Aviso uno</td></tr></table>
        <a class="more_results" onclick="wicketAjaxGet('/board/?wicket=one')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Aviso dos</td></tr></table>'''
        calls = []
        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://fuenmayor.sedelectronica.es/board/", fetch=fetch,
                            sleep=lambda _: None, delay_s=0)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso uno", "Aviso dos"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_bandos_non_urbanism_notice_is_preserved(self):
        page = '''<article class="item" itemscope>
          <h2><a itemprop="name" href="/index.php/bandos/notice-12">Corte de suministro</a></h2>
          <div itemprop="articleBody">Aviso municipal para el vecindario.
          <a href="/images/bandos/orden.jpg">Orden del día</a></div>
        </article>'''
        rows, next_pages = parse_bandos_page(page)
        self.assertEqual(next_pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["titulo"], "Corte de suministro")
        self.assertEqual(rows[0]["fecha_publicacion"], None)
        self.assertEqual(rows[0]["adjuntos"], [{
            "titulo": "Orden del día", "url": "https://fuenmayor.org/images/bandos/orden.jpg"
        }])

    def test_combines_and_paginates_bandos_source(self):
        first = '''<article class="item" itemscope><h2><a itemprop="name" itemprop2="url"
        href="/index.php/bandos/notice-1">Bando uno</a></h2></article>
        <div class="pagination"><a class="next" href="?start=1">Siguiente</a></div>'''
        second = '''<article class="item" itemscope><h2><a itemprop="name" itemprop2="url"
        href="/index.php/bandos/notice-2">Bando dos</a></h2></article>'''
        # The real template puts itemprop=url on its title link; these fixtures
        # exercise the h2-link fallback while checking source union and paging.
        class Adapter(FuenmayorAyuntamientoAdapter):
            def backfill_licencias(self, out_jsonl): raise NotImplementedError
            def update_licencias(self, out_jsonl, state_path): raise NotImplementedError
            def backfill_proyectos(self, out_jsonl): raise NotImplementedError
            def update_proyectos(self, out_jsonl, state_path): raise NotImplementedError

        with patch("municipio.adapters.fuenmayor.read_board", return_value=BoardResult(
            board_url="https://fuenmayor.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-1", "titulo": "Aviso del tablón"}], clicks=4, truncated=False
        )), patch("municipio.adapters.fuenmayor.fetch_text", side_effect=[first, second, OSError("403")]), \
             patch("municipio.adapters.fuenmayor.time.sleep"):
            result = Adapter("fuenmayor").read_anuncios("https://fuenmayor.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 7)
        self.assertTrue(result.truncated)
        self.assertIn("Bando uno", [row.get("titulo") for row in result.anuncios])
        self.assertIn("Bando dos", [row.get("titulo") for row in result.anuncios])
        self.assertEqual(BANDOS_URL, "https://fuenmayor.org/index.php/ayuntamiento/bandos")


if __name__ == "__main__":
    unittest.main()
