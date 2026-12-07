import unittest

from municipio.adapters.logrosan import parse_archive_detail, parse_archive_page, parse_sitex
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">12/2026</td><td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso municipal</td><td class="class_dateFrom">04/12/2026</td></tr>'
    )


class LogrosanAdapterTests(unittest.TestCase):
    def test_sitex_parser_preserves_official_procedures_and_dates(self):
        html = """
        <table>
          <tr><td>Figura urbanística</td><td>Plan General Municipal</td></tr>
          <tr><td>Ámbito territorial</td><td>Logrosán | 362</td></tr>
          <tr><td>Estado</td><td>En trámite</td></tr>
        </table>
        <table><tr><th>TRÁMITES</th></tr>
          <tr><td>28/04/2023</td><td>Información pública de la aprobación provisional en DOE</td></tr>
        </table>
        """
        row = parse_sitex(html, "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37076")
        self.assertEqual(row["titulo"], "Plan General Municipal")
        self.assertEqual(row["fecha"], None)
        self.assertEqual(row["procedimientos"], [{
            "fecha": "2023-04-28",
            "procedimiento": "Información pública de la aprobación provisional en DOE",
        }])

    def test_archive_parser_keeps_municipal_mirror_notice_and_next_page(self):
        html = """
        <div><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/1234">
          BOP-2026-5163 - Aprobación inicial de ordenanzas
        </a></div>
        <a href="/tablon-de-anuncios?p_p_id=next">Siguiente</a>
        """
        rows, next_page = parse_archive_page(html, "https://www.logrosan.es/tablon-de-anuncios")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["referencia"], "BOP-2026-5163")
        self.assertEqual(next_page, "https://www.logrosan.es/tablon-de-anuncios?p_p_id=next")

    def test_archive_detail_parser_keeps_date_and_document_link(self):
        html = """
        <div class="journal-content-article">
          <span class="date">29 noviembre 2026</span>
          <div class="links-wrapper"><a href="https://bop.dip-caceres.es/doc.pdf">Documento oficial</a></div>
        </div>
        """
        detail = parse_archive_detail(html, "https://www.logrosan.es/tablon-de-anuncios/id/123")
        self.assertEqual(detail["fecha_publicacion"], "2026-11-29")
        self.assertEqual(detail["adjuntos"], [{
            "titulo": "Documento oficial", "url": "https://bop.dip-caceres.es/doc.pdf",
        }])

    def test_gestiona_shared_reader_paginates_without_subject_filter(self):
        board = "https://logrosan.sedelectronica.es/board/"
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "BANDO CORTE DE AGUA") + '</table>'
            '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/next1\')">Mostrar más</button></div>'
        )
        second_content = (
            _row("22222222-2222-4222-8222-222222222222", "ANUNCIO DE CALLE") +
            '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/next2\')">Mostrar más</button></div>'
        ).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        second = "<ajax-response><component id='content'>" + second_content + "</component></ajax-response>"
        final_content = _row("33333333-3333-4333-8333-333333333333", "AVISO DE HORARIO")
        final_content = final_content.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        final = (
            "<ajax-response><component id='content'>" + final_content + "</component>"
            "<component id='pager'>&lt;div id=\"pager\" style=\"display:none\"&gt;&lt;/div&gt;</component>"
            "</ajax-response>"
        )
        pages = {board: first, "https://logrosan.sedelectronica.es/next1": second,
                 "https://logrosan.sedelectronica.es/next2": final}
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return pages[request.full_url]

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [board, "https://logrosan.sedelectronica.es/next1",
                                 "https://logrosan.sedelectronica.es/next2"])
        self.assertTrue(any(row["titulo"] == "BANDO CORTE DE AGUA" and row.get("categoria") == "Anuncios"
                            for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
