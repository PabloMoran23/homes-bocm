import unittest

from municipio.adapters.lancara import BOARD_URL, LancaraAyuntamientoAdapter, parse_notices


def row(doc_id, title, expediente, procedure, category, description, date):
    return f'''<tr><td class="class_name"><a href="https://lancara.sedelectronica.gal/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">{expediente}</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">{description}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def page(rows, more=None):
    button = f'<button onclick="wicketAjaxGet(\'{more}\')">Máis</button>' if more else ''
    return f'<div id="ida"><table class="AdvertisementBoardListPanel"><tbody>{rows}</tbody></table>{button}</div>'


class LancaraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        markup = page(row("11111111-1111-4111-8111-111111111111", "Bases selección", "7/2026", "Seleccións de Persoal", "Anuncios", "Bases para selección", "02/12/2026"))
        record, = parse_notices(markup)
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Seleccións de Persoal")
        self.assertEqual(record["expediente"], "7/2026")
        self.assertEqual(record["fecha_publicacion"], "2026-12-02")
        self.assertTrue(record["url"].startswith("https://lancara.sedelectronica.gal/preview-document/"))

    def test_wicket_pagination_collects_all_pages_and_deduplicates(self):
        id1 = "11111111-1111-4111-8111-111111111111"
        id2 = "22222222-2222-4222-8222-222222222222"
        url1, url2 = "?page=2", "?page=3"
        first = '<div id="AdvertisementBoardListPanel">' + page(row(id1, "Acta", "1/2026", "Órganos", "Anuncios", "Acta", "01/12/2026"), url1) + '</div>'
        second_fragment = page(row(id1, "Acta", "1/2026", "Órganos", "Anuncios", "Acta", "01/12/2026") + row(id2, "Subvención", "2/2026", "Subvencións", "Convocatorias", "Axudas", "30/11/2026"), url2)
        final_fragment = page(row(id2, "Subvención", "2/2026", "Subvencións", "Convocatorias", "Axudas", "30/11/2026"))
        responses = {BOARD_URL: first, "https://lancara.sedelectronica.gal/board?page=2": f'<ajax-response><component id="x"><![CDATA[{second_fragment}]]></component></ajax-response>', "https://lancara.sedelectronica.gal/board?page=3": f'<ajax-response><component id="x"><![CDATA[{final_fragment}]]></component></ajax-response>'}
        calls = []
        def fetch(url, headers):
            calls.append(url)
            return responses[url]
        result = LancaraAyuntamientoAdapter.read_board(BOARD_URL, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
