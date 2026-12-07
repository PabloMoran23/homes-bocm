import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.mazarambroz import (
    ARCHIVE_URL,
    MazarambrozAyuntamientoAdapter,
    parse_archive_page,
)
from municipio.gestiona_board import BoardResult


def archive_page(rows, page, pages, next_start=None):
    articles = "".join(
        f'''<article><header><h2><a href="/ayuntamiento/administracion-y-gestion/tablon-de-anuncios/{slug}">{title}</a></h2></header>
        <aside><dd class="category-name"><span itemprop="genre">Tablón de anuncios y bandos</span></dd>
        <time datetime="{date}T10:00:00+00:00">fecha</time></aside>
        <section><a href="/images/{slug}.pdf">Ver documento</a></section></article>'''
        for slug, title, date in rows
    )
    next_link = f'<a href="?start={next_start}">Siguiente</a>' if next_start is not None else ""
    return f"<html><body>{articles}<p>Página {page} de {pages}</p>{next_link}</body></html>"


class MazarambrozAdapterTest(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = archive_page([("bando", "Bando: suspensión de romería", "2025-08-12")], 1, 1)
        rows, next_url, pages = parse_archive_page(ARCHIVE_URL, ARCHIVE_URL, html)
        self.assertEqual(next_url, None)
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]["titulo"], "Bando: suspensión de romería")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-08-12")
        self.assertIn("adjuntos", rows[0])

    def test_reads_all_archive_pages_and_unions_gestiona(self):
        pages = {
            ARCHIVE_URL: archive_page([("reglas", "Ordenanza de uso", "2026-01-03")], 1, 2, 5),
            ARCHIVE_URL + "?start=5": archive_page([("empleo", "Convocatoria de empleo", "2026-02-04")], 2, 2),
        }
        visited = []

        def fetch(url):
            if url in pages:
                visited.append(url)
                return pages[url]
            return archive_page([("detail", "Detalle", "2026-01-01")], 1, 1)

        mirror_row = {"id": "gestiona-stable", "titulo": "Publicación en sede", "url": "https://mazarambroz.sedelectronica.es/doc"}

        def mirror_reader(url, **kwargs):
            self.assertEqual(url, "https://mazarambroz.sedelectronica.es/board/")
            return BoardResult(url, [mirror_row], 0, False)

        adapter = MazarambrozAyuntamientoAdapter("mazarambroz")
        result = adapter.read_anuncios(ARCHIVE_URL, fetch=fetch, gestiona_reader=mirror_reader, delay_s=0)
        self.assertEqual(visited, [ARCHIVE_URL, ARCHIVE_URL + "?start=5"])
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
