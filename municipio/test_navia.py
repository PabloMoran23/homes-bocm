from __future__ import annotations

import unittest

from municipio.adapters.navia import NaviaAyuntamientoAdapter, parse_listing


def _listing(category: str, items: list[tuple[str, str, str]], next_href: str = "") -> str:
    rows = "".join(
        f'<tr><td class="listaPublicacionesDescripcion">{title}</td>'
        f'<td class="listaPublicacionesFechaPublicacion">{published}</td>'
        f'<td class="listaPublicacionesFechaFin"></td>'
        f'<td><a href="/informacionpublica/infopublica_ver.action?id={doc_id}">Mostrar</a></td></tr>'
        for doc_id, title, published in items
    )
    nxt = f'<a rel="next" href="{next_href}">Siguiente</a>' if next_href else ""
    return f'<h2>{category}</h2><table class="listaPublicaciones dataTable">{rows}</table>{nxt}'


class NaviaParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_category(self):
        html = _listing("Oferta de empleo público y selección de personal", [("51", "Convocatoria de empleo", "04/12/2026")])
        rows, next_page = parse_listing(html)
        self.assertEqual(next_page, "")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Oferta de empleo público y selección de personal")
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "04/12/2026")

    def test_follows_multiple_listing_pages_and_deduplicates(self):
        first = _listing("Anuncios Varios", [("1", "Primer anuncio", "01/12/2026")], "/segunda")
        second = _listing("Urbanismo", [("2", "Aviso urbanístico", "02/12/2026")])
        pages = {
            "https://example.test/board": first,
            "https://example.test/segunda": second,
        }
        adapter = NaviaAyuntamientoAdapter("navia", {"request_delay_s": 0})
        adapter._fetch = lambda url: pages[url] if url in pages else '<table class="bloque"><tr><td class="Etiqueta">Título</td><td class="Descripcion">x</td></tr></table>'
        result = adapter.read_anuncios("https://example.test/board")
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
