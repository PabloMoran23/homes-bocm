import unittest

from municipio.adapters.villasequilla import parse_bandomovil_page, read_bandomovil


def _card(post_id, title, date, category, description):
    return f'''<ul class="post-list"><li><a href="/villasequilla/{post_id}/0">
      <div class="post-details"><h3>{title}</h3>
      <div class="post-publication"><p>{date}</p></div>
      <span class="badge">{category}</span>
      <div class="comunicadobody">{description}</div></div></a></li></ul>'''


class VillasequillaBandomovilTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_category(self):
        html = _card("80001", "Concierto de verano", "4-Julio-2026 10:30", "Cultura", "Programa municipal")
        rows, pages = parse_bandomovil_page(html)
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Cultura")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-07-04")
        self.assertEqual(rows[0]["titulo"], "Concierto de verano")

    def test_archive_visits_every_advertised_page(self):
        first = _card("80001", "Concierto de verano", "4-Julio-2026 10:30", "Cultura", "Actuación") + '''
          <a onclick="window.location.href='/web.php?municipio=villasequilla&amp;pag=1'"></a>
          <a onclick="window.location.href='/web.php?municipio=villasequilla&amp;pag=2'"></a>'''
        second = _card("80002", "Bando sobre residuos", "3-Junio-2026 09:00", "Medio Ambiente", "Normas públicas")
        detail1 = _card("80001", "Concierto de verano", "4-Julio-2026 10:30", "Cultura", "Actuación completa")
        detail2 = _card("80002", "Bando sobre residuos", "3-Junio-2026 09:00", "Medio Ambiente", "Normas completas")
        visited = []

        def fake_fetch(url):
            visited.append(url)
            if url == "https://www.bandomovil.com/villasequilla":
                return first
            if "pag=2" in url:
                return second
            if url.endswith("/80001/0"):
                return detail1
            if url.endswith("/80002/0"):
                return detail2
            raise AssertionError(f"Unexpected source request: {url}")

        rows, pages_visited, truncated = read_bandomovil(fetch=fake_fetch)
        self.assertFalse(truncated)
        self.assertEqual(pages_visited, 4)
        self.assertIn("pag=2", " ".join(visited))
        self.assertEqual([row["id"] for row in rows], ["villasequilla-bandomovil-80001", "villasequilla-bandomovil-80002"])
        self.assertEqual(rows[1]["categoria"], "Medio Ambiente")
        self.assertEqual(rows[1]["descripcion"], "Normas completas")


if __name__ == "__main__":
    unittest.main()
