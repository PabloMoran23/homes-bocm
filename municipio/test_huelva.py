import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.huelva import HuelvaAyuntamientoAdapter


LISTING = (
    '<a href="infopublica_ver.action?id=10614" title="Mostrar Modificación puntual PGOU catálogo"></a>'
    '<a href="infopublica_ver.action?id=1" title="Mostrar Selección de personal bolsa de trabajo"></a>'
)
DETAIL = (
    '<td class="Etiqueta">Título</td><td class="Descripcion">Modificación puntual PGOU catálogo</td>'
    '<td class="Etiqueta">Fecha publicación</td><td class="Descripcion">11/09/2026</td>'
)


class HuelvaTests(unittest.TestCase):
    def _adapter(self) -> HuelvaAyuntamientoAdapter:
        adapter = HuelvaAyuntamientoAdapter("huelva", {"request_delay_s": 0})
        return adapter

    def test_todos_skips_term_searches_and_enriches_only_urban(self) -> None:
        adapter = self._adapter()
        calls: list[str] = []

        def fetch(url: str, data: bytes | None = None) -> str:
            calls.append(data.decode("ascii") if data else url)
            if data is None:
                return DETAIL
            if b"edictos=CP" in data:
                return ""
            if b"botonTodos" in data:
                return LISTING
            raise AssertionError(data)

        with patch.object(adapter, "_fetch", side_effect=fetch):
            rows = adapter._collect_tablon()

        self.assertEqual(len(calls), 3)
        self.assertTrue(any("botonTodos" in call and "edictos=OTROS" in call for call in calls))
        self.assertTrue(any("edictos=CP" in call for call in calls))
        self.assertFalse(any("descripcionPublicacion" in call for call in calls))
        self.assertTrue(any("id=10614" in call for call in calls))
        urban = [row for row in rows if row["pub_id"] == "10614"]
        self.assertEqual(urban[0]["fecha"], "2026-09-11")
        self.assertIsNone(next(row["fecha"] for row in rows if row["pub_id"] == "1"))

    def test_sede_timeout_does_not_fan_out_term_searches(self) -> None:
        adapter = self._adapter()
        calls: list[bytes | None] = []

        def fetch(url: str, data: bytes | None = None) -> str:
            calls.append(data)
            if data and b"edictos=OTROS" in data:
                raise TimeoutError("handshake")
            return ""

        with patch.object(adapter, "_fetch", side_effect=fetch):
            rows = adapter._collect_tablon()

        self.assertEqual(rows, [])
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(adapter.search_terms), 14)

    def test_empty_todos_still_searches_terms(self) -> None:
        adapter = self._adapter()
        calls: list[bytes] = []

        def fetch(url: str, data: bytes | None = None) -> str:
            if data is None:
                return DETAIL
            calls.append(data)
            if b"descripcionPublicacion=PGOU" in data:
                return (
                    '<a href="infopublica_ver.action?id=10614" '
                    'title="Mostrar Modificación puntual PGOU catálogo"></a>'
                )
            return ""

        with patch.object(adapter, "_fetch", side_effect=fetch):
            rows = adapter._collect_tablon()

        self.assertGreaterEqual(len(calls), 15)
        self.assertEqual([row["pub_id"] for row in rows if row["pub_id"] == "10614"], ["10614"])

    def test_second_step_reuses_tablon_cache(self) -> None:
        adapter = self._adapter()
        fetches = {"n": 0}

        def fetch(url: str, data: bytes | None = None) -> str:
            fetches["n"] += 1
            if data and b"edictos=OTROS" in data and b"botonTodos" in data:
                return LISTING
            if data is None:
                return DETAIL
            return ""

        with tempfile.TemporaryDirectory() as folder, patch.object(adapter, "_fetch", side_effect=fetch):
            directory = Path(folder)
            first = adapter.backfill_proyectos(directory / "proyectos.jsonl")
            after_first = fetches["n"]
            second = adapter.backfill_licencias(directory / "licencias.jsonl")

        self.assertGreater(first["rows"], 0)
        self.assertGreaterEqual(second["rows"], 4)
        self.assertGreater(after_first, 0)
        self.assertEqual(fetches["n"], after_first)


if __name__ == "__main__":
    unittest.main()
