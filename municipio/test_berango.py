import unittest
from urllib.request import Request

from municipio.adapters.berango import BerangoAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class BerangoAdapterTests(unittest.TestCase):
    def test_adapter_uses_board_reader_and_preserves_non_urbanism_notice(self):
        adapter = BerangoAyuntamientoAdapter("berango")
        self.assertEqual(adapter.base_url, "https://berango.egoitzaelektronikoa.eus")
        html = row("aab30dfa-d08f-455e-a237-dd2cbb866f1c", "Convocatoria de pleno", "26/11/2026")
        from municipio.gestiona_board import parse_rows
        notices = parse_rows(html, "https://berango.egoitzaelektronikoa.eus/board/")
        self.assertEqual(notices[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-11-26")
        self.assertEqual(notices[0]["url"], "https://berango.egoitzaelektronikoa.eus/preview-document/aab30dfa-d08f-455e-a237-dd2cbb866f1c")

    def test_reader_visits_second_page(self):
        first = (row("aab30dfa-d08f-455e-a237-dd2cbb866f1c", "Convocatoria", "26/11/2026")
                 + '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>')
        second = row("a56d9967-696d-401e-8a5f-e40389f1cd64", "Subvenciones", "25/11/2026")
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board("https://berango.egoitzaelektronikoa.eus/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(seen[1].endswith("/next"))


if __name__ == "__main__":
    unittest.main()
