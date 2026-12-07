from __future__ import annotations

import json
import unittest
from email.message import Message

from municipio.adapters.esparragalejo import (
    _Page,
    parse_sede_board,
    parse_wp_posts,
    read_wp_archive,
)


def post(post_id: int, title: str, link: str, published: str) -> dict:
    return {
        "id": post_id,
        "status": "publish",
        "title": {"rendered": title},
        "link": link,
        "date": published,
        "_links": {"wp:attachment": [{"href": f"https://esparragalejo.es/wp-json/wp/v2/media?parent={post_id}"}]},
    }


class EsparragalejoParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        rows = parse_wp_posts([
            post(90, "CAMPAÑA MATANZAS DOMICILIARIAS 2026/2027", "https://esparragalejo.es/anuncios/campana/", "2026-11-17T10:48:00")
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CAMPAÑA MATANZAS DOMICILIARIAS 2026/2027")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-17")
        self.assertEqual(rows[0]["id"], "esparragalejo-wp-90")
        self.assertTrue(rows[0]["adjuntos_url"].startswith("https://"))

    def test_all_advertised_archive_pages_are_visited(self) -> None:
        pages = {
            1: ([post(1, "BASES CONCURSO NAVIDEÑO", "https://esparragalejo.es/anuncios/bases/", "2026-12-01T10:00:00")], 2),
            2: ([post(2, "CAMPAÑA MATANZAS DOMICILIARIAS", "https://esparragalejo.es/anuncios/matanzas/", "2026-11-17T10:00:00")], 2),
        }
        visited: list[int] = []

        def fetch_page(page: int) -> _Page:
            visited.append(page)
            payload, total = pages[page]
            headers = Message()
            headers["X-WP-TotalPages"] = str(total)
            return _Page(json.dumps(payload).encode(), headers)

        rows, clicks, truncated = read_wp_archive(fetch_page)
        self.assertEqual(visited, [1, 2])
        self.assertEqual(clicks, 2)
        self.assertFalse(truncated)
        self.assertEqual({row["id"] for row in rows}, {"esparragalejo-wp-1", "esparragalejo-wp-2"})

    def test_sede_documents_keep_procedure_dates_and_official_links(self) -> None:
        rows = parse_sede_board({
            "listaExpedientes": [{
                "idExp": "19", "anno": "2026", "codigo": "4", "nombre": "ANUNCIO DE ORDENANZA",
                "fechaPublicacion": "01/12/2026", "fechaCreacion": "30/11/2026", "tipoDes": "Expedientes varios",
                "estadoDes": "En exposición",
            }],
            "listaDocumentos": [{
                "docId": "117", "docNom": "ANUNCIO DE ORDENANZA.pdf", "docFpu": "01/12/2026 13:10:26",
                "docUrl": "/portal/verificarDocumentos.do?codigo=ABC", "docCve": "ABC",
            }],
        })
        self.assertEqual(len(rows), 2)
        expediente, document = rows
        self.assertEqual(expediente["expediente"], "2026/4")
        self.assertEqual(expediente["procedimiento"], "Expedientes varios")
        self.assertEqual(expediente["fecha_publicacion"], "2026-12-01")
        self.assertEqual(document["fecha_publicacion"], "2026-12-01")
        self.assertEqual(document["url"], "https://sede.esparragalejo.es/portal/verificarDocumentos.do?codigo=ABC")


if __name__ == "__main__":
    unittest.main()
