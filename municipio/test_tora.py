"""Deterministic tests for Torà's configured shared Gestiona board."""
from __future__ import annotations

import unittest
from urllib.parse import parse_qs, urlparse
from urllib.request import Request

from municipio.adapters.tora import _read_etaule
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str = "Urbanisme") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procediment d'exposició</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripció de l'anunci</td>
      <td class="class_dateFrom">02/12/2026</td>
    </tr>'''


def _page(row: str, more: bool) -> str:
    button = ('<a class="more_results" '
              'onclick="WicketAjaxGet(\'/board?next=1\')">Més</a>') if more else ""
    return (f'<table class="AdvertisementBoardListPanel">{row}</table>'
            f'<div id="id12">{button}</div>')


class ToraBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_next_page(self):
        first = _page(_row("11111111-1111-1111-1111-111111111111", "Oferta de treball", "Personal"), True)
        second = _page(_row("22222222-2222-2222-2222-222222222222", "Aprovació d'ordenança", "Normativa"), False)
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board("https://tora.eadministracio.cat/board/", fetch=fetch,
                            delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios],
                         ["Oferta de treball", "Aprovació d'ordenança"])
        self.assertEqual(result.anuncios[0]["categoria"], "Personal")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")

    def test_reads_all_etaule_pages_and_keeps_non_urbanism_category(self):
        notices = [
            {"id_edicte": "101", "titol": "Convocatòria de personal", "descripcio": "Bases",
             "data_publicacio": "2026-12-02", "data_retirada": "2026-12-20",
             "tags": ["ACTIU"], "classificacions": [{"concepte": "Tipus", "categoria": "Personal"}]},
            {"id_edicte": "102", "titol": "Aprovació d'ordenança", "descripcio": "Text",
             "data_publicacio": "2026-11-02", "data_retirada": "2026-11-20",
             "tags": ["HISTORIC"], "classificacions": [{"concepte": "Tipus", "categoria": "Normativa"}]},
        ]
        calls = []

        def fake_json(url, payload):
            calls.append(url)
            query = parse_qs(urlparse(url).query)
            if url.endswith("/edictes") or "/edictes?" in url:
                page = int(query["page"][0])
                return {"totalEdictes": 2, "edictes": [notices[page]]}
            if "/edictes/101?" in url:
                return {"id_edicte": "101", "documents": [{"uuidEdicte": "file-101"}]}
            if "/edictes/102?" in url:
                return {"id_edicte": "102", "documents": []}
            self.fail(f"Unexpected source URL: {url}")

        rows, requests, truncated = _read_etaule(fake_json)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(requests, 3)  # second listing page plus two detail pages
        self.assertEqual(rows[0]["id"], "tauler-tora-2522340003-101")
        self.assertEqual(rows[0]["categoria"], ["Tipus / Personal"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertIn("/documents/file-101/info?ens=2522340003", rows[0]["adjuntos"][0]["url"])
        self.assertEqual(rows[1]["estado_original"], ["HISTORIC"])


if __name__ == "__main__":
    unittest.main()
