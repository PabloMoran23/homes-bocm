import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.la_pedraja_de_portillo import _news_next_page, parse_news_page


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="https://lapedrajadeportillo.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">12/2026</td><td class="class_folderName">Aviso municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">06/12/2026</td></tr>'''


class LaPedrajaNoticeReaderTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = (
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público")
            + '</tbody></table><a class="more_results" onclick="wicketAjaxGet(\'/next?token=2\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row("00000000-0000-0000-0000-000000000002", "Aviso sobre la biblioteca", "Servicios") + '</tbody></table>'
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://lapedrajadeportillo.sedelectronica.es/board/",
            fetch=fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Servicios")
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso sobre la biblioteca")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-06")

    def test_news_archive_parser_keeps_notice_and_follows_page(self):
        page = '''<div class="dipva-aytos-3-columnas-vertical">
        <div class="journal-content-article" data-analytics-asset-id="12345" data-analytics-asset-title="Aprobación inicial del presupuesto">
        <a href="/web/aytopedrajaportillo/-/presupuesto-2026">Aprobación inicial del presupuesto</a>
        </div></div><a href="/al-dia/noticias?p=2">Página 2</a>'''
        records, _ = parse_news_page(page, "https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/noticias")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Aprobación inicial del presupuesto")
        self.assertEqual(records[0]["source"], "portal_municipal_al_dia")
        self.assertEqual(
            _news_next_page(page, "https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/noticias", 1),
            "https://lapedrajadeportillo.ayuntamientosdevalladolid.es/al-dia/noticias?p=2",
        )


if __name__ == "__main__":
    unittest.main()
