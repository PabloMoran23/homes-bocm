import unittest
from urllib.request import Request

from municipio.adapters.o_rosal import ORosalAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(doc_id, title, category):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class ORosalBoardTests(unittest.TestCase):
    def test_adapter_reads_non_urbanism_notice(self):
        adapter = ORosalAyuntamientoAdapter("o-rosal", {"request_delay_s": 0})
        html = row("11111111-1111-4111-8111-111111111111", "Bases San Silvestre", "Anuncios")
        def fetch(request: Request) -> str:
            return html
        result = read_board("https://orosal.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Bases San Silvestre")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["url"], "https://orosal.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertEqual(adapter.slug, "o-rosal")

    def test_reads_all_pages(self):
        first = row("11111111-1111-4111-8111-111111111111", "Bases San Silvestre", "Anuncios")
        first += '<a class="more_results" onclick="wicketAjaxGet(\'/board/more\')">Mostrar máis</a>'
        second = row("22222222-2222-4222-8222-222222222222", "Aprobación padrón", "Edictos")
        def fetch(request: Request) -> str:
            return first if request.full_url.endswith("/board/") else second
        result = read_board("https://orosal.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Bases San Silvestre", "Aprobación padrón"})


if __name__ == "__main__":
    unittest.main()
