import unittest

from municipio.adapters.la_alberca_de_zancara import (
    BANDOMOVIL,
    merge_notice_sources,
    parse_bandomovil_page,
    read_bandomovil,
    read_municipal_site,
)


def _card(notice_id, title, published, category, description):
    return f'''
    <a class="evento sinImagen" title="{title}"
       href="web_widget.php?municipio=laalbercadezancara&amp;sec=Bando&amp;id={notice_id}">
      <article><p>{description}</p></article>
      <span>{published}</span><span>{category}</span>
    </a>'''


class LaAlbercaDeZancaraNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_date(self):
        page = _card(
            "101", "Oferta de empleo municipal", "12-Noviembre-2026 10:30",
            "Empleo", "Convocatoria de empleo público.",
        )
        rows = parse_bandomovil_page(page, BANDOMOVIL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "bandomovil-101")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-12")
        self.assertIn("Convocatoria", rows[0]["descripcion"])

    def test_reads_all_pages_and_deduplicates_records(self):
        page1 = _card("101", "Oferta de empleo", "12-Noviembre-2026 10:30", "Empleo", "Bases.")
        page1 += '<a href="https://www.bandomovil.com/web_widget.php?municipio=laalbercadezancara&amp;pag=2">2</a>'
        page2 = _card("102", "Aviso municipal", "13-Noviembre-2026 09:00", "Avisos", "Información.")
        page2 += _card("102", "Aviso municipal", "13-Noviembre-2026 09:00", "Avisos", "Información.")
        pages = {1: page1, 2: page2}
        visited = []

        def fetch(url):
            visited.append(url)
            page_number = 2 if "pag=2" in url else 1
            return pages[page_number]

        rows, page_count, truncated = read_bandomovil(fetch=fetch)
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual({row["id"] for row in rows}, {"bandomovil-101", "bandomovil-102"})

    def test_reads_legacy_municipal_archive_pagination(self):
        first = '''<div class="catItemView"><h3 class="catItemTitle"><a href="/item/8-notice">Notice</a></h3>
                   <div class="catItemIntroText">Public notice</div></div>
                   <a href="/?start=16">Siguiente</a>'''
        second = '''<div class="catItemView"><h3 class="catItemTitle"><a href="/item/7-rule">Rule</a></h3>
                    <div class="catItemIntroText"><a href="/files/rule.pdf">Download</a></div></div>'''
        visited = []

        def fetch(url):
            visited.append(url)
            return second if "start=16" in url else first

        rows, pages, truncated = read_municipal_site(fetch=fetch)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual({row["id"] for row in rows}, {"albercadezancara-web-8", "albercadezancara-web-7"})
        rule = next(row for row in rows if row["documento_id"] == "7")
        self.assertEqual(rule["adjuntos"][0]["url"], "https://www.albercadezancara.es/files/rule.pdf")

    def test_deduplicates_an_exact_legacy_mirror_and_keeps_both_urls(self):
        rows = merge_notice_sources([
            {"id": "bandomovil-42", "fuente_original": "bandomovil", "titulo": "Semana Cultural 2016",
             "fecha_publicacion": "2016-04-20", "url": "https://www.bandomovil.com/item/42", "enlaces": [], "adjuntos": []},
            {"id": "legacy-17", "fuente_original": "web_municipal", "titulo": "Semana Cultural 2016",
             "fecha_publicacion": None, "url": "https://www.albercadezancara.es/item/17", "enlaces": [], "adjuntos": []},
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(set(rows[0]["fuentes_originales"]), {"bandomovil", "web_municipal"})
        self.assertEqual(len(rows[0]["urls_fuente"]), 2)


if __name__ == "__main__":
    unittest.main()
