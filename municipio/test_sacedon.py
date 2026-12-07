from __future__ import annotations

import unittest

from municipio.adapters.sacedon import _fetch_archive, parse_archive_page


def _page(number: int, next_page: int | None, notice: str, title: str, published: str) -> str:
    pagination = ""
    if next_page:
        pagination = f'<nav class="pagination"><a class="next" href="/tablon-de-anuncios/page/{next_page}/">Siguiente</a></nav>'
    return f'''<html><body><section class="tablon"><ul>
      <li class="tablon__anuncio"><h3 class="tablon__titulo"><a href="/tablon/{notice}/">{title}</a></h3>
      <p>Anuncio histórico Publicado el {published}</p><p class="tablon__documento"><a href="/descargas/tablon/1/documento.pdf">Documento PDF</a></p></li>
      </ul></section>{pagination}</body></html>'''


class _Response:
    def __init__(self, url: str, text: str):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url.endswith("/page/2/"):
            return _Response(url, _page(2, None, "bases-empleo", "Bases plaza administrativa", "7 de enero de 2025"))
        return _Response(url, _page(1, 2, "aviso-corte", "Corte de suministro eléctrico", "3 de marzo de 2026"))


class SacedonArchiveTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_and_absolute_attachment(self):
        rows, links = parse_archive_page(_page(1, 2, "aviso-corte", "Corte de suministro eléctrico", "3 de marzo de 2026"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Corte de suministro eléctrico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-03")
        self.assertEqual(rows[0]["url_documento"], "https://sacedon.es/descargas/tablon/1/documento.pdf")
        self.assertEqual(links, ["https://sacedon.es/tablon-de-anuncios/page/2/"])

    def test_archive_walks_multiple_pages_and_keeps_both_notices(self):
        session = _Session()
        rows, pages, truncated = _fetch_archive(session)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual({row["fecha_publicacion"] for row in rows}, {"2026-03-03", "2025-01-07"})
        self.assertEqual(len(session.calls), 2)


if __name__ == "__main__":
    unittest.main()
