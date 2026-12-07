import unittest

from municipio.adapters.abenojar import (
    _pager_state,
    collect_pages,
    enrich_municipal_news,
    parse_employment_page,
    parse_municipal_news_page,
    parse_notices,
    parse_ordinances_page,
)


def board_page(page_number: int, title: str, category: str, source_id: str) -> str:
    current = f'<td class="rich-datascr-act">{page_number}</td>'
    next_cell = '<td class="rich-datascr-button">»</td>' if page_number == 1 else '<td class="rich-datascr-button-dsbld">»</td>'
    return f'''<html><table id="j_id20:tabla_publicaciones">
      <thead><tr><th>TÍTULO</th><th>DESCRIPCIÓN</th><th>ORIGEN</th><th>CATEGORÍA</th><th>VIGENCIA</th></tr></thead>
      <tbody><tr><td><a href="/eTablon/documento/{source_id}.pdf">{title}</a></td>
      <td>Publicado en expediente {source_id} el 05/03/2026</td><td>Ayuntamiento</td><td>{category}</td><td>05/03/2026 - 25/03/2026</td></tr></tbody>
      </table><table id="j_id20:scroll_table"><tr>{current}{next_cell}</tr></table></html>'''


class AbenojarAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_original_category(self):
        rows = parse_notices(board_page(1, "Convocatoria de empleo temporal", "Empleo público", "EMP-2026-4"))
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(row["categoria"], "Empleo público")
        self.assertEqual(row["expediente"], "EMP-2026-4")
        self.assertEqual(row["fecha_inicio_exposicion"], "2026-03-05")
        self.assertEqual(row["fecha_fin_exposicion"], "2026-03-25")
        self.assertEqual(row["url"], "https://etablon.dipucr.es:4443/eTablon/documento/EMP-2026-4.pdf")

    def test_detects_and_parses_multiple_pages(self):
        first = board_page(1, "Subvenciones para actividades", "Subvenciones y Ayudas", "SUB-1")
        second = board_page(2, "Aprobación de ordenanza fiscal", "Presupuestos, Ordenanzas y Reglamentos", "ORD-2")
        self.assertEqual(_pager_state(first), (1, True))
        self.assertEqual(_pager_state(second), (2, False))
        rows = parse_notices(first) + parse_notices(second)
        self.assertEqual(len(rows), 2)
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertEqual(rows[1]["categoria"], "Presupuestos, Ordenanzas y Reglamentos")

        fetched = []
        def fetch_next(_page, target):
            fetched.append(target)
            return second
        collected, truncated, page_count = collect_pages(first, fetch_next, "https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=104")
        self.assertEqual(fetched, [2])
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(collected), 2)

    def test_reads_municipal_employment_page_and_documents(self):
        page = '''<div class="dmNewParagraph">PROGRAMA APOYO ACTIVO AL EMPLEO. Orden 46/2026, de 7 de abril, de la Consejería</div>
        <div class="dmNewParagraph">PROCESO SELECTIVO EDUCADOR/A SOCIAL</div>
        <a href="https://cdn.website-editor.net/files/uploaded/bases.pdf">BASES EDUCADOR/A SOCIAL</a>'''
        rows = parse_employment_page(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_documento"], "2026-04-07")
        self.assertEqual(rows[0]["categoria"], "Ofertas de empleo")
        self.assertEqual(rows[1]["adjuntos"], [{"titulo": "BASES EDUCADOR/A SOCIAL", "url": "https://cdn.website-editor.net/files/uploaded/bases.pdf"}])

    def test_follows_separate_municipal_board_notice_page(self):
        listing = '''<html><h2>TABLON DE ANUNCIOS</h2><h3>ULTIMAS NOTICIAS COVID-19</h3>
        <a href="/covid">Obtenga más detalles en →</a></html>'''
        detail = '''<html><div class="dmNewParagraph">Medidas especiales Salud Pública COVID-19</div>
        <a href="https://cdn.website-editor.net/files/uploaded/decreto.pdf">DECRETO 55/21</a></html>'''
        record = parse_municipal_news_page(listing)[0]
        enriched = enrich_municipal_news(record, detail, "https://www.abenojar.es/covid")
        self.assertEqual(enriched["titulo"], "Medidas especiales Salud Pública COVID-19")
        self.assertEqual(enriched["url"], "https://www.abenojar.es/covid")
        self.assertEqual(enriched["adjuntos"][0]["url"], "https://cdn.website-editor.net/files/uploaded/decreto.pdf")

    def test_reads_ordinances_as_published_rules(self):
        page = '''<h3>ORDENANZAS FISCALES</h3>
        <div class="dmRespCol"><h3>Bienes Inmuebles</h3><h4>Ordenanza num. 1</h4>
        <a href="https://cdn.website-editor.net/files/uploaded/ibi.pdf">Descargar PDF</a></div>
        <h3>ORDENANZAS NO FISCALES</h3>
        <div class="dmRespCol"><h3>Buen Gobierno</h3>
        <a href="https://cdn.website-editor.net/files/uploaded/buen-gobierno.pdf">Descargar PDF</a></div>'''
        rows = parse_ordinances_page(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["categoria"], "ORDENANZAS FISCALES")
        self.assertEqual(rows[1]["categoria"], "ORDENANZAS NO FISCALES")
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])


if __name__ == "__main__":
    unittest.main()
