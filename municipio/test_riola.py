"""Deterministic tests for Riola's shared Gestiona reader and planning crawl."""
import unittest
from urllib.request import Request

from municipio.adapters.riola import crawl_planning_documents, merge_notices, parse_municipal_listing
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://riola.sedelectronica.es/board/"


def row(doc_id, title, *, category="Ajudes i Subvencions", procedure="Concessió de Subvencions"):
    return f'''<tr><td class="class_name"><a href="https://riola.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP/7</td><td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicació {title}</td>
<td class="class_dateFrom">04/12/2026</td></tr>'''


class RiolaBoardTests(unittest.TestCase):
    def test_non_urban_notice_keeps_original_metadata_and_date(self):
        document_id = "4337fcbb-ffb8-440b-8c3a-38ec1def3803"
        html = "<table>" + row(document_id, "Estado de las solicitudes de subvención") + "</table>"
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["documento_id"], document_id)
        self.assertEqual(notice["categoria"], "Ajudes i Subvencions")
        self.assertEqual(notice["procedimiento"], "Concessió de Subvencions")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertTrue(notice["url"].startswith("https://riola.sedelectronica.es/preview-document/"))

    def test_shared_reader_follows_additional_page(self):
        first_id = "4337fcbb-ffb8-440b-8c3a-38ec1def3803"
        second_id = "85bedcae-e3fd-4f74-9720-aefec361cd0c"
        first = (
            '<table class="AdvertisementBoardListPanel">' + row(first_id, "Subvención deporte") +
            '</table><div><a id="pager" class="more_results" '
            'onclick="wicketAjaxGet(\'/next-page\')">Més publicacions</a></div>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA[' + row(second_id, "Subvención cultura") +
            ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>]]></component></ajax-response>'
        )
        visited = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})


class RiolaPlanningTests(unittest.TestCase):
    def test_crawl_collects_deduplicated_documents_across_directories(self):
        plan = (
            "https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46215%20RIOLA/"
            "1%20PLANEAMIENTO%20GENERAL/46215%201000%20PLAN%20GENERAL%202002%200714/"
        )
        approval = plan + "approval/"
        norms = plan + "norms/"
        pages = {
            plan: '<table id="indexlist"><tr><td><a href="approval/">1 APROBACION/</a></td>'
                  '<td><a href="norms/">3 NORMAS/</a></td></tr></table>',
            approval: '<table id="indexlist"><tr><td><a href="acuerdo.pdf">Acuerdo.pdf</a></td>'
                      '<td><a href="acuerdo.pdf">Acuerdo.pdf</a></td></tr></table>',
            norms: '<table id="indexlist"><tr><td><a href="normas.pdf">Normas.pdf</a></td></tr></table>',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = crawl_planning_documents(fetch)
        self.assertEqual(len(visited), 3)
        self.assertEqual(len(result), 2)
        self.assertEqual({record["titulo"] for record in result}, {"Acuerdo.pdf", "Normas.pdf"})

    def test_dedicated_municipal_listings_preserve_dates_and_documents(self):
        fixtures = {
            "https://ajuntamentderiola.es/processos-selectius/": '''<main id="main">
                <h1>Processos selectius</h1><p>ajuntamentderiola 2019-10-08T11:03:41+00:00</p>
                <div class="post-content">Procés selectiu borsa treball social:
                <a href="/wp-content/uploads/2018/12/AVALEM.pdf">AVALEM JOVES PLUS 2019</a></div>
                </main>''',
            "https://ajuntamentderiola.es/licitacions/": '''<main id="main">
                <h1>Licitacions</h1><p>ajuntamentderiola 2018-10-23T06:59:55+00:00</p>
                <div class="post-content">Substitució de lluminàries. Enllaç directe:
                <a href="https://contrataciondelestado.es/perfil">Perfil</a>
                Descarregar: <a href="/plec.pdf">plec</a><a href="/anunci.pdf">anunci</a></div>
                </main>''',
        }
        jobs = parse_municipal_listing(fixtures["https://ajuntamentderiola.es/processos-selectius/"],
                                       "https://ajuntamentderiola.es/processos-selectius/")[0]
        tender = parse_municipal_listing(fixtures["https://ajuntamentderiola.es/licitacions/"],
                                         "https://ajuntamentderiola.es/licitacions/")[0]
        self.assertEqual(jobs["fecha_publicacion"], "2019-10-08")
        self.assertEqual(jobs["adjuntos"][0]["url"], "https://ajuntamentderiola.es/wp-content/uploads/2018/12/AVALEM.pdf")
        self.assertEqual(tender["fecha_publicacion"], "2018-10-23")
        self.assertEqual(len(tender["adjuntos"]), 2)
        self.assertEqual(tender["url_procedimiento"], "https://contrataciondelestado.es/perfil")

    def test_notice_union_deduplicates_same_public_document(self):
        first = {"id": "board-1", "url": "https://example.test/preview/1?session=old"}
        mirror = {"id": "mirror-1", "url": "https://example.test/preview/1?session=new"}
        unique = {"id": "mirror-2", "url": "https://example.test/preview/2"}
        self.assertEqual(merge_notices([first], [mirror, unique]), [first, unique])


if __name__ == "__main__":
    unittest.main()
