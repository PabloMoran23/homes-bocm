import unittest

from municipio.adapters.mazcuerras import (
    MUNICIPAL,
    _capture_archive,
    parse_electronic_board,
    parse_municipal_archive,
)


def archive_page(section, title, slug, date, category, description):
    return f'''<html><article><div class="panel-body"><h3 class="post-title">
    <a href="/{section}/{slug}">{title}</a></h3><span>{description}</span></div>
    <div class="panel-footer post-info-b"><i class="fa-calendar"></i>{date}
    <i class="fa-folder-open"></i>{category}</div></article></html>'''


class MazcuerrasAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = archive_page(
            "bandos-edictos", "BANDO PLANTAS DE TEMPORADA 2026", "bando-plantas-2026",
            "04/05/2026", "Bandos", "Entrega de plantas para las familias.",
        )
        rows = parse_municipal_archive(html, "bandos-edictos", MUNICIPAL + "/bandos-edictos/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO PLANTAS DE TEMPORADA 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-04")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertIn("Entrega de plantas", rows[0]["descripcion"])

    def test_archive_pagination_visits_every_page_until_confirmed_empty(self):
        urls = []
        pages = {
            MUNICIPAL + "/edictos/": archive_page(
                "edictos", "Edicto de pleno", "edicto-pleno", "12/03/2024", "General", "Convocatoria de pleno."
            ),
            MUNICIPAL + "/edictos/?pagina=2": archive_page(
                "edictos", "Aviso de cierre", "aviso-cierre", "14/03/2024", "General", "Cierre de dependencias."
            ),
            MUNICIPAL + "/edictos/?pagina=3": "<html><main>No hay publicaciones</main></html>",
        }

        def fetch(url):
            urls.append(url)
            return pages[url]

        rows, pages_visited, truncated = _capture_archive(None, "edictos", fetch=fetch)
        self.assertEqual(pages_visited, 3)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual([r["titulo"] for r in rows], ["Edicto de pleno", "Aviso de cierre"])
        self.assertEqual(urls[-1], MUNICIPAL + "/edictos/?pagina=3")

    def test_electronic_board_keeps_source_category_and_document_id(self):
        html = '''<table id="GridView"><tr><th>Fecha</th><th>Título</th></tr>
        <tr onclick="javascript:window.open('dlgVerDetalleAnuncio.aspx?sesionId=abc&amp;numint=AB12CD','_self')">
        <td>24/11/2026 9:08:45</td><td>RELACION DE MESAS ELECTORALES</td><td>Alcaldía</td><td>Anuncio</td>
        </tr></table>'''
        rows = parse_electronic_board(html, "https://board.example/list.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(rows[0]["categoria"], "Anuncio")
        self.assertEqual(rows[0]["procedencia"], "Alcaldía")
        self.assertEqual(rows[0]["documento_id"], "ab12cd")
        self.assertTrue(rows[0]["url"].startswith("https://board.example/"))


if __name__ == "__main__":
    unittest.main()
