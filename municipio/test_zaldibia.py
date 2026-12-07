import unittest

from municipio.adapters.zaldibia import (
    EXPOSURE_URL,
    OPE_URL,
    ZaldibiaAyuntamientoAdapter,
    parse_exposure,
)


class ZaldibiaAdapterTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_dates_and_attachments(self):
        detail = """
        <main><h1>Expediente 2026ILAK0001</h1>
        <p>Convocatoria ADMINISTRATIVO/A Información</p>
        <p>Periodo de inscripción 02/03/2026 - 20/03/2026</p>
        <p>Boletín Oficial de Gipuzkoa 14/02/2026</p>
        <a href="https://ssl7.gipuzkoa.net/convocatorias/seleccion/apuntes/bases.pdf">Bases</a>
        </main>
        """
        record = __import__("municipio.adapters.zaldibia", fromlist=["parse_ope_detail"]).parse_ope_detail(
            detail, "https://erakunde.egoitza.gipuzkoa.eus/offer/1", "ADMINISTRATIVO/A", "7001"
        )
        self.assertEqual(record["categoria"], "Ofertas de empleo público")
        self.assertEqual(record["expediente"], "2026ILAK0001")
        self.assertEqual(record["fecha_publicacion"], "2026-02-14")
        self.assertEqual(record["periodo_inscripcion_inicio"], "2026-03-02")
        self.assertEqual(record["periodo_inscripcion_fin"], "2026-03-20")
        self.assertEqual(record["adjuntos"][0]["url"], "https://ssl7.gipuzkoa.net/convocatorias/seleccion/apuntes/bases.pdf")

    def test_empty_exposure_requires_official_empty_message(self):
        page = '<div class="contenidoExpediente"><p>No se han encontrado expedientes.</p></div>'
        self.assertEqual(parse_exposure(page, EXPOSURE_URL), [])
        with self.assertRaises(ValueError):
            parse_exposure("<html><body>Portal error</body></html>", EXPOSURE_URL)

    def test_reader_follows_multiple_list_pages_and_deduplicates(self):
        page_one = f'''<h1>Ofertas de empleo</h1>
          <a href="/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/7001/0/78/ver">Técnica</a>
          <a rel="next" href="{OPE_URL}&pagina=2">Siguiente</a>'''
        page_two = '''<h1>Ofertas de empleo</h1>
          <a href="/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/7002/0/78/ver">Conserje</a>'''
        details = {
            "https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/7001/0/78/ver":
                "<p>Expediente 2026ILAK0001 Convocatoria Técnica Información</p>",
            "https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/7002/0/78/ver":
                "<p>Expediente 2026ILAK0002 Convocatoria Conserje Información</p>",
        }
        pages = {
            EXPOSURE_URL: '<div class="contenidoExpediente"><p>No se han encontrado expedientes.</p></div>',
            OPE_URL: page_one,
            OPE_URL + "&pagina=2": page_two,
            **details,
        }
        adapter = ZaldibiaAyuntamientoAdapter("zaldibia", config={})
        result = adapter.read_anuncios(EXPOSURE_URL, fetch=pages.__getitem__, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"7001", "7002"})
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 4)  # extra list page and two offer details


if __name__ == "__main__":
    unittest.main()
