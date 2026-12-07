import unittest
from urllib.request import Request

from municipio.adapters.agoncillo import parse_planning_record
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">09/11/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class GestionaCaptureTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "341b8982-faa3-411a-9712-9451384044ad"
        page = '<table>' + _row(doc_id, "002-AGONCILLO", "ELECTORES OCTUBRE 2026") + '</table>'
        result = read_board("https://agoncillo.sedelectronica.es/board/", fetch=lambda request: page,
                            sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "002-AGONCILLO")
        self.assertEqual(notice["descripcion"], "ELECTORES OCTUBRE 2026")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-09")
        self.assertEqual(notice["url"], "https://agoncillo.sedelectronica.es/preview-document/" + doc_id)

    def test_reader_follows_show_more_to_next_page(self):
        first_id = "f7dbd5eb-e70f-4f9b-b7eb-a0bb196bffe4"
        second_id = "341b8982-faa3-411a-9712-9451384044ad"
        first = ('<table>' + _row(first_id, "EDICTO INMATRICULACION", "Edicto de Inmatriculación")
                 + '</table><div id="pager"><a class="more_results" '
                 'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>')
        second = '<ajax-response>' + _row(second_id, "002-AGONCILLO", "ELECTORES OCTUBRE 2026") + '</ajax-response>'
        pages = [first, second]
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return pages.pop(0)

        result = read_board("https://agoncillo.sedelectronica.es/board/", fetch=fake_fetch,
                            sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})
        self.assertIn("ELECTORES OCTUBRE 2026", {row["descripcion"] for row in result.anuncios})


class PlanningFeedTests(unittest.TestCase):
    def test_current_plan_page_and_public_document_archive(self):
        page = (
            '<h1>REVISIÓN DEL PLAN GENERAL</h1>'
            '<div class="pd-cdesc"><p>Mediante acuerdo plenario adoptado el día 2 de noviembre de 2026 '
            'se adoptó la decisión de someter a nuevo trámite de información pública '
            'la Revisión del Plan General Municipal de Agoncillo.</p></div>'
            '<a href="/index.php/ayuntamiento/revision-del-plan-general/category/23-documentos-segunda-informacion-publica">'
            'Documentos Segunda Información Pública</a>'
        )
        archive = (
            '<a href="?download=191:catalogo-normativa-r01">CATLOGO NORMATIVA_R01.pdf</a>'
            '<a href="?download=191:catalogo-normativa-r01">Descarga</a>'
        )
        row = parse_planning_record(page, archive)
        self.assertEqual(row["codigo_ine"], "26002")
        self.assertEqual(row["fecha_acuerdo"], "2026-11-02")
        self.assertEqual(len(row["documentos"]), 1)
        self.assertEqual(row["documentos"][0]["titulo"], "CATLOGO NORMATIVA_R01.pdf")
        self.assertEqual(row["documentos"][0]["url"],
                         "https://agoncillo.org/index.php/ayuntamiento/revision-del-plan-general/"
                         "category/23-documentos-segunda-informacion-publica?download=191:catalogo-normativa-r01")


if __name__ == "__main__":
    unittest.main()
