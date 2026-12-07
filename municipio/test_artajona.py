import unittest

from municipio.adapters.artajona import (
    ARCHIVE_URL,
    HOST,
    _notice_metadata,
    collect_archive_pages,
    parse_notice_list,
    parse_siun_project,
)


def archive_page(index, pages, rows):
    options = "".join(
        f'<option value="{n}"{" selected=\"selected\"" if n == index else ""}>Página {n + 1} de {pages}</option>'
        for n in range(pages)
    )
    return f'''<html><body><form action="default.aspx?pub=false">
      <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
      <table class="tabla gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>{rows}</table>
    </form></body></html>'''


def notice_row(identifier, date_text, title):
    return f'''<tbody><tr><td><a href="https://{HOST}/tablondeanuncios/anuncio.aspx?id={identifier}" title="{title}"></a></td>
      <td>{date_text}</td><td>{title}</td></tr></tbody>'''


class ArtajonaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_published_dates(self):
        html = archive_page(0, 1, notice_row(
            "22887", "28/04/2026 - 08/05/2026", "Lista definitiva de aspirantes",
        ))
        rows = parse_notice_list(html, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "artajona-sedipualba-22887")
        self.assertEqual(rows[0]["titulo"], "Lista definitiva de aspirantes")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-28")
        self.assertEqual(rows[0]["fecha_fin"], "2026-05-08")

    def test_every_advertised_archive_page_is_loaded(self):
        first = archive_page(0, 3, notice_row("1", "01/01/2026 - 31/01/2026", "Bando municipal"))
        second = archive_page(1, 3, notice_row("2", "02/01/2026 - 01/02/2026", "Aprobación de presupuesto"))
        third = archive_page(2, 3, notice_row("3", "03/01/2026 - 02/02/2026", "Convocatoria de empleo"))
        visited = []

        def load(index, previous):
            visited.append(index)
            return {1: second, 2: third}[index]

        pages, truncated = collect_archive_pages(first, load)
        self.assertFalse(truncated)
        self.assertEqual([index for index, _ in pages], [0, 1, 2])
        self.assertEqual(visited, [1, 2])
        rows = [record for _, page in pages for record in parse_notice_list(page)]
        self.assertEqual([record["id"] for record in rows], [
            "artajona-sedipualba-1", "artajona-sedipualba-2", "artajona-sedipualba-3",
        ])

    def test_page_failure_marks_partial_coverage(self):
        first = archive_page(0, 2, notice_row("1", "01/01/2026 - 31/01/2026", "Bando municipal"))

        def fail(index, previous):
            raise OSError("temporary failure")

        pages, truncated = collect_archive_pages(first, fail)
        self.assertTrue(truncated)
        self.assertEqual(len(pages), 1)

    def test_detail_keeps_official_attachment_links_and_seal_time(self):
        record = {
            "documento_id": "23683",
            "titulo": "Aprobacion expediente de cuentas ejericio 2025",
        }
        page = f'''<html><body><h1>Tablón de anuncios</h1><h2>{record['titulo']}</h2>
          <p>Código de anuncio: 23683</p><p>Sello de tiempo 22/05/2026 13:51</p>
          <a href="/tablondeanuncios/documento.aspx?id=56763&amp;modo=guardar">Orden de publicación</a>
        </body></html>'''
        metadata, doc_ids = _notice_metadata(page, record, ARCHIVE_URL)
        self.assertEqual(metadata["codigo_anuncio"], "23683")
        self.assertEqual(metadata["titulo"], record["titulo"])
        self.assertNotIn("expediente", metadata)
        self.assertEqual(metadata["sello_tiempo"], "2026-05-22T13:51")
        self.assertEqual(doc_ids, ["56763"])
        self.assertEqual(metadata["adjuntos"][0]["url"],
                         f"https://{HOST}/tablondeanuncios/documento.aspx?id=56763&modo=guardar")

    def test_siun_record_preserves_procedure_date_and_documents(self):
        summary = {
            "idInstrumento": 1737,
            "denominacion": "U.C.-3.2",
            "tipoInstrumento": "Modificación de Plan Municipal",
            "fechaDefinitiva": "2000-08-30T00:00:00",
            "municipios": [{"denominacion": "ARTAJONA"}],
        }
        detail = {
            "idInstrumento": 1737,
            "fechaDefinitiva": "2000-08-30T00:00:00",
            "numExpediente": None,
            "vigencia": True,
            "tramites": [{
                "fecha": "2000-08-30T00:00:00",
                "fase": {"denominacion": "Definitiva"},
                "resolucion": {"denominacion": "Aprobación"},
                "numBon": 105,
                "numAnuncio": 30,
            }],
            "instrumentosDocumentos": [{
                "idDocumento": 3652,
                "denominacion": "Proyecto",
                "rutaFichero": "https://administracionelectronica.navarra.es/documento.pdf",
            }],
        }
        row = parse_siun_project(summary, detail)
        self.assertEqual(row["id"], "artajona-siun-1737")
        self.assertEqual(row["fecha_aprob"], "2000-08-30")
        self.assertEqual(row["procedimientos"][0]["fecha"], "2000-08-30")
        self.assertEqual(row["fase"], "Definitiva — Aprobación")
        self.assertEqual(row["documentos"][0]["url"], detail["instrumentosDocumentos"][0]["rutaFichero"])


if __name__ == "__main__":
    unittest.main()
