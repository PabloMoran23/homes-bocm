from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

import requests

from municipio.adapters.castropodame import CastropodameAyuntamientoAdapter, parse_bandomovil_page
from municipio.gestiona_board import BoardResult, parse_rows, read_board


BOARD_URL = "https://castropodame.sedelectronica.es/board/"


def _row(doc_id: str, title: str, summary: str, date: str = "12/03/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_description">' + summary + "</td>"
        '<td class="class_dateFrom">' + date + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class CastropodameGestionaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "ANUNCIO SACRIFICIO CERDOS",
            "Campaña sanitaria 2026",
        )
        rows = parse_rows(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "ANUNCIO SACRIFICIO CERDOS")
        self.assertEqual(rows[0]["descripcion"], "Campaña sanitaria 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-12")
        self.assertEqual(
            rows[0]["url"],
            "https://castropodame.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reader_follows_additional_board_page(self) -> None:
        first = (
            '<table id="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "BANDO", "Aviso vecinal")
            + "</table>"
            '<a class="more_results" id="more" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = (
            "<ajax-response><component id=\"rows\"><![CDATA["
            + _row("22222222-2222-4222-8222-222222222222", "ANUNCIO", "Bases de ayuda")
            + "]]></component></ajax-response>"
        )
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(BOARD_URL, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["BANDO", "ANUNCIO"])

    def test_bandomovil_reader_visits_advertised_archive_pages(self) -> None:
        def post(post_id: int, title: str, date: str) -> str:
            return (
                f'<a class="external" href="/castropodame/{post_id}/0"><div class="post">'
                f'<div class="post-category"><h3>{title}</h3></div>'
                f'<div class="post-publication"><p>{date}</p></div>'
                '<span class="badge">Info General</span>'
                '<div class="comunicadobody">Aviso público.</div>'
                '</div></a>'
            )

        first_page = (
            post(10, "BANDO DE LIMPIEZA", "25-Marzo-2026 10:00")
            + '<a class="numerador" onclick="window.location.href=\'/web.php?pag=0\'">1</a>'
            + '<a class="numerador" onclick="window.location.href=\'/web.php?pag=1\'">2</a>'
        )
        second_page = post(11, "AVISO SANITARIO", "26-Marzo-2026 10:00")

        class FakeResponse:
            def __init__(self, text: str, url: str) -> None:
                self.text = text
                self.url = url

            def raise_for_status(self) -> None:
                return None

        class FakeSession:
            def __init__(self) -> None:
                self.headers = {}
                self.urls: list[str] = []

            def get(self, url: str, timeout: int) -> FakeResponse:
                self.urls.append(url)
                if "aytocastropodame.com" in url:
                    raise requests.HTTPError("simulated municipal page failure")
                text = first_page if "pag=0" in url else second_page
                return FakeResponse(text, url)

        session = FakeSession()
        with patch("municipio.adapters.castropodame.read_board", return_value=BoardResult(BOARD_URL, [], 0, False)), \
             patch("municipio.adapters.castropodame.requests.Session", return_value=session):
            result = CastropodameAyuntamientoAdapter("castropodame").read_anuncios(BOARD_URL)
        self.assertEqual(len(session.urls), 3)
        self.assertTrue(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["BANDO DE LIMPIEZA", "AVISO SANITARIO"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-03-26")


if __name__ == "__main__":
    unittest.main()
