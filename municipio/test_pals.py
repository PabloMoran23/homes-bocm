import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.pals import parse_projects


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EX-1</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{published}</td></tr>'''


class PalsNoticeTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Convocatòria de sessió", "Òrgans de govern", "06/12/2026")
        rows = parse_rows(page, "https://pals.eadministracio.cat/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Òrgans de govern")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["expediente"], "EX-1")
        self.assertEqual(rows[0]["url"], "https://pals.eadministracio.cat/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        first = '<table><tbody>' + _row("11111111-1111-4111-8111-111111111111", "Avís", "Anuncis", "01/12/2026") + '</tbody></table>' + '''<a id="more" class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '<table><tbody>' + _row("22222222-2222-4222-8222-222222222222", "Oferta pública d'ocupació", "Ocupació pública", "30/11/2026") + '</tbody></table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://pals.eadministracio.cat/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Ocupació pública")

    def test_planning_feed_emits_verified_plan_without_geometry(self):
        page = '''<div class="contingut"><h1>Planejament en tramitació</h1><div class="widget-section">
        <p>TRAMITACIÓ DEL NOU PLA D'ORDENACIÓ URBANÍSTICA MUNICIPAL (POUM). Exp. 1265/2025.</p>
        <p>El 27 de novembre de 2025 el Ple de l’Ajuntament de Pals aprova inicialment el Pla d’Ordenació Urbanística Municipal.</p>
        <a href="https://pals.eadministracio.cat/preview-document/11111111-1111-4111-8111-111111111111">APROVACIÓ INICIAL</a></div>
        <div class="widget-section"><p>TRAMITACIÓ DEL PLA ESPECIAL URBANÍSTIC DEL CATÀLEG DE MASIES I CASES RURALS EN EL MUNICIPI DE PALS. Exp. 487/2022.</p>
        <p>El Ple de l’Ajuntament de Pals, en sessió ordinària de 27 de novembre de 2025, ha aprovat inicialment el pla.</p>
        <a href="https://pals.eadministracio.cat/preview-document/22222222-2222-4222-8222-222222222222">DOCUMENT</a></div></div>'''
        projects = parse_projects(page)
        project, masies = projects
        self.assertEqual(project["expediente"], "1265/2025")
        self.assertEqual(project["fecha_aprob"], "2025-11-27")
        self.assertIsNone(project["lat"])
        self.assertIsNone(project["geometry"])
        self.assertEqual(masies["expediente"], "487/2022")
        self.assertEqual(masies["documentos"][0]["url"], "https://pals.eadministracio.cat/preview-document/22222222-2222-4222-8222-222222222222")


if __name__ == "__main__":
    unittest.main()
