from __future__ import annotations

import unittest

from municipio.adapters.cuevas_del_campo import _announcement_links, _archive_records, _article_record
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "General") -> str:
    return f'''
    <tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-{doc_id}</td>
    <td class="class_folderName">Tablón municipal</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">06/12/2026</td>
    <a href="/preview-document/{doc_id}"></a></tr>
    '''


class CuevasDelCampoAdapterTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_reads_next_page(self):
        first = (
            "<html>"
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de sesión extraordinaria")
            + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
            + "</html>"
        )
        second = "<ajax-response>" + _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación inicial del planeamiento", "Urbanismo"
        ) + "</ajax-response>"
        responses = iter([first, second])
        seen_urls = []

        def fetch(request):
            seen_urls.append(request.full_url)
            return next(responses)

        result = read_board("https://ayuntamientodecuevasdelcampo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Convocatoria de sesión extraordinaria", [row["titulo"] for row in result.anuncios])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(len(seen_urls), 2)

    def test_municipal_announcement_archive_article_and_document(self):
        html = """
        <div class="contenido"><h2>Noticias</h2><h3>No debe incluirse</h3>
        <a href="/municipio/noticias/no-incluir/">Ir al detalle</a>
        <h2>ANUNCIOS</h2><a href="/participacion/anuncios/punto-limpio/">Ir al detalle</a>
        <h3>Punto Limpio de Cuevas Del Campo</h3></div>
        """
        links = _announcement_links(html, "https://cuevasdelcampo.es/participacion/anuncios/")
        self.assertEqual(links, [(
            "Punto Limpio de Cuevas Del Campo",
            "https://cuevasdelcampo.es/participacion/anuncios/punto-limpio/",
        )])
        record = _article_record(
            links[0][0], links[0][1],
            "<div class='contenido'><p>lunes 22 de enero 2024</p><p>Punto Limpio</p>"
            "<a href='/pdflink/documento.pdf'>Descargar en PDF</a></div>",
        )
        self.assertEqual(record["fecha_publicacion"], "2024-01-22")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["adjuntos"][0]["url"], "https://cuevasdelcampo.es/pdflink/documento.pdf")

    def test_official_bando_archive_keeps_document_without_invented_date(self):
        rows = _archive_records(
            '<a href="/export/sites/CuevasDelCampo/.galleries/Bandos-Municipales/Bando-Natalidad-2024.pdf">Bando Natalidad 2024</a>'
            '<a href="https://example.org/outside.pdf">Fuera</a>',
            "https://cuevasdelcampo.es/ayuntamiento/bandos-municipales/",
            "Bandos Municipales",
            "/export/sites/CuevasDelCampo/.galleries/Bandos-Municipales/",
        )
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["categoria"], "Bandos Municipales")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://cuevasdelcampo.es/export/sites/CuevasDelCampo/.galleries/Bandos-Municipales/Bando-Natalidad-2024.pdf")


if __name__ == "__main__":
    unittest.main()
