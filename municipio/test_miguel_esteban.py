import unittest

from municipio.adapters.miguel_esteban import _dedupe_union, parse_archive_page


def archive_page(entries, next_url=""):
    cards = "".join(
        f'''<div class="item"><h2><a href="{url}">{title}</a></h2>
        <div class="post-tags"><a href="/informacion-de-relevancia-juridica/anuncios.html">Anuncios</a></div>
        <div class="post-desc"><p>{description}</p><p><a class="wf_file" href="{file}">Documento</a></p></div></div>'''
        for title, url, description, file in entries
    )
    pager = f'<div class="pagination"><a title="Siguiente" href="{next_url}">Siguiente</a></div>' if next_url else ""
    return f'<div class="items-row">{cards}</div>{pager}'


class MiguelEstebanAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_and_attachment_are_kept(self):
        html = archive_page([(
            "Anuncio sobre limpieza de solares",
            "/ayuntamiento/anuncios/3450-anuncio-sobre-limpieza-de-solares.html",
            "Aviso municipal sobre mantenimiento de solares.",
            "/images/2026/solar.pdf",
        )])
        records, next_url = parse_archive_page(html, "https://miguelesteban.es/informacion-de-relevancia-juridica/anuncios.html")
        self.assertIsNone(next_url)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Anuncio sobre limpieza de solares")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], None)
        self.assertEqual(records[0]["adjuntos"][0]["url"], "https://miguelesteban.es/images/2026/solar.pdf")

    def test_archive_pagination_and_deduplication(self):
        first_url = "https://miguelesteban.es/informacion-de-relevancia-juridica/anuncios.html"
        first, next_url = parse_archive_page(
            archive_page([("Bando limpieza", "/ayuntamiento/anuncios/1.html", "Bando.", "/images/a.pdf")], "?start=3"),
            first_url,
        )
        self.assertEqual(next_url, "https://miguelesteban.es/informacion-de-relevancia-juridica/anuncios.html?start=3")
        second, last_url = parse_archive_page(
            archive_page([("Anuncio empleo", "/ayuntamiento/anuncios/2.html", "Convocatoria.", "/images/b.pdf")]),
            next_url,
        )
        self.assertIsNone(last_url)
        repeated_gest = {**first[0], "fuente": "gestiona", "id": "gestiona-distinto"}
        merged = _dedupe_union(first + second + [repeated_gest, {**repeated_gest, "titulo": "Otra cosa"}])
        self.assertEqual(len(merged), 3)
        self.assertEqual(set(merged[0]["fuentes"]), {"miguel_esteban_web", "gestiona"})
        same_source = _dedupe_union([repeated_gest, {**repeated_gest, "id": "gestiona-distinto-2"}])
        self.assertEqual(len(same_source), 2)


if __name__ == "__main__":
    unittest.main()
