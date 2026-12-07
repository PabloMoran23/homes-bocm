import unittest
from unittest.mock import patch

from municipio.adapters.belmonte_de_tajo import BANDOS_URL, parse_archive_index
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://sede.test/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">08/10/2026</td></tr>'''


class BelmonteDeTajoTests(unittest.TestCase):
    def test_shared_reader_keeps_non_urban_notice_and_paginates(self):
        first = '<table><tbody>' + _row(
            "11111111-1111-4111-8111-111111111111", "BANDO DE RECOMENDACIONES", "Avisos"
        ) + '</tbody></table><div class="more_results"><a onclick="wicketAjaxGet(\'../?x=next\',null)">Mostrar más</a></div>'
        second = '<table><tbody>' + _row(
            "22222222-2222-4222-8222-222222222222", "MODIFICACIÓN PRESUPUESTARIA", "Hacienda"
        ) + '</tbody></table>'
        pages = iter((first, second))
        with patch("municipio.gestiona_board.time.sleep", lambda _: None):
            result = read_board("https://sede.test/board/", delay_s=0,
                                fetch=lambda request: next(pages), sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Avisos")
        self.assertEqual(result.anuncios[0]["titulo"], "BANDO DE RECOMENDACIONES")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-10-08")

    def test_archive_parser_keeps_every_official_article_link(self):
        html = '''<html><body><h2>Bandos e Informas Año 2024</h2>
        <a href="/index.php/component/content/article/limpieza?catid=34">Limpieza de solares</a>
        <a href="https://www.belmontedetajo.es/index.php/component/content/article/corte">Corte de calle</a>
        <a href="https://example.test/index.php/component/content/article/no">External</a>
        <a href="/index.php/tu-ayuntamiento">Navigation</a></body></html>'''
        rows = parse_archive_index(html, BANDOS_URL)
        self.assertEqual([row["titulo"] for row in rows], ["Limpieza de solares", "Corte de calle"])
        self.assertTrue(all(row["url"].startswith("https://") for row in rows))


if __name__ == "__main__":
    unittest.main()
