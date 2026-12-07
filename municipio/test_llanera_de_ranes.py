import unittest

from municipio.adapters.llanera_de_ranes import LlaneraDeRanesAdapter


def listing_page(page: int, total: int, entries: list[tuple[str, str, str]]) -> str:
    options = "".join(
        f'<option value="{i}"{" selected=\"selected\"" if i + 1 == page else ""}>'
        f'Página {i + 1} de {total}</option>'
        for i in range(total)
    )
    rows = "".join(
        f'<tr><td>{dates}</td><td><a href="anuncio.aspx?id={doc_id}">{title}</a></td></tr>'
        for doc_id, dates, title in entries
    )
    return (
        '<form><input type="hidden" name="__VIEWSTATE" value="state">'
        f'<table><tr><th>Fecha</th><th>Anuncio</th></tr>{rows}</table>'
        f'<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select></form>'
    )


class LlaneraDeRanesAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_explicit_dates(self):
        page = listing_page(1, 1, [
            ("83820", "23/10/2026 - 15/11/2026", "Llistes provisionals persones candidates a Jurat 2027-2028")
        ])
        rows, current, total = LlaneraDeRanesAdapter.parse_listing(page)
        self.assertEqual((current, total), (1, 1))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Llistes provisionals persones candidates a Jurat 2027-2028")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-23")
        self.assertEqual(rows[0]["fecha_fin"], "2026-11-15")
        self.assertEqual(rows[0]["url"], "https://llaneraderanes.sede.dival.es/tablondeanuncios/anuncio.aspx?id=83820")

    def test_reads_pagination_controls_and_posts_next_page(self):
        page1 = listing_page(1, 2, [("83820", "23/10/2026 - 15/11/2026", "Jurado")])
        page2 = listing_page(2, 2, [("78117", "12/05/2026 - 12/06/2026", "Recurso de alzada")])
        first_rows, current, total = LlaneraDeRanesAdapter.parse_listing(page1)
        second_rows, next_current, next_total = LlaneraDeRanesAdapter.parse_listing(page2)
        post = LlaneraDeRanesAdapter.listing_post_data(page1, 2)
        self.assertEqual((current, total), (1, 2))
        self.assertEqual((next_current, next_total), (2, 2))
        self.assertEqual([r["documento_id"] for r in first_rows + second_rows], ["83820", "78117"])
        self.assertEqual(post["__EVENTTARGET"], "ctl00$ctl00$cphM$cph$ddlPaginaAnuncios")
        self.assertEqual(post["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], "1")

    def test_detail_keeps_attachment_and_only_documented_dates(self):
        detail = '''<div id="leer">
          <div class="fechas-exposicion">Expuesto anteriormente desde el día 23/10/2026 al 15/11/2026</div>
          <h2>Jurado 2027-2028</h2><span id="x_lblCodigo">Código de anuncio: 83820</span>
          <div style="padding: 10px"><p>Listas provisionales.</p></div>
          <div class="adjunto"><div class="adjunto-titulo">Listado</div>
            <a href="https://llaneraderanes.sede.dival.es/tablondeanuncios/documento.aspx?id=130497&amp;modo=guardar">PDF</a>
          </div>
        </div>'''
        result = LlaneraDeRanesAdapter.parse_detail(detail, {
            "documento_id": "83820", "titulo": "Jurado", "url": "https://llaneraderanes.sede.dival.es/tablondeanuncios/anuncio.aspx?id=83820",
            "fecha_publicacion": None, "fecha_fin": None,
        })
        self.assertEqual(result["fecha_publicacion"], "2026-10-23")
        self.assertEqual(result["fecha_fin"], "2026-11-15")
        self.assertEqual(result["descripcion"], "Listas provisionales.")
        self.assertEqual(result["documentos"][0]["url"], "https://llaneraderanes.sede.dival.es/tablondeanuncios/documento.aspx?id=130497&modo=guardar")

    def test_planning_inventory_parser_keeps_official_geometry_and_dates(self):
        payload = (
            "WKT,id,cod_ine_mun,noms_mun,clasificacion,pp,ue,ue_val,uso,uso_val,"
            "f_aprob,f_public,sup_m2,pai_val,pr_repc_val,p_urbaniz,situacion_val\n"
            '"POLYGON ((720000 4320000,720100 4320000,720100 4320100,720000 4320100,720000 4320000))",'
            '"1864","46154","Llanera de Ranes","SU","UE-2","","","Industrial",'
            '"Industrial","2005-03-11","2005-11-28","10085","No adjudicat",'
            '"No iniciat","No","2. Amb ordenació detallada"\n'
            '"POLYGON ((720000 4320000,720100 4320000,720100 4320100,720000 4320100,720000 4320000))",'
            '"999","46153","Other","SU","UE-1","","","Industrial",'
            '"Industrial","2005-03-11","2005-11-28","10000","","","",""\n'
        )
        rows = LlaneraDeRanesAdapter.parse_planning_csv(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "gva-susuz-46154-1864")
        self.assertEqual(rows[0]["fecha_aprob"], "2005-03-11")
        self.assertEqual(rows[0]["fecha_publicacion"], "2005-11-28")
        self.assertEqual(rows[0]["expediente"], "UE-2")
        self.assertEqual(rows[0]["geometry"]["type"], "Polygon")
        self.assertTrue(rows[0]["publication_ready"])


if __name__ == "__main__":
    unittest.main()
