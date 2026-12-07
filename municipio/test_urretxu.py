from __future__ import annotations

import unittest
from urllib.parse import urljoin

from municipio.adapters.urretxu import BOARD_URL, EUSKERA_NOTICES_URL, UrretxuAyuntamientoAdapter


def listing(title: str, article: str, date_text: str, next_page: str | None = None) -> str:
    pager = f'<ul class="pagination"><li><a class="page-link" href="{next_page}">2</a></li></ul>' if next_page else ""
    return f'''<html><table class="com-content-category__table"><tbody>
      <tr class="cat-list-row0"><th class="list-title"><a href="{article}">{title}</a></th>
      <td>{date_text}</td><td>Udala</td><td>3</td></tr>
      </tbody></table>{pager}</html>'''


def detail(title: str, body: str) -> str:
    return f'''<html><h1>{title}</h1><div class="article-info">07 Enero 2025</div>
      <div class="com-content-article__body"><p>{body}</p>
      <a href="/documents/public-notice.pdf">Aviso PDF</a></div></html>'''


class UrretxuBoardTests(unittest.TestCase):
    def test_paginates_and_captures_non_urbanism_notice(self):
        page2 = BOARD_URL + "&start=10"
        article_one = urljoin(BOARD_URL, "/es/component/content/article/avocacion/?catid=639")
        article_two = urljoin(BOARD_URL, "/es/component/content/article/eleccion-juez-paz/?catid=639")
        responses = {
            BOARD_URL: listing("Avocación de competencias", article_one, "25 10 06", "?Itemid=0&amp;start=10"),
            page2: listing("Convocatoria elección Juez de Paz", article_two, "23 09 20"),
            EUSKERA_NOTICES_URL: '<html><section id="iragarki-taula"></section></html>',
            article_one: detail("Avocación de competencias", "Acuerdo de delegación de competencias municipales."),
            article_two: detail("Convocatoria elección Juez de Paz", "Se convoca el proceso público de elección."),
        }
        adapter = UrretxuAyuntamientoAdapter("urretxu", {"_fetch": responses.__getitem__})
        result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        notice = next(row for row in result.anuncios if "Juez de Paz" in row["titulo"])
        self.assertEqual(notice["fecha_publicacion"], "2023-09-20")
        self.assertEqual(notice["categoria"], "Tablón de Anuncios")
        self.assertIn("proceso público", notice["descripcion"])
        self.assertEqual(notice["adjuntos"][0]["url"], "https://www.urretxu.eus/documents/public-notice.pdf")
        self.assertEqual(result.clicks, 4)

    def test_listing_date_uses_documented_year_month_day_order(self):
        row, pages = UrretxuAyuntamientoAdapter.parse_listing(
            listing("Avocación", "/es/component/content/article/a/?catid=639", "25 10 06"), BOARD_URL
        )
        self.assertEqual(row[0]["fecha_publicacion"], "2025-10-06")
        self.assertEqual(pages, [])

    def test_basque_mirror_date_and_article_are_exposed(self):
        rows = UrretxuAyuntamientoAdapter.parse_euskera_mirror(
            '''<section id="iragarki-taula"><div class="sppb-addon-article">
            <h4><a href="/eu/component/content/article/oharra/?catid=640">Herri-jaia</a></h4>
            <div class="sppb-article-info-wrap">05 Maiatza 2026</div></div></section>''',
            EUSKERA_NOTICES_URL,
        )
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-05")
        self.assertEqual(rows[0]["url"], "https://www.urretxu.eus/eu/component/content/article/oharra/?catid=640")


if __name__ == "__main__":
    unittest.main()
