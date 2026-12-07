import unittest

from municipio.adapters.zegama import (
    MUNICIPAL_BOARD,
    _read_pages,
    parse_municipal_page,
    parse_ope_detail,
    parse_ope_page,
    parse_planning_page,
)


def _card(document_id: str, title: str, day: str, category: str = "IRAGARKIEN TAULA") -> str:
    href = f"/documents/41232857/{document_id}/notice.pdf/{document_id}-stable"
    return f'''
    <div class="documento">
      <div class="tipo-peso"><a href="{href}">pdf</a></div>
      <div class="datos">
        <div class="fecha-categorias"><span class="fecha">{day}</span>
          <span class="categoria">{category}</span></div>
        <div class="titulo"><a href="{href}">{title}</a></div>
        <div class="descripcion">Publicado por el Ayuntamiento.</div>
      </div>
    </div>'''


class ZegamaNoticeTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_metadata(self):
        html = '<div class="documentos">' + _card(
            "doc-1", "Anuncio de notificación de baja en el padrón municipal", "19·02·2026"
        ) + "</div>"
        rows = parse_municipal_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio de notificación de baja en el padrón municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-19")
        self.assertEqual(rows[0]["categoria"], "IRAGARKIEN TAULA")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].startswith("https://www.zegama.eus/"))

    def test_reads_all_exposed_pages_and_deduplicates(self):
        page1 = (
            '<div class="documentos">'
            + _card("doc-1", "Anuncio de notificación municipal", "19·02·2026")
            + '</div><a rel="next" href="?page=2">Siguiente</a>'
        )
        page2 = '<div class="documentos">' + _card(
            "doc-2", "Aprobación inicial del presupuesto", "22·10·2025", "AURREKONTUA"
        ) + "</div>"
        pages = {MUNICIPAL_BOARD: page1, "https://www.zegama.eus/es/tabl%C3%B3n-de-anuncios?page=2": page2}
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, count, truncated = _read_pages(MUNICIPAL_BOARD, parse_municipal_page, fetch)
        self.assertEqual(count, 2)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(rows), 2)
        self.assertFalse(truncated)
        self.assertEqual(rows[1]["categoria"], "AURREKONTUA")

    def test_reads_official_ope_listing_and_detail_metadata(self):
        listing = '''<h1>OFERTAS DE EMPLEO PÚBLICO</h1>
          <a href="/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/6305/0/25/ver">
            ESTABILIZACIÓN-CONCURSO-TRABAJADOR/A SOCIAL (OP01/2023-D01-GL)
          </a>'''
        records = parse_ope_page(listing)
        self.assertEqual(len(records), 1)
        detail = '''<h1>Expediente OP01/2023-D01-GL</h1>
          <p>Boletín Oficial de Gipuzkoa 30/12/2022</p>
          <p>Periodo de inscripción 07/09/2023 - 20/09/2023</p>
          <a href="https://ssl7.gipuzkoa.net/convocatorias/seleccion/apuntes/bases.pdf">Bases</a>'''
        enriched = parse_ope_detail(detail, records[0]["url"], dict(records[0]))
        self.assertEqual(enriched["expediente"], "OP01/2023-D01-GL")
        self.assertEqual(enriched["fecha_publicacion"], "2022-12-30")
        self.assertEqual(enriched["fecha_fin"], "2023-09-20")
        self.assertEqual(enriched["adjuntos"][0]["url"], "https://ssl7.gipuzkoa.net/convocatorias/seleccion/apuntes/bases.pdf")

    def test_reads_dated_official_planning_records(self):
        html = '<div class="documentos">' + _card(
            "plan-1", "Zegamako Santa Barbara 4 Xehetasun Azterlana", "2025·11·10", "ARAU SUBSIDIARIOAK"
        ) + "</div>"
        rows = parse_planning_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["tipo"], "planeamiento_urbanistico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-11-10")
        self.assertEqual(rows[0]["categoria_fuente"], "ARAU SUBSIDIARIOAK")


if __name__ == "__main__":
    unittest.main()
