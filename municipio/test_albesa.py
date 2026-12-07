from __future__ import annotations

import unittest

from municipio.adapters.albesa import read_board


def _row(doc_id: str, title: str, procedure: str, category: str, description: str, posted: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{posted}</td>
    </tr>"""


def _page(*rows: str, next_href: str | None = None) -> str:
    next_link = f'<a rel="next" href="{next_href}">Següent</a>' if next_href else ""
    return f"""<html><table class="AdvertisementBoardListPanel">
      <tr class="headers"><th>Document</th></tr>{''.join(rows)}</table>{next_link}</html>"""


class AlbesaBoardTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_with_source_metadata(self):
        html = _page(_row(
            "b9de80e1-33d9-4c29-9f22-3a4b9d1c6a19",
            "Oferta pública d'ocupació",
            "Planificació i Ordenació de Personal",
            "Anuncis",
            "Anunci d'aprovació de l'oferta pública",
            "04/12/2026",
        ))
        result = read_board("https://albesa.eadministracio.cat/board", fetch=lambda _: html)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["id"], "albesa-gestiona-b9de80e1-33d9-4c29-9f22-3a4b9d1c6a19")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["procedimiento"], "Planificació i Ordenació de Personal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["expediente"], "12/2026")

    def test_reads_and_deduplicates_multiple_pages(self):
        first_url = "https://albesa.eadministracio.cat/board"
        second_url = "https://albesa.eadministracio.cat/board?page=2"
        page_one = _page(
            _row("00000000-0000-0000-0000-000000000001", "Anunci laboral", "Personal", "Anuncis", "Convocatòria", "01/12/2026"),
            next_href="/board?page=2",
        )
        page_two = _page(
            _row("00000000-0000-0000-0000-000000000002", "Aprovació d'una ordenança", "Normativa", "Anuncis", "Exposició pública", "02/12/2026"),
            _row("00000000-0000-0000-0000-000000000001", "Anunci laboral", "Personal", "Anuncis", "Convocatòria", "01/12/2026"),
        )
        requested: list[str] = []

        def fake_fetch(url: str) -> str:
            requested.append(url)
            return {first_url: page_one, second_url: page_two}[url]

        result = read_board(first_url, fetch=fake_fetch)
        self.assertEqual(requested, [first_url, second_url])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)

    def test_marks_failed_later_page_as_truncated(self):
        first_url = "https://albesa.eadministracio.cat/board"
        page = _page(
            _row("00000000-0000-0000-0000-000000000001", "Avís", "Avisos", "Anuncis", "Tall de camí", "01/12/2026"),
            next_href="/board?page=2",
        )

        def fake_fetch(url: str) -> str:
            if url == first_url:
                return page
            raise OSError("temporary read failure")

        result = read_board(first_url, fetch=fake_fetch)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
