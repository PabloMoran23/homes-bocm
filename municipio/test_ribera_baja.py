import unittest

from municipio.adapters.ribera_baja import (
    NEWS_URL,
    RiberaBajaAyuntamientoAdapter,
    _bopha_rows,
    _same_botha_publication,
    parse_experta_results,
    parse_news_page,
    parse_planning_page,
)


class RiberaBajaParserTests(unittest.TestCase):
    def test_news_parser_keeps_non_urbanism_notice_and_page_links(self):
        page = """
        <div class="post type-post category-actualidad">
          <time datetime="2026-02-11T12:00:00+01:00">11 de febrero de 2026</time>
          <h2><a href="https://www.riberabaja.eus/ayuda-de-emergencia/">Ayuda de emergencia</a></h2>
        </div>
        <a href="?query-14bf9e2f-page=2">2</a>
        <a href="?query-14bf9e2f-page=3">3</a>
        """
        rows, max_page = parse_news_page(page, NEWS_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Ayuda de emergencia")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-11")
        self.assertEqual(rows[0]["categoria"], "actualidad")
        self.assertEqual(max_page, 3)

    def test_news_reader_visits_each_archive_page(self):
        pages = {
            NEWS_URL: """
              <div class="post type-post"><time datetime="2026-02-11">11 de febrero</time>
              <h2><a href="https://www.riberabaja.eus/ayuda/">Ayuda social</a></h2></div>
              <a href="?query-14bf9e2f-page=2">siguiente</a>
            """,
            NEWS_URL + "?query-14bf9e2f-page=2": """
              <div class="post type-post"><time datetime="2026-02-10">10 de febrero</time>
              <h2><a href="https://www.riberabaja.eus/pleno/">Convocatoria de pleno</a></h2></div>
            """,
        }
        adapter = RiberaBajaAyuntamientoAdapter("ribera-baja")
        adapter._fetch = lambda session, url, **kwargs: pages[url]
        rows, visited, truncated = adapter._read_news(object())
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Ayuda social", "Convocatoria de pleno"])

    def test_botha_parser_preserves_official_number_and_pdf(self):
        page = """
        <div class="gbp-section__inner">
          <p>08-02-2026</p><p>2026-19</p><p>2026-410</p>
          <div><p><a href="https://www.araba.eus/botha/Busquedas/Resultado.aspx?File=Boletines/2026/019/2026_019_00410_C.xml&amp;hl=">Convocatoria de empleo público</a></p></div>
          <a href="https://www.araba.eus/botha/Boletines/2026/019/2026_019_00410_C.pdf">PDF</a>
        </div>
        """
        rows = _bopha_rows(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-08")
        self.assertEqual(rows[0]["numero_boletin"], "2026-19")
        self.assertEqual(rows[0]["numero_anuncio"], "2026-410")
        self.assertTrue(rows[0]["archivos"][0]["url"].endswith("2026_019_00410_C.pdf"))

    def test_experta_parser_keeps_dates_expedient_and_attachment(self):
        response = r"""
        listaJS[j] = ['54','2241\/2026','','','Convocatoria de becas',
          '<p>Se abre el plazo de solicitudes</p>','20/11/2026 10:28','04/01/2027 10:28',
          '','SECRETARIA','134','2026\/709','https://www.araba.eus/botha/Inicio/SGBO5001.aspx?Idi=es'];
        dHtml += "<a onclick=\"verDoc(110727);\">Publicación</a>";
        """
        rows = parse_experta_results(response)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["fecha_publicacion"], "2026-11-20")
        self.assertEqual(row["fecha_fin"], "2027-01-04")
        self.assertEqual(row["expediente"], "2026/709")
        self.assertIn("110727", row["archivos"][0]["url"])

    def test_planning_page_requires_verified_plan_and_parses_agreement_date(self):
        page = """
        <main><p>El Pleno en sesión celebrada el día 8 de noviembre de 2021 ha aprobado inicialmente el Plan General de Ordenación Urbana.</p>
        <h3>Fase 5.2</h3><p>Expediente modificación PGOU aprobado inicialmente el 8 de Noviembre de 2021</p>
        <a href="https://www.riberabaja.eus/wp-content/uploads/2025/07/plan.pdf">Memoria</a></main>
        """
        rows = parse_planning_page(page)
        self.assertEqual(rows[0]["fecha_acuerdo"], "2021-11-08")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://www.riberabaja.eus/wp-content/uploads/2025/07/plan.pdf")

    def test_experta_and_botha_same_publication_are_deduplicated(self):
        exposed = {
            "fuente_original": "tablon_edictos_experta",
            "fecha_publicacion": "2026-11-20",
            "numero_boletin": "134",
            "titulo": "Publicación de documentos del expediente ORDENANZA FISCAL REGULADORA DEL IMPUESTO SOBRE ESTANCIAS TURÍSTICAS 2026/709",
        }
        gazette = {
            "fuente_original": "botha_municipal_mirror",
            "fecha_publicacion": "2026-11-20",
            "numero_boletin": "2026-134",
            "titulo": "Aprobación inicial de la ordenanza fiscal reguladora del Impuesto sobre Estancias Turísticas del Ayuntamiento de Ribera Baja",
        }
        self.assertTrue(_same_botha_publication(exposed, gazette))


if __name__ == "__main__":
    unittest.main()
