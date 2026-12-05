"""Fichas del visor de Madrid por figura (urbanización y gestión), sin red.

Fixtures: copias de servpub.madrid.es del 5-dic-2026.
- expUrbanizacion PU.08.518: Las Tablas Oeste (511/2024/30810).
- expGestion UE.19.315: Los Cerros (714/2003/04967).
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

POC_ROOT = Path(__file__).resolve().parents[1]
for p in (POC_ROOT, POC_ROOT / "db"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from sector_geometry import madrid_viso_fetch as vf  # noqa: E402
from sector_geometry.madrid_viso_figura import (  # noqa: E402
    figura_url,
    parse_visor_figura,
    plan_refresco,
    tramitacion_completa,
)
from sector_geometry.madrid_viso_filters import expediente_is_recent  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "visor_figura"
URB = "https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expUrbanizacion.iam?figura=PU.08.518"
GES = "https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expGestion.iam?figura=UE.19.315"


def _fechas(tramites):
    return {(t["fecha"], t["tramite"]) for t in tramites}


class ParserTest(unittest.TestCase):
    def test_urbanizacion_las_tablas_oeste(self) -> None:
        r = parse_visor_figura((FIX / "expUrbanizacion_PU.08.518.html").read_bytes(), URB)
        self.assertFalse(r["sinDatosVisor"])
        self.assertEqual(r["presupuestoEur"], 106698553.0)
        self.assertEqual(r["plazoMeses"], 60)
        f = _fechas(r["tramitacion"])
        self.assertIn(("12/03/2026", "Proyecto de urbanización: Aprobación Definitiva"), f)
        self.assertIn(("27/03/2025", "Proyecto de urbanización: Aprobación Inicial"), f)
        self.assertIn(("15/04/2026", "Obras de urbanización: Acta de Replanteo"), f)
        self.assertIn("Etapa1: 24 meses", r["observaciones"])
        self.assertTrue(all(t["visorUrl"] == URB for t in r["tramitacion"]))

    def test_gestion_los_cerros(self) -> None:
        r = parse_visor_figura((FIX / "expGestion_UE.19.315.html").read_bytes(), GES)
        por_fecha = {t["fecha"]: t for t in r["tramitacion"]}
        self.assertEqual(por_fecha["22/01/2026"]["tramite"], "Proyecto de reparcelación: Aprobación Proyecto")
        self.assertEqual(por_fecha["22/01/2026"]["organo"], "Junta de Gobierno")
        self.assertEqual(por_fecha["22/01/2026"]["expediente"], "511/2024/28742")
        # Acuerdos citados en observaciones con su BOCM.
        self.assertIn("12 de febrero de 2026", por_fecha["24/02/2026"]["tramite"])
        self.assertIn("03/09/2026", por_fecha["16/09/2026"]["tramite"])
        self.assertEqual(por_fecha["16/09/2026"]["organo"], "Boletín Oficial CM")
        # No confunde cabeceras ni títulos con trámites.
        self.assertFalse(any(t["tramite"].lower().startswith("fecha") for t in r["tramitacion"]))


class UrlTest(unittest.TestCase):
    def test_figura_url(self) -> None:
        self.assertEqual(
            figura_url("https://www-s.madrid.es/VSURB_WBVISOR/seguimiento/expUrbanizacion.iam?figura=PU.08.518"), URB
        )
        self.assertEqual(figura_url(GES), GES)
        # La de planeamiento por figura repite la ficha exp=: no se pide.
        self.assertIsNone(figura_url("https://www-s.madrid.es/VSURB_WBVISOR/seguimiento/expPlaneamiento.iam?figura=PP.19.205"))
        self.assertIsNone(figura_url("https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expGestion.iam?exp=1%2F2%2F3"))
        self.assertIsNone(figura_url("https://example.test/expGestion.iam?figura=UE.1"))


class RefrescoTest(unittest.TestCase):
    def test_plan_activas_mas_rotacion(self) -> None:
        figuras = {
            "511/2024/30810": [URB],
            "714/2003/04967": [GES],
            "711/1999/00001": ["u-vieja-leida"],
            "711/2001/00002": ["u-nunca"],
        }
        by_g = {"711/1999/00001": {"figuras": {"u-vieja-leida": {"fetchedAt": "2026-11-01T00:00:00+00:00"}}}}
        plan, cuentas = plan_refresco(
            figuras, by_g, activo=lambda g, rec: expediente_is_recent(rec, g, since_year=2024), presupuesto=2
        )
        self.assertEqual(plan[0], ("511/2024/30810", URB))          # activa por número de 2024
        self.assertEqual(cuentas, {"activas": 1, "rotacion": 2, "pendientes": 1})
        # Nunca leídas primero (el expediente más nuevo antes); la leída queda pendiente.
        self.assertEqual([g for g, _ in plan[1:]], ["714/2003/04967", "711/2001/00002"])

    def test_figura_reactiva_un_expediente_antiguo(self) -> None:
        rec = {"tramitacion": [{"fecha": "30/11/2011", "tramite": "Aprobación Definitiva"}]}
        self.assertFalse(expediente_is_recent(rec, "714/2003/04967", since_year=2024))
        rec["figuras"] = {GES: parse_visor_figura((FIX / "expGestion_UE.19.315.html").read_bytes(), GES)}
        self.assertTrue(expediente_is_recent(rec, "714/2003/04967", since_year=2024))

    def test_union_sin_repetir(self) -> None:
        rec = {
            "tramitacion": [{"fecha": "27/03/2025", "tramite": "Aprobación Inicial", "organo": "Junta de Gobierno"}],
            "figuras": {URB: parse_visor_figura((FIX / "expUrbanizacion_PU.08.518.html").read_bytes(), URB)},
        }
        t = tramitacion_completa(rec)
        self.assertEqual([x["fecha"] for x in t].count("27/03/2025"), 1)   # mismo día y trámite: uno
        self.assertEqual(t[-1]["fecha"], "30/07/2026")                      # orden cronológico


class ExtremoAExtremoTest(unittest.TestCase):
    """Índice SIGMA + visor → refresco de figuras → export → filas de proyecto_tramite."""

    def test_tramites_2026_llegan_a_proyecto_tramite_del_mismo_proyecto(self) -> None:
        from ingest import portal_proyecto_row, save_proyecto_hijas
        from municipio import madrid_export as me

        indice = {"expedientes": [
            {"EXP_TX_NUMERO": "511/2024/30810", "Enlace": URB.replace("servpub", "www-s"), "sigma_layer_kind": "urbanizacion"},
            {"EXP_TX_NUMERO": "714/2003/04967", "Enlace": "https://www-s.madrid.es/VSURB_WBVISOR/seguimiento/expPlaneamiento.iam?figura=PP.19.205", "sigma_layer_kind": "tramitados_ad"},
            {"EXP_TX_NUMERO": "714/2003/04967", "Enlace": GES, "sigma_layer_kind": "gestion"},
        ]}
        visor = {"byGrupoExpediente": {
            "511/2024/30810": {"expedienteGrupo": "511/2024/30810", "sinDatosVisor": True, "tramitacion": []},
            "714/2003/04967": {"expedienteGrupo": "714/2003/04967", "tramitacion": [
                {"fecha": "21/05/2009", "tramite": "Aprobación Inicial", "organo": "Junta de Gobierno"},
                {"fecha": "30/11/2011", "tramite": "Aprobación Definitiva", "organo": "Ayuntamiento Pleno"}]},
        }}
        paginas = {URB: (FIX / "expUrbanizacion_PU.08.518.html").read_bytes(),
                   GES: (FIX / "expGestion_UE.19.315.html").read_bytes()}
        pedidas: list[str] = []

        def http_get(url):
            pedidas.append(url)
            return 200, paginas[url]

        with tempfile.TemporaryDirectory() as tmp:
            idx, out = Path(tmp) / "idx.json", Path(tmp) / "visor.json"
            idx.write_text(json.dumps(indice), encoding="utf-8")
            out.write_text(json.dumps(visor), encoding="utf-8")
            with patch.object(vf, "INDEX_PATH", idx), patch.object(vf, "OUT_JSON", out):
                res = vf.run_refresh_figuras(since_year=2024, budget=200, delay_s=0, http_get=http_get)
            bundle = json.loads(out.read_text(encoding="utf-8"))

        # Una petición por ficha de urbanización/gestión; la de planeamiento por figura no se pide.
        self.assertEqual(sorted(pedidas), sorted([URB, GES]))
        self.assertEqual(res["peticiones"], 2)

        filas = []
        for g in ("511/2024/30810", "714/2003/04967"):
            row = {"id": g, "titulo": g, "municipio": "Madrid", "fuente": "sigma", "expediente_grupo": g}
            me._apply_visor(row, bundle["byGrupoExpediente"][g], catalog={}, area=None, viviendas=None)
            mapped = portal_proyecto_row(row, slug="madrid", nombre="Madrid")
            self.assertEqual(mapped["id"], g)               # mismo proyecto, no uno nuevo
            filas.append({"id": mapped["id"], "_hijas": mapped["_hijas"]})
            if g == "511/2024/30810":
                self.assertFalse(row["sin_datos_visor"])
        with patch("ingest.execute_values") as execute:
            save_proyecto_hijas(filas, conn=MagicMock())
        escritas = execute.call_args_list[0].args[2]       # proyecto_tramite
        t = {(r[0], r[2], r[3]) for r in escritas}
        self.assertIn(("511/2024/30810", "12/03/2026", "Proyecto de urbanización: Aprobación Definitiva"), t)
        self.assertIn(("714/2003/04967", "22/01/2026", "Proyecto de reparcelación: Aprobación Proyecto"), t)
        self.assertTrue(any(r[0] == "714/2003/04967" and r[2] == "16/09/2026" for r in escritas))
        self.assertTrue(all(r[5] in (URB, GES, None) for r in escritas))   # visor_url de la ficha


if __name__ == "__main__":
    unittest.main()
