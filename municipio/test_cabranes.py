import unittest

from municipio.adapters.cabranes import (
    CabranesAyuntamientoAdapter,
    enrich_registry_record,
    parse_legacy_list,
    parse_planning_inventory,
    parse_rss,
    parse_sedipualba_list,
)


CURRENT_HTML = '''
<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
<tr><td>Fecha</td><td>02/12/2026 - 12/12/2026</td>
<td><a href="https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/anuncio.aspx?id=5525"><img alt="RESOLUCIÓN LISTA PROVISIONAL DE ADMITIDOS Y EXCLUIDOS PRUEBAS PLAN DE EMPLEO C 2026" /></a></td></tr>
</table>'''


class CabranesAdapterTests(unittest.TestCase):
    def test_all_categories_include_non_urbanism_notice_and_iso_dates(self):
        rows = parse_sedipualba_list(CURRENT_HTML, "https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertIn("EMPLEO", rows[0]["titulo"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-12")
        self.assertEqual(rows[0]["id"], "cabranes-sedipualba-5525")

    def test_archive_sections_are_both_parsed_and_keep_source_ids(self):
        legacy = '''<table class="listaPublicaciones" summary="Tabla con la Lista de Publicaciones para el Grupo Información Pública"><tr><th>Título</th></tr>
        <tr><td>BASES SELECTIVAS DE EMPLEO</td><td>22/12/2023</td><td></td>
        <td><a href="/informacionpublica/infopublica_ver.action;jsessionid=abc?id=100328">Mostrar</a></td></tr></table>
        <table class="listaPublicaciones"><tr><th>Título</th></tr>
        <tr><td>REGISTRO DE ACTIVIDADES</td><td>05/05/2023</td><td></td>
        <td><a href="/informacionpublica/infopublica_ver.action;jsessionid=abc?id=88039">Mostrar</a></td></tr></table>'''
        rows = parse_legacy_list(legacy, "https://cabranes.sede.e-ayuntamiento.es/action/infopublica?method=enter")
        self.assertEqual({row["documento_id"] for row in rows}, {"100328", "88039"})
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-12-22")
        self.assertEqual(rows[0]["categoria"], "Información Pública")
        self.assertNotIn("jsessionid", rows[0]["url"])

    def test_legacy_detail_preserves_description_and_attachment_labels(self):
        record = {
            "id": "cabranes-sedee-ayuntamiento-120085",
            "fuente": "archivo_sedee_cabranes",
            "documento_id": "120085",
            "url": "https://cabranes.sede.e-ayuntamiento.es/informacionpublica/infopublica_ver.action?id=120085",
            "titulo": "RESOLUCIÓN PROCESO SELECTIVO",
        }
        detail = '''<div id="contenido"><table>
        <tr><td class="Etiqueta">Título</td><td>RESOLUCIÓN PROCESO SELECTIVO</td></tr>
        <tr><th></th><th>Descripción</th><th>Sello de publicación</th><th>Fichero</th></tr>
        <tr><td>1738924859000</td><td>NOTIFICACIÓN RESOLUCIÓN FORMALIZACIÓN CONTRATO</td>
        <td><a href="/informacionpublica/infopublica_descargar.action?id=120085&amp;seal=1">Descargar</a></td>
        <td><a href="/informacionpublica/infopublica_descargar.action?id=120085&amp;file=1">Descargar</a></td></tr>
        </table></div>'''
        parsed = CabranesAyuntamientoAdapter._detail_record(record, detail, record["url"])
        self.assertEqual(parsed["descripcion"], "NOTIFICACIÓN RESOLUCIÓN FORMALIZACIÓN CONTRATO")
        self.assertEqual([a["titulo"] for a in parsed["adjuntos"]], ["Sello de publicación", "NOTIFICACIÓN RESOLUCIÓN FORMALIZACIÓN CONTRATO"])

    def test_reads_a_second_explicit_listing_page(self):
        first = CURRENT_HTML.replace("</table>", '</table><a rel="next" href="?page=2">Siguiente</a>')
        second = CURRENT_HTML.replace("5525", "5526").replace("RESOLUCIÓN LISTA PROVISIONAL DE ADMITIDOS", "ACTA DE PLENO")

        class FakeResponse:
            def __init__(self, text):
                self.text = text

            def raise_for_status(self):
                return None

        class FakeSession:
            def __init__(self):
                self.calls = []

            def get(self, url, **kwargs):
                self.calls.append(url)
                return FakeResponse(first if len(self.calls) == 1 else second)

        adapter = CabranesAyuntamientoAdapter("cabranes")
        rows, truncated, pages = adapter._read_list_pages(
            FakeSession(),
            "https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx",
            parse_sedipualba_list,
        )
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual({row["documento_id"] for row in rows}, {"5525", "5526"})

    def test_unconfirmed_empty_listing_is_marked_partial(self):
        class FakeResponse:
            text = "<html><body>Tablón de anuncios</body></html>"

            def raise_for_status(self):
                return None

        class FakeSession:
            def get(self, url, **kwargs):
                return FakeResponse()

        adapter = CabranesAyuntamientoAdapter("cabranes")
        rows, truncated, pages = adapter._read_list_pages(
            FakeSession(),
            "https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx",
            parse_sedipualba_list,
        )
        self.assertEqual(rows, [])
        self.assertTrue(truncated)
        self.assertEqual(pages, 1)

    def test_rss_is_parsed_with_same_stable_document_identity(self):
        rss = '''<rss version="2.0"><channel><item>
        <title>RESOLUCIÓN LISTA PROVISIONAL DE ADMITIDOS</title>
        <link>https://cabranes.sedelectronica.e-ayuntamiento.es/tablondeanuncios/anuncio.aspx?id=5525</link>
        <pubDate>Wed, 02 Dec 2026 00:00:00 GMT</pubDate>
        </item></channel></rss>'''
        row = parse_rss(rss)[0]
        self.assertEqual(row["id"], "cabranes-sedipualba-5525")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")

    def test_planning_inventory_and_registry_metadata(self):
        page = '''<div class="journal-content-article"><div class="detalle">
        Información pública Estudio de Detalle UE-Ps 4 "Parque Santolaya, Cabranes"
        <a href="/documents/187354/0/Memoria_del_Estudio_de_Detalle.pdf">Memoria de Estudio de Detalle</a>
        <a href="/documents/187354/0/Planos+Estudio+de+Detalle.pdf">Planos de Estudio de Detalle</a>
        <a href="https://www54.asturias.es/rpgur/action/publico/gestionConsulta?method=retrieve&amp;idInstrumento=1882">Plan General de Ordenación (PGO)</a>
        <a href="https://www54.asturias.es/rpgur/action/publico/gestionConsulta?method=retrieve&amp;idInstrumento=2926">Catálogo Urbanístico (CAU)</a>
        <a href="/documents/187354/1650606/Normas+Urbanisticas+Vigentes.pdf">Anteriores Normas Urbanísticas del Ayuntamiento de Cabranes</a>
        </div></div>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 4)
        study = next(row for row in rows if row["tipo"] == "estudio_detalle")
        self.assertEqual(len(study["documentos"]), 2)
        pgo = next(row for row in rows if row["tipo"] == "plan_general")
        detail = '''<html><body><h1>Registro de planeamiento y gestión urbanística</h1>
        <div class="item_row"><span class="item_25">Denominación :</span><span class="item_75">Plan General de Ordenación de Cabranes - vigente</span></div>
        <div class="item_row"><span class="item_25">Expediente :</span><span class="item_75">C-0183/14</span></div>
        <div class="item_row"><span class="item_25">Estado :</span><span class="item_75">Vigente</span></div>
        <div class="item_row"><span class="item_25">Notas :</span><span class="item_75">Instrumento municipal</span></div>
        <div class="item_row"><span class="item_25">acuerdo aprobación definitiva :</span><span class="item_75">12/07/2018</span></div>
        <div class="item_row"><span class="item_25">publicación BOPA aprobación definitiva :</span><span class="item_75">31/10/2018</span></div>
        <a href="https://sede.asturias.es/bopa/2018/10/31/2018-10538.pdf">31/10/2018</a></body></html>'''
        enriched = enrich_registry_record(pgo, detail, pgo["url"])
        self.assertEqual(enriched["expediente"], "C-0183/14")
        self.assertEqual(enriched["fecha_aprobacion"], "2018-07-12")
        self.assertEqual(enriched["fecha_publicacion"], "2018-10-31")
        self.assertEqual(enriched["estado"], "Vigente")
        self.assertEqual(len(enriched["documentos"]), 1)


if __name__ == "__main__":
    unittest.main()
