import unittest
from datetime import date
from urllib.parse import parse_qs, urlparse

from municipio.adapters.alcuescar import parse_mirror_page, read_municipal_archive


def _card(title: str, day: int, content_id: int) -> str:
    return (
        '<div class="card"><span class="card-cell">'
        f'<span>lunes, {day} enero 2026</span>'
        f'<a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/{content_id}">{title}</a>'
        '</span></div>'
    )


def _page(start: str, end: str, cards: list[str]) -> str:
    return (
        '<form id="searchForm">'
        '<input name="p_r_p_startDate" value="' + start + '">'
        '<input name="p_r_p_endDate" value="' + end + '">'
        '</form>' + ''.join(cards)
    )


class AlcuescarAnnouncementTests(unittest.TestCase):
    def test_non_urbanism_notice_keeps_date_and_stable_id(self):
        html = _page('01/01/2026', '31/01/2026', [
            _card('Convocatoria de empleo público: auxiliar administrativo', 5, 12345),
        ])
        rows = parse_mirror_page(html)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row['titulo'], 'Convocatoria de empleo público: auxiliar administrativo')
        self.assertEqual(row['fecha_publicacion'], '2026-01-05')
        self.assertEqual(row['url'], 'https://www.alcuescar.es/tablon-de-anuncios/-/asset_publisher/x/content/id/12345')
        self.assertTrue(row['id'].startswith('alcuescar-anuncio-'))
        self.assertEqual(row['id'], parse_mirror_page(html)[0]['id'])

    def test_archive_splits_capped_page_and_visits_both_ranges(self):
        seen = []

        def fake_fetch(url):
            query = parse_qs(urlparse(url).query)
            start = query['p_r_p_startDate'][0]
            end = query['p_r_p_endDate'][0]
            seen.append((start, end))
            if start == '01/01/2026' and end == '02/01/2026':
                # The municipal archive caps a result page at 100. Splitting
                # this range must recover two distinct, smaller pages.
                cards = [_card(f'Notice {n}', 1 if n < 50 else 2, 1000 + n) for n in range(100)]
            elif start == '01/01/2026' and end == '01/01/2026':
                cards = [_card('Notice first day', 1, 1)]
            elif start == '02/01/2026' and end == '02/01/2026':
                cards = [_card('Notice second day', 2, 2)]
            else:
                cards = []
            return _page(start, end, cards)

        rows, requests, truncated = read_municipal_archive(
            fetch=fake_fetch, today=date(2026, 1, 2), start_date=date(2026, 1, 1), max_requests=8,
        )
        self.assertEqual(requests, 3)
        self.assertFalse(truncated)
        self.assertEqual({row['titulo'] for row in rows}, {'Notice first day', 'Notice second day'})
        self.assertEqual(len(seen), 3)


if __name__ == '__main__':
    unittest.main()
