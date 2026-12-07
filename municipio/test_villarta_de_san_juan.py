from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.villarta_de_san_juan import (
    ARCHIVE_URL,
    VillartaDeSanJuanAyuntamientoAdapter,
    parse_archive_page,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Padrón Municipal</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">{description}</td>
    <td class="class_dateFrom">02/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_pages(self):
        board = "https://villartadesanjuan.sedelectronica.es/board/"
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111",
                             "ANUNCIO DE BAJA EN EL PADRÓN", "Notificación de baja de oficio.")
            + '</table><div id="pager"><a class="more_results" '
              'onclick="wicketAjaxGet(\'/board/page2\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA[' +
            '<table>' + _row("22222222-2222-4222-8222-222222222222",
                             "BASES BOLSA MONITORES", "Selección de personal") +
            '</table>]]></component></ajax-response>'
        )
        responses = iter((first, second))
        result = read_board(board, fetch=lambda request: next(responses), sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        padrón = next(row for row in result.anuncios if "PADRÓN" in row["titulo"])
        self.assertEqual(padrón["categoria"], "Anuncios")
        self.assertEqual(padrón["descripcion"], "Notificación de baja de oficio.")
        self.assertEqual(padrón["fecha_publicacion"], "2026-12-02")


class MunicipalArchiveTests(unittest.TestCase):
    def test_archive_parser_keeps_notice_metadata_and_pagination(self):
        html = '''<div class="item">
          <h2 class="item-title"><a href="/articulo/aviso-alcaldia">Aviso de Alcaldía</a></h2>
          <dd class="published">02 Diciembre 2026</dd>
          <p>Información municipal publicada en el tablón.</p>
          <a href="/documentos/aviso.pdf">Descargar</a>
          </div><a href="/tablon-anuncios?start=5">Siguiente</a>'''
        rows, links = parse_archive_page(html, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso de Alcaldía")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["descripcion"], "Información municipal publicada en el tablón.")
        self.assertTrue(rows[0]["adjuntos"])
        self.assertEqual(links, ["https://villartadesanjuan.es/tablon-anuncios?start=5"])

    def test_reader_unions_board_and_all_reachable_archive_pages(self):
        adapter = VillartaDeSanJuanAyuntamientoAdapter("villarta-de-san-juan")
        page1 = '''<article><h2><a href="/aviso/uno">Aviso uno</a></h2>
          <time class="published">01 Diciembre 2026</time></article>
          <a href="/tablon-anuncios?start=5">Siguiente</a>'''
        page2 = '''<article><h2><a href="/aviso/dos">Aviso dos</a></h2>
          <time class="published">02 Diciembre 2026</time></article>'''
        with patch("municipio.adapters.villarta_de_san_juan.read_board") as reader, patch(
            "municipio.adapters.villarta_de_san_juan._fetch", side_effect=[page1, page2]
        ) as fetch:
            from municipio.gestiona_board import BoardResult
            reader.return_value = BoardResult("https://villartadesanjuan.sedelectronica.es/board/", [
                {"id": "gestiona-one", "titulo": "Documento de cartelera"}
            ], 1, False)
            result = adapter.read_anuncios("https://villartadesanjuan.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(fetch.call_count, 2)
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
