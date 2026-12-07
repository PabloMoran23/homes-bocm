import unittest
from unittest.mock import patch

from municipio.adapters.cifuentes import (
    ARCHIVE_URL,
    BOARD_URL,
    CifuentesAyuntamientoAdapter,
    parse_archive,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td></tr>'
    )


class CifuentesAnunciosTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_notice_and_explicit_date(self):
        html = '''<article class="entry-content">
          <a href="/wp-content/uploads/2026/12/bolsa-limpiadora.pdf">Relación definitiva de admitidas en bolsa de empleo 02-12-2026</a>
          <a href="/wp-content/uploads/2026/12/bolsa-limpiadora.pdf">Descarga</a>
          <a href="/pagina/aviso-publico/">Aviso público de información 03-12-2026</a>
        </article>'''
        rows = parse_archive(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "Relación definitiva de admitidas en bolsa de empleo 02-12-2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["url_fuente"], ARCHIVE_URL)
        self.assertTrue(rows[0]["url"].startswith("https://"))
        self.assertEqual(rows[1]["titulo"], "Aviso público de información 03-12-2026")
        self.assertEqual(rows[1]["fecha_publicacion"], "2026-12-03")

    def test_shared_reader_follows_more_pages_without_filtering_categories(self):
        first = (
            '<table class="AdvertisementBoardListPanel"><tbody>' +
            _row("11111111-1111-4111-8111-111111111111", "Aviso de farmacia") +
            '</tbody></table><div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'../?page=2\')">Mostrar más</button></div>'
        )
        second = '<ajax-response><component id="id11"><![CDATA[' + _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación inicial del plan", "Urbanismo"
        ) + ']]></component></ajax-response>'
        requested = []

        def fake_fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD_URL, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso de farmacia", "Aprobación inicial del plan"])
        self.assertEqual(len(requested), 2)

    def test_adapter_unions_archive_and_board_rows(self):
        adapter = CifuentesAyuntamientoAdapter("cifuentes")
        board_result = type("R", (), {
            "board_url": BOARD_URL,
            "anuncios": [{"id": "gestiona-a", "documento_id": "id-a", "titulo": "Bando", "url": "https://cifuentes.sedelectronica.es/preview-document/id-a"}],
            "clicks": 2,
            "truncated": False,
        })()
        archive_html = b'<article class="entry-content"><a href="https://files.example.org/pliego.pdf">Pliego de contrato</a></article>'

        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, n): return archive_html

        with patch("municipio.adapters.cifuentes.read_board", return_value=board_result), patch(
            "municipio.adapters.cifuentes.urllib.request.urlopen", return_value=Response()
        ):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando", "Pliego de contrato"})

    def test_empty_live_board_is_reported_as_blocked(self):
        adapter = CifuentesAyuntamientoAdapter("cifuentes")
        board_result = type("R", (), {"anuncios": [], "clicks": 0, "truncated": False})()
        with patch("municipio.adapters.cifuentes.read_board", return_value=board_result):
            with self.assertRaisesRegex(RuntimeError, "tablón oficial de Cifuentes está vacío"):
                adapter.read_anuncios(BOARD_URL)


if __name__ == "__main__":
    unittest.main()
