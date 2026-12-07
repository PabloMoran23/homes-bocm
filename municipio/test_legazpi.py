import unittest
from unittest.mock import patch

import requests

from municipio.adapters.legazpi import BOARD_URL, MUNICIPAL_LIST_URL, LegazpiAyuntamientoAdapter


def page(rows, next_url=""):
    link = f'<a rel="next" href="{next_url}">Siguiente</a>' if next_url else ""
    return f'''<html><table class="AdvertisementBoardListPanel"><tbody>{rows}</tbody></table>
    <nav class="pagination">{link}</nav></html>'''


def row(doc_id, title, expediente, category, published):
    return f'''<tr>
      <td class="class_name"><a class="gIconLink" title="{title}"
        href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class LegazpiBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_all_pages(self):
        first_id = "10000000-0000-0000-0000-000000000001"
        second_id = "20000000-0000-0000-0000-000000000002"
        second_url = BOARD_URL + "?page=2"
        documents = {
            BOARD_URL: page(row(first_id, "Aprobación de ordenanza", "12/2026", "Normativa", "03/12/2026"), second_url),
            second_url: page(row(second_id, "Convocatoria de empleo", "14/2026", "Empleo Público", "04/12/2026")),
            MUNICIPAL_LIST_URL: '''<table><tbody class="fs-load-more-container"><tr class="fs-load-more-item">
              <td>05/12/2026</td><td>31/12/2026</td><td>Calendario de fiestas locales 2026</td>
              <td>Área municipal</td><td><a href="/files/fiestas.pdf">Anuncio</a></td>
            </tr></tbody></table>''',
        }

        class Response:
            def __init__(self, url):
                self.url = url
                self.text = documents[url]

            def raise_for_status(self):
                pass

        class Session:
            def __init__(self):
                self.headers = {}
                self.visited = []

            def get(self, url, timeout):
                self.visited.append(url)
                return Response(url)

        with patch("municipio.adapters.legazpi.requests.Session", Session):
            result = LegazpiAyuntamientoAdapter().read_anuncios(BOARD_URL)

        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        notice = next(item for item in result.anuncios if item["categoria"] == "Normativa")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["url"], f"https://legazpi.egoitzaelektronikoa.eus/preview-document/{first_id}")
        self.assertTrue(notice["id"].startswith("legazpi-notice-"))

    def test_stops_on_repeated_page_link_and_flags_gap(self):
        doc_id = "30000000-0000-0000-0000-000000000003"
        second_url = BOARD_URL + "?page=2"
        documents = {
            BOARD_URL: page(row(doc_id, "Bando", "1/2026", "Otros", "01/12/2026"), second_url),
            second_url: page(row(doc_id, "Bando", "1/2026", "Otros", "01/12/2026"), second_url),
            MUNICIPAL_LIST_URL: '<table><tbody class="fs-load-more-container"></tbody></table>',
        }

        class Response:
            def __init__(self, url):
                self.url, self.text = url, documents[url]

            def raise_for_status(self):
                pass

        class Session:
            def __init__(self):
                self.headers = {}

            def get(self, url, timeout):
                return Response(url)

        with patch("municipio.adapters.legazpi.requests.Session", Session):
            result = LegazpiAyuntamientoAdapter().read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)

    def test_keeps_rows_and_marks_failed_page_truncated(self):
        doc_id = "40000000-0000-0000-0000-000000000004"
        failed_url = BOARD_URL + "?page=2"
        documents = {
            BOARD_URL: page(row(doc_id, "Bando", "1/2026", "Otros", "01/12/2026"), failed_url),
            MUNICIPAL_LIST_URL: '<table><tbody class="fs-load-more-container"></tbody></table>',
        }

        class Response:
            def __init__(self, url):
                self.url, self.text = url, documents[url]

            def raise_for_status(self):
                pass

        class Session:
            def __init__(self):
                self.headers = {}

            def get(self, url, timeout):
                if url == failed_url:
                    raise requests.ConnectionError("temporary unavailable")
                return Response(url)

        with patch("municipio.adapters.legazpi.requests.Session", Session):
            result = LegazpiAyuntamientoAdapter().read_anuncios(BOARD_URL)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
