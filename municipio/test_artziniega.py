import unittest

from municipio.adapters.artziniega import collect_pages, parse_search_page


def result_row(notice, title, date, issuer="AYUNTAMIENTO DE ARTZINIEGA"):
    year, issue, number = notice.split("-")
    return f"""
    <tr>
      <td><span id="grdAnuncios__ctl3_lblFecha">{date}</span></td>
      <td><span id="grdAnuncios__ctl3_lblAnuBoletin2">{year}-{issue}</span></td>
      <td><input name="grdAnuncios:_ctl3:btnAnuncio" value="{year}-{number}" /></td>
      <td><span id="grdAnuncios__ctl3_Label1"><a id="grdAnuncios__ctl3_lnkHtml1"
        href="../Busquedas/Resultado.aspx?File=Boletines/{year}/{issue}/{year}_{issue}_{number}_C.xml&amp;hl=Artziniega">{title}</a></span>
        <span id="grdAnuncios__ctl3_lblTitSeccionnn">Administración Local - Municipios - {issuer}</span></td>
      <td><a href="../Boletines/{year}/{issue}/{year}_{issue}_{number}_C.pdf">PDF</a></td>
    </tr>"""


def page(body, *, next_page=False, total=1):
    next_control = '<input name="btnSiguiente1" value="" />' if next_page else ""
    return f"<html><body>Total anuncios encontrados: {total}<table>{body}</table>{next_control}</body></html>"


class ArtziniegaArchiveTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_official_metadata(self):
        html = page(result_row(
            "2026-140-03403",
            "Aprobación de las bases reguladoras de subvenciones culturales y deportivas",
            "04-12-2026",
        ))
        rows, has_next, total = parse_search_page(html)
        self.assertFalse(has_next)
        self.assertEqual(total, 1)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["categoria"], "Municipios")
        self.assertEqual(row["documento_id"], "2026/140/03403")
        self.assertIn("2026_140_03403_C.pdf", row["url_documento"])
        self.assertTrue(row["id"].startswith("botha-artziniega-"))

    def test_collects_and_deduplicates_multiple_pages(self):
        first = page(result_row("2026-140-03403", "Subvenciones culturales", "04-12-2026"), next_page=True, total=2)
        second = page(result_row("2026-137-03361", "Ordenanza de precios públicos", "27-11-2026"), total=2)
        visited = []

        def fetch(index):
            visited.append(index)
            return (first, second)[index]

        rows, pages, truncated = collect_pages(fetch)
        self.assertEqual(visited, [0, 1])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual([row["fecha_publicacion"] for row in rows], ["2026-12-04", "2026-11-27"])

    def test_filters_other_municipal_issuers(self):
        html = page(result_row("2026-020-00001", "Ordenanza local", "16-02-2026", "AYUNTAMIENTO DE AYALA"))
        rows, _, _ = parse_search_page(html)
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
