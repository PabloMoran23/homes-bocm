import unittest

from municipio.adapters.carrion_de_calatrava import (
    BOARD_URL,
    _actions,
    _page_target,
    page_numbers,
    parse_board_page,
    parse_planning_inventory,
)


def notice_row(index, title, filename, category, start, end, description="Detalle"):
    return f'''<tr>
      <td><a class="publicacion" href="#" onclick="jsfcljs(document.getElementById('j_id20'),{{'j_id20:tabla_publicaciones:{index}:j_id65':'j_id20:tabla_publicaciones:{index}:j_id65','nombreArchivo':'{filename}'}},'');return false"><span>{title}</span></a></td>
      <td title="Descripción">{description}</td><td title="Origen">Ayuntamiento de Carrión de Calatrava</td>
      <td title="Categoría">{category}</td><td title="Vigencia"><span class="fecha-inicio">{start}</span><span class="fecha-fin">{end}</span></td>
    </tr>'''


def board_page(rows, page_link=""):
    return f'''<form id="j_id20"><a class="enlace_historico" onclick="if(typeof jsfcljs == 'function'){{jsfcljs(document.getElementById('j_id20'),{{'j_id20:j_id47':'j_id20:j_id47'}},'');}}return false">Ver Histórico</a>
    <table class="rich-table" id="j_id20:tabla_publicaciones"><tr><th>TÍTULO</th></tr>{rows}</table>{page_link}</form>'''


class CarrionBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_fields(self):
        html = board_page(notice_row(0, "Bando sobre cuenta bancaria", "39068.pdf", "Otros/Varios",
                                     "01 Dec 2026", "31 Dec 2026", "Detalle del bando"))
        [notice] = parse_board_page(html)
        self.assertEqual(notice["titulo"], "Bando sobre cuenta bancaria")
        self.assertEqual(notice["categoria"], "Otros/Varios")
        self.assertEqual(notice["fecha_inicio_vigencia"], "2026-12-01")
        self.assertEqual(notice["fecha_fin_vigencia"], "2026-12-31")
        self.assertEqual(notice["url"], "https://sedescr.dipucr.es/contenido/general/etablon/repositorio/009/39068.pdf")
        self.assertEqual(notice["url_tablero"], BOARD_URL)

    def test_union_of_multiple_pages_deduplicates_stable_notice_ids(self):
        first = board_page(notice_row(0, "Bando", "39068.pdf", "Otros/Varios", "01 Dec 2026", "31 Dec 2026"))
        second = board_page(notice_row(0, "Bando", "39068.pdf", "Otros/Varios", "01 Dec 2026", "31 Dec 2026") +
                            notice_row(1, "Bases plaza", "39083.pdf", "Empleo público", "01 Dec 2026", "16 Dec 2026"))
        records = {row["id"]: row for page in (first, second) for row in parse_board_page(page)}
        self.assertEqual(len(records), 2)
        self.assertEqual(len(parse_board_page(second)), 2)

    def test_archive_action_is_discovered(self):
        self.assertIn(("Ver Histórico", {"j_id20:j_id47": "j_id20:j_id47"}),
                      _actions(board_page("")))

    def test_pagination_visits_enabled_pages_and_ignores_disabled_controls(self):
        html = '''<table id="j_id20:scroll_table"><tr>
          <td class="rich-datascr-button-dsbld">«</td><td class="rich-datascr-act">1</td>
          <td class="rich-datascr-inact">2</td><td class="rich-datascr-inact">3</td>
          <td class="rich-datascr-button">»</td></tr></table>'''
        self.assertEqual(page_numbers(html), [1, 2, 3])
        self.assertEqual(_page_target(html), "2")
        final = '''<table id="j_id20:scroll_table"><tr><td class="rich-datascr-act">67</td>
          <td class="rich-datascr-button-dsbld" onclick="page:'next'">»</td></tr></table>'''
        self.assertIsNone(_page_target(final))
        window_end = '''<table id="j_id20:scroll_table"><tr><td class="rich-datascr-act">10</td>
          <td class="rich-datascr-button" onclick="page:'next'">»</td></tr></table>'''
        self.assertEqual(_page_target(window_end), "next")
        single = '''<table id="j_id20:scroll_table"><tr>
          <td class="rich-datascr-button-dsbld">«</td><td class="rich-datascr-button-dsbld">1</td>
          <td class="rich-datascr-button-dsbld">»</td></tr></table>'''
        self.assertEqual(page_numbers(single), [])

    def test_official_planning_inventory_collects_document_links_without_dates(self):
        html = '''<h1>Plan de Ordenación Municipal</h1>
        <a href="/wp-content/uploads/2013/12/Normas.pdf">Normas urbanísticas</a>
        <a href="https://example.org/other.pdf">External</a>'''
        [project] = parse_planning_inventory(html)
        self.assertEqual(project["codigo_ine"], "13031")
        self.assertEqual(len(project["documentos"]), 1)
        self.assertNotIn("fecha", project)


if __name__ == "__main__":
    unittest.main()
