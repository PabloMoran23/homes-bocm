import unittest

from municipio.adapters.lobon import (
    MUNICIPAL_ATOM,
    MUNICIPAL_BOARD,
    MUNICIPAL_BOP,
    LobonAyuntamientoAdapter,
    parse_bop_page,
    parse_diputacion_rows,
)


class LobonAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_diputacion_rows({"listaExpedientes": [{
            "idExp": "77", "nombre": "Bolsa de empleo de auxiliar administrativo",
            "anno": "2026", "codigo": "9", "fechaPublicacion": "02/12/2026",
            "fechaCaducidad": "", "fechaCreacion": "01/12/2026",
            "tipoDes": "Empleo", "estadoDes": "En exposición",
        }]}, "https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&ent_id=138&idioma=1")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bolsa de empleo de auxiliar administrativo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["categoria"], "Empleo")

    def test_bop_parser_extracts_notice_and_explicit_date(self):
        page = '''<a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=12&amp;FechaSolicitada=202612010000">[5000/2026] Oferta de empleo</a>'''
        rows, following = parse_bop_page(page, MUNICIPAL_BOP)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["expediente"], "5000/2026")
        self.assertIsNone(following)

    def test_read_anuncios_follows_all_exposed_bop_pages(self):
        first = '''<a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=1&amp;FechaSolicitada=202612010000">[1/2026] Empleo municipal</a><a rel="next" href="https://lobon.es/bop.php?page=2">Siguiente</a>'''
        second = '''<a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=2&amp;FechaSolicitada=202612020000">[2/2026] Subvención cultural</a>'''
        calls = []

        class FakeAdapter(LobonAyuntamientoAdapter):
            def _open(self, url, opener):
                calls.append(url)
                if url == MUNICIPAL_BOARD:
                    return b"<h1>Tablon de Anuncios</h1>"
                if url == MUNICIPAL_ATOM:
                    return b'<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
                if url == MUNICIPAL_BOP:
                    return first.encode()
                if url.endswith("page=2"):
                    return second.encode()
                raise AssertionError(url)

            def _diputacion(self, opener):
                return [{"id": "lobon-dip-badajoz-exp-77", "fuente": "lobon_tablon_virtual",
                         "url": "https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&ent_id=138&idioma=1",
                         "titulo": "Bolsa de empleo", "fecha_publicacion": "2026-12-02"}]

        result = FakeAdapter("lobon").read_anuncios(MUNICIPAL_BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios if row.get("fuente_origen") == "lobon_bop_municipal"}, {"1", "2"})
        self.assertIn("https://lobon.es/bop.php?page=2", calls)
        self.assertEqual(result.clicks, 5)


if __name__ == "__main__":
    unittest.main()
