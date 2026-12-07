import unittest

from municipio.adapters.a_pobra_de_trives import (
    EIDOLOCAL_BOARD,
    parse_eidolocal_notices,
    parse_planning_record,
)
from municipio.gestiona_board import read_board


def _gestiona_row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/02/2024</td></tr>'''


class APobraDeTrivesTests(unittest.TestCase):
    def test_eidolocal_keeps_non_urbanism_notice_and_original_category(self):
        page = '''<div id="Anuncio41679" class="anuncio-tablon">
          <div class="tituloTablaNoticia">Adhesión ao convenio (24/10/2022)</div>
          <div class="cursivaNoticia">Nuevo Servizo de eAdministración</div>
          <div class="descripcion-anuncio">A sua entidade local adheriuse ao Convenio PMSBAE</div></div>'''
        [notice] = parse_eidolocal_notices(page, EIDOLOCAL_BOARD)
        self.assertEqual(notice["id"], "eidolocal-32063-41679")
        self.assertEqual(notice["fecha_publicacion"], "2022-10-24")
        self.assertEqual(notice["categoria"], "Nuevo Servizo de eAdministración")
        self.assertEqual(notice["descripcion"], "A sua entidade local adheriuse ao Convenio PMSBAE")
        self.assertIn("#Anuncio41679", notice["url"])

    def test_gestiona_multiple_pages_are_followed_and_deduplicated(self):
        first = (_gestiona_row("e6c78205-e9a7-45f4-a650-7c25e03ce594", "Acta Pleno") +
                 """<a class="more_results" onclick="wicketAjaxGet('/next',null,null,function(){})">Mostrar más</a>""")
        second = _gestiona_row("a9b171bd-93fb-4c16-b9f9-f995df4abc11", "Oferta cultural")
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://apobradetrives.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Oferta cultural")

    def test_official_planning_record_has_explicit_approval_date(self):
        page = '''<div>Planes urbanísticos</div><div>Normas Subsidiarias de Planeamento</div>
          <div>Fecha aprobación 12/07/1994</div>'''
        [plan] = parse_planning_record(page)
        self.assertEqual(plan["fecha_aprob"], "1994-07-12")
        self.assertIsNone(plan["lat"])
        self.assertIsNone(plan["geometry"])


if __name__ == "__main__":
    unittest.main()
