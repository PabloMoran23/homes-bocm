"""Deterministic parser and pagination checks for the Padrenda Gestiona board."""
import unittest

from municipio.gestiona_board import parse_rows, read_board


def _row(
    doc_id: str,
    title: str,
    category: str = "Anuncios",
    expediente: str | None = None,
    published: str = "06/12/2026",
) -> str:
    expediente = expediente or f"{doc_id[:3]}/2026"
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{published}</td>
      <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


def _page(row: str, more: str = "") -> str:
    return f'<table class="AdvertisementBoardListPanel">{row}</table>{more}'


class PadrendaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        doc_id = "35b4eedd-a955-4926-ac26-8f6c04901cb7"
        html = _page(_row(
            doc_id,
            "Variación electores a octubre 2026",
            expediente="935/2026",
            published="12/11/2026",
        ))
        [notice] = parse_rows(html, "https://padrenda.sedelectronica.es/board/")
        self.assertEqual(notice["titulo"], "Variación electores a octubre 2026")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(notice["expediente"], "935/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-12")
        self.assertEqual(notice["url"], f"https://padrenda.sedelectronica.es/preview-document/{doc_id}")

    def test_reads_all_rows_across_wicket_pages(self):
        first_id = "d3a25213-fc1a-458c-92cc-af8643084be4"
        second_id = "8ba715ab-54e3-4735-a759-9d452bb05447"
        more_url = "?wicket:interface=:0:board:more_results::IBehaviorListener:0:&amp;"
        first = _page(_row(first_id, "Notice one"), f'<a class="more_results" onclick="wicketAjaxGet(\'{more_url}\')">Mostrar más</a>')
        second = _page(_row(second_id, "Notice two", "Empleo Público"))
        responses = iter((first, second))

        def fetch(_request):
            return next(responses)

        result = read_board(
            "https://padrenda.sedelectronica.es/board/",
            fetch=fetch,
            delay_s=0,
            sleep=lambda _delay: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
