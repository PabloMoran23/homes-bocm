import unittest
from urllib.request import Request

from municipio.adapters.montiel import parse_archive, parse_bandos
from municipio.gestiona_board import read_board


class MontielParserTests(unittest.TestCase):
    def test_archive_captures_non_urbanism_notice_and_original_metadata(self):
        html = """
        <article class="document-row">
          <div class="doc-main"><div class="doc-meta"><span>Convocatorias</span><span>Noticias</span><time>23/11/2026</time></div>
          <h2>Convocatoria de empleo público para limpieza</h2><p>Bases aprobadas por decreto municipal.</p></div>
          <a class="button doc-open" href="uploads/empleo.pdf">Ver PDF</a>
        </article>
        """
        rows = parse_archive(html, "https://ayuntamientodemontiel.es/documentos.php")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Convocatorias")
        self.assertEqual(rows[0]["procedimiento"], "Noticias")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-23")
        self.assertEqual(rows[0]["url"], "https://ayuntamientodemontiel.es/uploads/empleo.pdf")
        self.assertIn("empleo", rows[0]["titulo"].lower())

    def test_bandos_preserves_undated_notice_without_inventing_date(self):
        html = """
        <article class="bm-card"><a class="bm-card-link" href="https://www.bandomovil.com/montiel/123/0">
          <div class="bm-date">AVISO</div><h2>Corte de agua en el municipio</h2><p>El servicio se interrumpirá temporalmente.</p>
        </a></article>
        """
        rows = parse_bandos(html)
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["categoria"], None)

    def test_shared_gestiona_reader_follows_more_results_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"

        def row(doc_id, title):
            return (f'<tr><td class="class_name">{title}</td>'
                    f'<td class="class_folderCode">EXP-1</td>'
                    f'<td><a href="/preview-document/{doc_id}">PDF</a></td></tr>')

        first = ("<table>" + row(first_id, "Corte de agua") + "</table>"
                 '<a class="more_results" onclick="wicketAjaxGet(\'/next\', null);">Mostrar más</a>')
        second = "<table>" + row(second_id, "Convocatoria de empleo") + "</table>"
        pages = {"https://example.sedelectronica.es/board/": first,
                 "https://example.sedelectronica.es/next": second}
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board("https://example.sedelectronica.es/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, list(pages))
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Corte de agua", "Convocatoria de empleo"})


if __name__ == "__main__":
    unittest.main()
