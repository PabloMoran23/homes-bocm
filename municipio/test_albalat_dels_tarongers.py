import unittest

from municipio.adapters.albalat_dels_tarongers import parse_exposicion, parse_urbanismo
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">Edictes</td><td class="class_description">Notice description</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class AlbalatAdapterTests(unittest.TestCase):
    def test_exposicion_captures_non_urbanism_notice(self):
        html = '''<html><main><h1>Exposición Pública</h1>
        <div class="fusion-text"><h3>EXPOSICIÓN LISTAS DEL CENSO PARA EL SORTEO DE CANDIDATOS A JURADO</h3>
        <a href="https://www.albalatdelstarongers.es/wp-content/uploads/2026/09/jurado.pdf">Documento</a></div>
        </main></html>'''
        rows = parse_exposicion(html)
        self.assertEqual(len(rows), 1)
        self.assertIn("CENSO", rows[0]["titulo"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.albalatdelstarongers.es/wp-content/uploads/2026/09/jurado.pdf")

    def test_gestiona_reader_paginates_and_deduplicates(self):
        first_row = _row("00000000-0000-0000-0000-000000000001", "Bando sobre horarios de instalaciones")
        second_row = _row("00000000-0000-0000-0000-000000000002", "Aviso municipal de cierre")
        first = f'''<table>{first_row}</table><a class="more_results" href="/next" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = f'<ajax-response><component id="rows"><![CDATA[{second_row}]]></component></ajax-response>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://example.sedelectronica.es/board/", delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Bando sobre horarios de instalaciones")

    def test_planning_inventory_has_absolute_document_links(self):
        html = '''<main><a href="/wp-content/uploads/normas.pdf">Normas Subsidiarias</a>
        <a href="/wp-content/uploads/form.pdf">INSTANCIA-Y-AUTOLIQUIDACION-INFORME-URBANISTICO-1</a></main>'''
        rows = parse_urbanismo(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url_documento"], "https://www.albalatdelstarongers.es/wp-content/uploads/normas.pdf")


if __name__ == "__main__":
    unittest.main()
