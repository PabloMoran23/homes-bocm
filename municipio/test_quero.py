import unittest
from unittest.mock import patch

from municipio.adapters.quero import BOARD_URLS, QueroAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_dateFrom">07/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class QueroAdapterTests(unittest.TestCase):
    def test_reads_all_official_lists_and_unions_without_duplicates(self):
        general = {"id": "stable-1", "titulo": "Bando de fiestas", "url": BOARD_URLS[0]}
        regulation = {"id": "stable-2", "titulo": "Ordenanza", "url": BOARD_URLS[1]}
        duplicate = dict(general, url=BOARD_URLS[1])
        results = {
            BOARD_URLS[0]: (general,),
            BOARD_URLS[1]: (duplicate, regulation),
            BOARD_URLS[2]: (),
        }

        def fake_read(url, **kwargs):
            from municipio.gestiona_board import BoardResult
            return BoardResult(url, list(results[url]), 1, False)

        adapter = QueroAyuntamientoAdapter("quero")
        with patch("municipio.adapters.quero.read_board", side_effect=fake_read):
            result = adapter.read_anuncios(BOARD_URLS[0])
        self.assertEqual([row["id"] for row in result.anuncios], ["stable-1", "stable-2"])
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)

    def test_shared_reader_captures_non_urban_notice_across_pages(self):
        first = '<table>' + _row("11111111-1111-4111-8111-111111111111", "Bando fiestas", "Anuncios") + '</table>'
        first += '<div class="more_results" id="id26"><a onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "Empleo Público") + '</table>'
        responses = iter((first, second))
        result = read_board(
            BOARD_URLS[0],
            delay_s=0,
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Bando fiestas", "Bolsa de empleo"])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-07")


if __name__ == "__main__":
    unittest.main()
