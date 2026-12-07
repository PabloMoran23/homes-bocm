import unittest

from municipio.adapters.penamellera_baja import parse_detail_page, parse_listing_page, parse_listing_pages


def listing(table_id, category, notice_id, title, published, end):
    return f'''<html><body><div class="GridViewRowHeader"><h2>{category}</h2>
      <table class="listaPublicaciones" id="tabla{table_id}"><tbody><tr>
      <td>{title}</td><td>{published}</td><td>{end}</td>
      <td><a href="/informacionpublica/infopublica_ver.action?id={notice_id}">Mostrar</a></td>
      </tr></tbody></table></div></body></html>'''


class PenamelleraBajaParserTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_original_category(self):
        html = listing("435", "01.- Convocatorias formación y empleo", "145106", "PLAN DE EMPLEO 2026-2027", "06/10/2026", "31/12/2027")
        [notice] = parse_listing_page(html)
        self.assertEqual(notice["titulo"], "PLAN DE EMPLEO 2026-2027")
        self.assertEqual(notice["categoria"], "01.- Convocatorias formación y empleo")
        self.assertNotIn("procedimiento", notice)
        self.assertEqual(notice["fecha_publicacion"], "2026-10-06")
        self.assertEqual(notice["fecha_fin"], "2027-12-31")
        self.assertEqual(notice["url"], "https://aytopbpanes.sede.e-ayuntamiento.es/informacionpublica/infopublica_ver.action?id=145106")

    def test_unions_multiple_listing_pages_and_deduplicates(self):
        first = listing("435", "01.- Convocatorias formación y empleo", "145106", "PLAN DE EMPLEO", "06/10/2026", "31/12/2027")
        second = listing("436", "02.- Publicaciones municipales", "145106", "PLAN DE EMPLEO", "06/10/2026", "31/12/2027") + listing("416", "03.- Otros anuncios y edictos", "81017", "CONVENIO MUNICIPAL", "27/07/2026", "30/06/2027")
        records = parse_listing_pages([("https://aytopbpanes.sede.e-ayuntamiento.es/page/1", first), ("https://aytopbpanes.sede.e-ayuntamiento.es/page/2", second)])
        self.assertEqual([row["documento_id"] for row in records], ["145106", "81017"])
        self.assertEqual(records[0]["categoria"], "01.- Convocatorias formación y empleo")
        self.assertEqual(records[1]["categoria"], "03.- Otros anuncios y edictos")

    def test_detail_preserves_attachment_title_and_public_url(self):
        html = '''<html><body><h1>Publicación de Tablón</h1>
          <table><tr><th>Título</th><td>Aviso general</td></tr>
          <tr><th>Fecha Publicación</th><td>12/11/2026</td></tr></table>
          <table id="listaFicheros"><tbody><tr><td>1</td><td>BASES DEL PROCEDIMIENTO</td>
          <td><a href="/informacionpublica/infopublica_descargar.action?id=42&amp;nombre=sello">Descargar</a>
          <a href="/informacionpublica/infopublica_descargar.action?id=42&amp;idDocumento=7">Descargar</a></td></tr></tbody></table>
          </body></html>'''
        result = parse_detail_page(html, "https://aytopbpanes.sede.e-ayuntamiento.es/detail?id=42")
        self.assertEqual(result["titulo"], "Aviso general")
        self.assertEqual(result["fecha_publicacion"], "2026-11-12")
        self.assertEqual(result["adjuntos"], [
            {"titulo": "BASES DEL PROCEDIMIENTO", "tipo": "sello_publicacion",
             "url": "https://aytopbpanes.sede.e-ayuntamiento.es/informacionpublica/infopublica_descargar.action?id=42&nombre=sello"},
            {"titulo": "BASES DEL PROCEDIMIENTO", "tipo": "fichero",
             "url": "https://aytopbpanes.sede.e-ayuntamiento.es/informacionpublica/infopublica_descargar.action?id=42&idDocumento=7"},
        ])


if __name__ == "__main__":
    unittest.main()
