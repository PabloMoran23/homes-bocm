import unittest
from urllib.parse import urlparse

from municipio.adapters.alonsotegi import (
    BASQUE_BOARD,
    SPANISH_BOARD,
    AlonsotegiAyuntamientoAdapter,
    parse_notice_page,
)


def page(rows, total):
    items = "".join(
        '<li><div class="CSPJobVacancyContainer"><table><tr><td class="CSPFileName">'
        f'<a href="{href}" title="{title}">{title}</a>'
        "</td></tr></table></div></li>"
        for title, href in rows
    )
    return (
        '<div id="DeltaPlaceHolderMain"><div class="ms-WPBody">'
        f"<span>Resultados 1 - {len(rows)} de {total}</span><ul>{items}</ul></div></div>"
    )


class AlonsotegiNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_absolute_attachment(self):
        html = page(
            [("Exposición pública del censo electoral para sorteo de jurado", "/Tablondeanuncios/Documents/jurado.pdf")],
            1,
        )
        records, total = parse_notice_page(html, SPANISH_BOARD, "alonsotegi-tablero-es")
        self.assertEqual(total, 1)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Exposición pública del censo electoral para sorteo de jurado")
        self.assertEqual(records[0]["url"], "https://www.alonsotegi.eus/Tablondeanuncios/Documents/jurado.pdf")
        self.assertIsNone(records[0].get("fecha_publicacion"))

    def test_reader_visits_all_pages_and_unions_the_two_official_lists(self):
        pages = {
            SPANISH_BOARD: page(
                [(f"Aviso municipal {n}", f"/es-ES/Soy-de-alonsotegi/Tablondeanuncios/Documents/es-{n}.pdf") for n in range(1, 6)],
                6,
            ),
            SPANISH_BOARD + "?page=2": page(
                [("Información sobre el calendario de fiestas", "/es-ES/Soy-de-alonsotegi/Tablondeanuncios/Documents/fiestas.pdf")], 6
            ),
            BASQUE_BOARD: page(
                [(f"Udal iragarkia {n}", f"/eu-ES/Alonsotegikoa-naiz/Iragarkitaula/Documents/eu-{n}.pdf") for n in range(1, 6)],
                6,
            ),
            BASQUE_BOARD + "?page=2": page(
                [("Udal egutegiari buruzko informazioa", "/eu-ES/Alonsotegikoa-naiz/Iragarkitaula/Documents/egutegia.pdf")], 6
            ),
        }
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return pages[url]

        adapter = AlonsotegiAyuntamientoAdapter(
            "alonsotegi", config={"fetch_page": fake_fetch, "request_delay_s": 0}, base_url="https://www.alonsotegi.eus"
        )
        result = adapter.read_anuncios(SPANISH_BOARD)
        self.assertEqual(len(visited), 4)
        self.assertEqual(len(result.anuncios), 12)
        self.assertFalse(result.truncated)
        self.assertTrue(any("calendario de fiestas" in item["titulo"].lower() for item in result.anuncios))
        self.assertEqual({urlparse(url).scheme for url in (item["url"] for item in result.anuncios)}, {"https"})


if __name__ == "__main__":
    unittest.main()
