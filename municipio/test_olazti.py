import unittest

from municipio.adapters.olazti import _collect_pages, _records


def listing(number, title, pages=1):
    options = "".join(
        f'<option value="{i}"{" selected=\"selected\"" if i == number else ""}>Página {i + 1} de {pages}</option>'
        for i in range(pages)
    )
    return f'''<html><form>
      <input type="hidden" name="__VIEWSTATE" value="state-{number}" />
      <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
      <table class="tabla gridview"><tbody><tr>
        <td><a href="https://sedeelectronica.olazti.es/tablondeanuncios/anuncio.aspx?id={100 + number}">Ver</a></td>
        <td><span>{"03/04/2025 - 10/04/2025"}</span></td><td>{title}</td>
      </tr></tbody></table></form></html>'''


class _Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


class _PagedSession:
    def __init__(self):
        self.posts = []

    def post(self, url, data, timeout):
        self.posts.append((url, data, timeout))
        return _Response(listing(1, "Edicto de cobro de contribución", pages=2))


class OlaztiBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_explicit_dates(self):
        record = _records(listing(0, "Edicto de cobro de contribución"))[0]
        self.assertEqual(record["titulo"], "Edicto de cobro de contribución")
        self.assertEqual(record["fecha_publicacion"], "2025-04-03")
        self.assertEqual(record["fecha_fin"], "2025-04-10")
        self.assertEqual(record["url"], "https://sedeelectronica.olazti.es/tablondeanuncios/anuncio.aspx?id=100")

    def test_collects_all_pages_without_filtering_notice_types(self):
        session = _PagedSession()
        rows, visited, truncated = _collect_pages(
            session,
            "https://sedeelectronica.olazti.es/tablondeanuncios/default.aspx?pub=false",
            listing(0, "Bando de camino cerrado", pages=2),
        )
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Bando de camino cerrado", "Edicto de cobro de contribución"])
        self.assertEqual(session.posts[0][1]["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], "1")


if __name__ == "__main__":
    unittest.main()
