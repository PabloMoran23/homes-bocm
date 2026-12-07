import unittest

from municipio.adapters.etxarri_aranatz import EtxarriAranatzAyuntamientoAdapter


class EtxarriAranatzParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = """<html><div class='page-header'><h1>Edictos</h1></div>
        <div class='doc_adjunto'><h4>Convocatoria de empleo temporal</h4>
        <p>Plazo de presentación hasta 20/02/2025</p>
        <p><a href='/Argazkiak/Dokumentuak/empleo.pdf'>Descargar</a></p></div></html>"""
        rows = EtxarriAranatzAyuntamientoAdapter.parse_archive_page(
            html, "https://www.etxarriaranatz.eus/es/documentos/18/1", "Edictos")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(rows[0]["categoria"], "Edictos")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"],
                         "https://www.etxarriaranatz.eus/Argazkiak/Dokumentuak/empleo.pdf")

    def test_archive_pagination_visits_every_page(self):
        first = """<div class='page-header'><h1>Edictos</h1></div>
        <div class='doc_adjunto'><h4>Aviso A</h4></div>
        <ul class='pagination'><li><a aria-label='Siguiente' href='/es/documentos/18/2'>»</a></li></ul>"""
        second = """<div class='page-header'><h1>Edictos</h1></div>
        <div class='doc_adjunto'><h4>Aviso B</h4></div>
        <ul class='pagination'><li class='disabled'><a aria-label='Siguiente' href='/es/documentos/18/2'>»</a></li></ul>"""
        pages = {
            "https://www.etxarriaranatz.eus/es/documentos/18": first,
            "https://www.etxarriaranatz.eus/es/documentos/18/2": second,
        }
        adapter = EtxarriAranatzAyuntamientoAdapter("etxarri-aranatz", {"fetch": pages.__getitem__})
        rows, count, truncated = adapter._read_archive(
            "https://www.etxarriaranatz.eus/es/documentos/18", category_id=18)
        self.assertEqual(count, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Aviso A", "Aviso B"])

    def test_employment_mirror_keeps_each_post_and_documented_date(self):
        html = """<div class='noticias_listado'>
        <div class='noticia'><div class='row hijo'><h2><a href='es/noticias/oferta-a'>Oferta A</a></h2>
        <span class='fecha'>03/11/2026</span><p>Convocatoria de empleo público</p>
        <a href='/Argazkiak/files/a.pdf'>Bases</a></div>
        <div class='row hijo'><h2><a href='es/noticias/oferta-b'>Oferta B</a></h2>
        <span class='fecha'>04/11/2026</span></div></div></div>"""
        rows = EtxarriAranatzAyuntamientoAdapter.parse_news_page(
            html, "https://www.etxarriaranatz.eus/es/ofertas-de-empleo", "Ofertas de empleo")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["url"], "https://www.etxarriaranatz.eus/es/noticias/oferta-a")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-03")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.etxarriaranatz.eus/Argazkiak/files/a.pdf")


if __name__ == "__main__":
    unittest.main()
