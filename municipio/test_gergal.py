import unittest

from municipio.adapters.gergal import collect_seat_pages, parse_seat_board


def board_page(rows, next_url=None):
    next_link = f'<a rel="next" href="{next_url}">Siguiente</a>' if next_url else ""
    return f'''<html><table class="AdvertisementBoardListPanel">
      <thead><tr><th>Documento</th><th>Expediente</th><th>Procedimiento</th>
      <th>Categoría</th><th>Descripción</th><th>Fecha de Publicación</th></tr></thead>
      <tbody>{rows}</tbody></table>{next_link}</html>'''


def row(title, doc_id, category, published):
    return f'''<tr><td><a href="/preview-document/{doc_id}">{title}</a></td>
      <td>EXP-{doc_id}</td><td>Información pública</td><td>{category}</td>
      <td>Texto de ejemplo</td><td>{published}</td></tr>'''


class GergalNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = board_page(row("Convocatoria de sesión plenaria", "one", "Órganos de gobierno", "04/12/2026"))
        records, next_pages = parse_seat_board(html)
        self.assertEqual(next_pages, [])
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Convocatoria de sesión plenaria")
        self.assertEqual(notice["categoria"], "Órganos de gobierno")
        self.assertEqual(notice["procedimiento"], "Información pública")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["url"], "https://sede.gergal.es/preview-document/one")

    def test_collects_all_pages_and_deduplicates(self):
        first_url = "https://sede.gergal.es/board"
        second_url = "https://sede.gergal.es/board?page=2"
        pages = {
            first_url: (board_page(row("Convocatoria", "one", "Pleno", "01/12/2026"), second_url), first_url),
            second_url: (board_page(row("Subvención", "two", "Subvenciones y Ayudas", "02/12/2026")), second_url),
        }
        records, pages_visited, truncated = collect_seat_pages(first_url, pages.__getitem__)
        self.assertEqual(pages_visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([notice["titulo"] for notice in records], ["Convocatoria", "Subvención"])

    def test_repeated_page_is_reported_as_incomplete(self):
        url = "https://sede.gergal.es/board"
        html = board_page(row("Aviso", "one", "Alcaldía", "01/12/2026"), url)
        records, pages_visited, truncated = collect_seat_pages(url, lambda target: (html, target))
        self.assertEqual(len(records), 1)
        self.assertEqual(pages_visited, 1)
        self.assertTrue(truncated)


if __name__ == "__main__":
    unittest.main()
