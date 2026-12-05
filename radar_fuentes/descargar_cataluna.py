"""Descarga los tres ficheros de la carga inicial de Cataluña (`cargar --local`).

  python3 -m radar_fuentes.descargar_cataluna --desde 2023-01-01 --dir /tmp/cat
  python3 -m radar_fuentes.cargar --fuente cataluna --inicial --seco --volcar /tmp/cat_nuevas.json \\
      --local /tmp/cat/recientes.csv /tmp/cat/historial.csv /tmp/cat/cee.csv

Hay que volver a descargarlos cada vez que cambien SEL_CED o SEL_CEE: sin
numero_cedula ninguna solicitud es conjunta, y sin los certificados de
compraventa y alquiler no hay indicios de edificio existente. `Local` se niega a
cargar ficheros sin esas columnas.

  recientes.csv  cédulas solicitadas desde --desde (SEL_CED)
  historial.csv  cédulas anteriores (columnas mínimas para el historial por vivienda)
  cee.csv        todos los certificados energéticos (sin filtrar por motivo)
Son unos 3,6 M de cédulas y ~1 M de certificados: tarda y ocupa varios cientos de MB.
Alternativa sin ficheros: `cargar --fuente cataluna --inicial` en modo API.
"""
import argparse, csv, os
from datetime import date

from .cataluna import CEDULAS, CEE, SEL_CED, SEL_CEE
from .comun import socrata_csv

SEL_HIST = 'numero_cedula,estat_cedula,referencia_cadastral,data_solicitud,data_resolucio'


def guardar(ruta, filas, campos):
    with open(ruta, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction='ignore')
        w.writeheader()
        w.writerows(filas)
    print(f'  {ruta}: {len(filas)} filas', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--desde', type=date.fromisoformat, default=date(2023, 1, 1))
    ap.add_argument('--dir', required=True)
    a = ap.parse_args()
    os.makedirs(a.dir, exist_ok=True)
    d = a.desde.isoformat()
    guardar(os.path.join(a.dir, 'recientes.csv'), socrata_csv(CEDULAS, SEL_CED, f"data_solicitud >= '{d}'", orden=':id'), SEL_CED.split(','))
    guardar(os.path.join(a.dir, 'historial.csv'), socrata_csv(CEDULAS, SEL_HIST, f"data_solicitud < '{d}'", orden=':id'), SEL_HIST.split(','))
    guardar(os.path.join(a.dir, 'cee.csv'), socrata_csv(CEE, SEL_CEE, 'referencia_cadastral IS NOT NULL', orden=':id'), SEL_CEE.split(','))


if __name__ == '__main__':
    main()
