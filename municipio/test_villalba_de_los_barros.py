from __future__ import annotations

import unittest

from municipio.adapters.villalba_de_los_barros import (
    parse_bandomovil_page,
    read_bandomovil_archive,
)


def archive_page(post_id: int, title: str, publication: str, category: str, description: str) -> str:
    return f'''<!doctype html><html><body><div class="post-list">
      <a href="/villalbadelosbarros/{post_id}/1"><div class="post">
        <div class="post-details"><div class="post-category"><h3>{title}</h3></div>
        <div class="post-publication"><p>{publication}</p></div><span class="badge">{category}</span>
        <div class="comunicadobody"><div>{description}<ul class="adjuntos"><li>
        <a href="https://www.bandomovil.com/userFiles/test.pdf">documento.pdf</a></li></ul></div></div>
      </div></a></div></body></html>'''


class VillalbaDeLosBarrosNoticeTests(unittest.TestCase):
    def test_non_urban_notice_preserves_date_category_and_attachment(self):
        html = archive_page(
            987654, "CORTE DE SUMINISTRO DE AGUA", "23-Octubre-2026 09:47",
            "Info General", "Aviso municipal de interrupción del suministro de agua.",
        )
        rows = parse_bandomovil_page(html, "https://www.bandomovil.com/villalbadelosbarros")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "CORTE DE SUMINISTRO DE AGUA")
        self.assertEqual(row["fecha_publicacion"], "2026-10-23")
        self.assertEqual(row["categoria"], "Info General")
        self.assertIn("suministro de agua", row["descripcion"])
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.bandomovil.com/userFiles/test.pdf")
        self.assertEqual(row["id"], "bandomovil-villalbadelosbarros-987654")

    def test_reads_all_archive_pages_and_stops_at_confirmed_empty_page(self):
        page1 = archive_page(987654, "Corte de agua", "23-Octubre-2026 09:47", "Info General", "Aviso")
        page2 = archive_page(987653, "Bases de empleo", "22-Octubre-2026 12:00", "Empleo", "Convocatoria")
        empty_page = '<html><body><div class="post-list"></div></body></html>'
        visited = []

        def fetch(url):
            visited.append(url)
            if url.endswith("/villalbadelosbarros"):
                return page1
            if "pag=2" in url:
                return page2
            if "pag=3" in url:
                return empty_page
            self.fail(f"unexpected page {url}")

        rows, pages, truncated = read_bandomovil_archive(fetch)
        self.assertEqual(pages, 3)
        self.assertEqual(len(visited), 3)
        self.assertEqual(len(rows), 2)
        self.assertFalse(truncated)
        self.assertEqual(rows[1]["categoria"], "Empleo")


if __name__ == "__main__":
    unittest.main()
