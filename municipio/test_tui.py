import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.tui import TuiAyuntamientoAdapter


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td><td class="class_folderCode">EXP-{doc_id}</td>
    <td class="class_folderName">{procedure}</td><td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td><td class="class_dateFrom">04/12/2026</td>
    <td><a href="/preview-document/{doc_id}">documento</a></td></tr>'''


def _page(*rows: str, more: str = "") -> str:
    return '<table id="results"><tbody>' + "".join(rows) + '</tbody></table>' + more


class TuiNoticeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_metadata(self):
        page = _page(_row("11111111-1111-4111-8111-111111111111", "Convocatoria de pleno", "Anuncios", "Convocatoria de O Pleno"))
        records = parse_rows(page, "https://concellotui.sedelectronica.gal/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["procedimiento"], "Convocatoria de O Pleno")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(records[0]["url"].startswith("https://concellotui.sedelectronica.gal/preview-document/"))

    def test_reads_all_ajax_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        more1 = '<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next1\')">Máis publicacións</a>'
        first = _page(_row(first_id, "Convocatoria de pleno", "Anuncios", "Pleno"), more=more1)
        next_page = '<ajax-response><component id="rows"><![CDATA[' + _page(
            _row(first_id, "Convocatoria de pleno", "Anuncios", "Pleno"),
            _row(second_id, "Beca deportiva", "Axudas e Subvencións", "Actividades ou Cursos"),
            more='<a id="pager" class="more_results" href="#" onclick="wicketAjaxGet(\'/next2\')">Máis publicacións</a>',
        ) + ']]></component></ajax-response>'
        last_page = '<ajax-response><component id="rows"><![CDATA[' + _page(
            _row(second_id, "Beca deportiva", "Axudas e Subvencións", "Actividades ou Cursos")
        ) + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        responses = {"https://concellotui.sedelectronica.gal/next1": next_page,
                     "https://concellotui.sedelectronica.gal/next2": last_page}
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if request.full_url.endswith("/board/") else responses[request.full_url]

        result = read_board("https://concellotui.sedelectronica.gal/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 3)
        self.assertIn("Axudas e Subvencións", {row.get("categoria") for row in result.anuncios})

    def test_adapter_uses_shared_gestiona_reader(self):
        adapter = TuiAyuntamientoAdapter("tui", {"user_agent": "tests"})
        self.assertEqual(adapter.base_url, "https://concellotui.sedelectronica.gal")


if __name__ == "__main__":
    unittest.main()
