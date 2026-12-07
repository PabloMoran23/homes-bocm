from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.pepino import PepinoAyuntamientoAdapter


PAGE_1 = """
<div class="wp-block-kubio-column__inner">
  <a class="wp-block-kubio-post-title__link" href="https://ayto-pepino.com/aviso-obras/">
    <h5>Aviso de corte de agua</h5>
  </a>
  <p class="wp-block-kubio-post-excerpt">Interrupción temporal del suministro.</p>
  <div class="wp-block-kubio-post-meta"><a href="https://ayto-pepino.com/2026/12/01/">1 Dic</a></div>
</div>
<a class="next" href="https://ayto-pepino.com/category/tablon/page/2/">Next</a>
"""
PAGE_2 = """
<div class="wp-block-kubio-column__inner">
  <a class="wp-block-kubio-post-title__link" href="https://ayto-pepino.com/ordenanza/">
    <h5>Aprobación inicial de ordenanza</h5>
  </a>
</div>
"""
DETAIL = '<div class="entry-content"><p>Texto oficial del aviso.</p></div>'


class _Response:
    def __init__(self, url: str, text: str):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.headers = {}
        self.urls: list[str] = []

    def get(self, url: str, timeout: float):
        self.urls.append(url)
        if url.endswith("/category/tablon/"):
            return _Response(url, PAGE_1)
        if url.endswith("/category/tablon/page/2/"):
            return _Response(url, PAGE_2)
        if url.endswith("/category/convocatorias/"):
            return _Response(url, "<html><title>Convocatorias</title></html>")
        if url in {"https://ayto-pepino.com/aviso-obras/", "https://ayto-pepino.com/ordenanza/"}:
            return _Response(url, DETAIL)
        raise AssertionError(f"Unexpected URL: {url}")


class PepinoPaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        session = _Session()
        adapter = PepinoAyuntamientoAdapter("pepino", {"request_delay_s": 0})
        with patch("municipio.adapters.pepino.requests.Session", return_value=session):
            result = adapter.read_anuncios("https://ayto-pepino.com/category/tablon/")

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # two tablon pages and one convocatorias page
        self.assertIn("https://ayto-pepino.com/category/tablon/page/2/", session.urls)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Aviso de corte de agua", "Aprobación inicial de ordenanza"
        })
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertTrue(any(row["titulo"] == "Aviso de corte de agua" for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
