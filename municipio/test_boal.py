import unittest

from municipio.adapters.boal import parse_old_board, parse_registry_detail, parse_registry_list
from municipio.gestiona_board import read_board


def notice_row(identifier, title):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-{identifier}</td>
    <td class="class_dateFrom">05/12/2026</td>
    <td><a href="https://boal.sedelectronica.es/preview-document/{identifier:08d}-0000-0000-0000-000000000000">Documento</a></td></tr>'''


class BoalAdapterTests(unittest.TestCase):
    def test_registry_parser_preserves_category_and_procedure_metadata(self):
        html = '''<table><tr><th>Ámbito</th></tr>
        <tr><td><a href="gestionConsulta?method=retrieve&idInstrumento=1150">Acceder</a></td>
        <td>Municipal</td><td>BOAL</td><td>General</td><td>Normas Subsidiarias vigentes</td>
        <td>C-1085/02</td><td>Vigente</td></tr></table>'''
        rows = parse_registry_list(html, "https://www54.asturias.es/rpgur/action/publico/busquedaConsulta")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria_original"], "General")
        self.assertEqual(rows[0]["expediente"], "C-1085/02")
        self.assertEqual(rows[0]["estado_original"], "Vigente")
        self.assertEqual(rows[0]["registry_id"], "1150")

    def test_old_board_parser_emits_stable_source_ids(self):
        html = '<table><tr><td>Edicto de exposición pública</td><td><a href="/documentos/edicto.pdf">Descargar</a></td></tr></table>'
        first = parse_old_board(html, "https://www.sedeelectronica.boal.es/action/infopublica")
        second = parse_old_board(html, "https://www.sedeelectronica.boal.es/action/infopublica")
        self.assertEqual(first, second)
        self.assertEqual(first[0]["titulo"], "Descargar")
        self.assertTrue(first[0]["id"].startswith("boal-"))

    def test_registry_detail_keeps_documented_date_and_attachment(self):
        html = '''<div>publicación BOPA Texto Refundido :<span>21/06/2003</span></div>
        <a href="https://sede.asturias.es/bopa/2003/06/21/20030621Su2.pdf">21/06/2003</a>'''
        data = parse_registry_detail(html, "https://www54.asturias.es/rpgur/detail")
        self.assertEqual(data["metadata"]["publicación BOPA Texto Refundido"], "21/06/2003")
        self.assertEqual(data["adjuntos"], [{"titulo": "21/06/2003", "url": "https://sede.asturias.es/bopa/2003/06/21/20030621Su2.pdf"}])

    def test_shared_board_reader_collects_multiple_pages(self):
        page1 = notice_row(1, "Acta de pleno") + '''<div class="more_results" id="more"><a onclick="wicketAjaxGet('../?x=next')">Mostrar más</a></div>'''
        page2 = notice_row(2, "Aviso de exposición pública")
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return page1 if len(seen) == 1 else page2

        result = read_board("https://boal.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso de exposición pública")


if __name__ == "__main__":
    unittest.main()
