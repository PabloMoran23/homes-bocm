import unittest
from unittest.mock import patch

from municipio.adapters.soraluze_placencia_de_las_armas import (
    BOARD_URL,
    SoraluzePlacenciaDeLasArmasAdapter,
    parse_gazette_page,
)


def result_page(title, day, href, next_href=None, page=1, pages=1):
    next_link = (
        f'<a href="{next_href}">Siguiente</a>' if next_href else '<a href="#">Siguiente</a>'
    )
    return f"""<html><table><tr><td><h2><a href="{href}">{title}</a></h2>
      <p>nº de boletín: <b>10</b> Fecha: <b>{day}</b> Página: <b>2</b></p>
      </td></tr></table><p>Página {page} de {pages}</p>{next_link}</html>"""


def detail(title, date, path):
    return (
        "https://egoitza.gipuzkoa.eus/es/bog?"
        "_BoletinOficial_WAR_LEEboletinOficialportlet_myaction=detalleAnuncio&"
        f"_BoletinOficial_WAR_LEEboletinOficialportlet_url=https%3A%2F%2Fssl4.gipuzkoa.net%2Fcastell%2Fbog%2F{path}.htm&"
        f"_BoletinOficial_WAR_LEEboletinOficialportlet_pdf=https%3A%2F%2Fssl4.gipuzkoa.net%2Fcastell%2Fbog%2F{path}.pdf"
    )


class FakeResponse:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self):
        self.get_calls = []
        self.post_calls = []

    def get(self, url, **kwargs):
        self.get_calls.append(url)
        if len(self.get_calls) == 1:
            return FakeResponse(
                BOARD_URL,
                '<form action="/submitBusquedaAvanzada"><input name="token" value="x"></form>',
            )
        second = result_page(
            "Aprobación definitiva del presupuesto municipal", "2025-02-11",
            detail("unused", "2025-02-11", "2025/02/11/c2500101"), page=2,
        )
        return FakeResponse(url, second)

    def post(self, url, data, **kwargs):
        self.post_calls.append(data)
        next_href = "https://egoitza.gipuzkoa.eus/es/bog?page=2"
        first = result_page(
            "Oferta pública de empleo municipal", "2025-02-10",
            detail("unused", "2025-02-10", "2025/02/10/c2500100"),
            next_href=next_href, page=1, pages=2,
        )
        return FakeResponse("https://egoitza.gipuzkoa.eus/es/bog?page=1", first)

    def close(self):
        pass


class SoraluzeNoticeAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_absolute_attachment(self):
        page = result_page(
            "Oferta pública de empleo municipal", "2025-02-10",
            detail("unused", "2025-02-10", "2025/02/10/c2500100"),
        )
        parsed = parse_gazette_page(page, BOARD_URL)
        self.assertEqual(len(parsed.notices), 1)
        notice = parsed.notices[0]
        self.assertEqual(notice["titulo"], "Oferta pública de empleo municipal")
        self.assertEqual(notice["fecha_publicacion"], "2025-02-10")
        self.assertTrue(notice["url"].startswith("https://"))
        self.assertTrue(notice["adjuntos"][0]["url"].startswith("https://"))

    def test_final_page_javascript_pager_is_not_a_missing_page(self):
        page = result_page(
            "Exposición pública de presupuesto", "2025-02-10",
            detail("unused", "2025-02-10", "2025/02/10/c2500100"),
            page=2, pages=2,
        ).replace('href="#"', 'href="javascript:;"')
        parsed = parse_gazette_page(page, BOARD_URL)
        self.assertIsNone(parsed.next_url)
        self.assertEqual(parsed.total_pages, 2)

    def test_read_follows_next_page_and_returns_union(self):
        session = FakeSession()
        adapter = SoraluzePlacenciaDeLasArmasAdapter("soraluze-placencia-de-las-armas")
        with patch(
            "municipio.adapters.soraluze_placencia_de_las_armas.requests.Session",
            return_value=session,
        ):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(session.post_calls[0]["_BoletinOficial_WAR_LEEboletinOficialportlet_inputOrgano"], "106")
        self.assertEqual(
            {notice["fecha_publicacion"] for notice in result.anuncios},
            {"2025-02-10", "2025-02-11"},
        )


if __name__ == "__main__":
    unittest.main()
