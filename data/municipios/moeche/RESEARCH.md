# Moeche — INE 15049

Verificado en vivo el 2026-12-06. El ayuntamiento es de A Coruña, Galicia.

## Tablón y cobertura de anuncios

Fuente oficial: <https://moeche.sedelectronica.gal/board>. La sede enlaza
“Taboleiro de anuncios” desde su inicio (<https://moeche.sedelectronica.gal/info.0>).
Aunque el host termina en `sedelectronica.gal`, la página declara esPublico
Gestiona y usa el mismo tablón Wicket con botón “Máis”; por eso el manifest
configura su URL explícita y anuncios_runner usa `municipio.gestiona_board`.
No se filtran categorías ni temas.

Captura real con `municipio.anuncios_runner.update` y `manifest._output_dir =
evidence/`: **17 avisos**, completos, sin errores ni truncamiento. Se visitó la
página inicial y se hizo **1 petición de paginación** (2 páginas del listado).
Las categorías originales presentes fueron `Anuncios`, `Axudas e Subvencións`
y `Emprego Público`; la captura incluye avisos no urbanísticos, como anuncios
fiscales, anexos de eventos y resoluciones de empleo. Los campos expuestos en
la tabla incluyen título, expediente, procedimiento, categoría, descripción,
fecha de publicación y enlace de vista previa del documento. Los 17 avisos
tenían fecha de publicación documentada entre **2025-12-09 y 2026-11-30**;
no se encontró fecha de fin en las filas. Los IDs se derivan de la sede y del
UUID del documento, y las filas nuevas permanecen `pendiente` de clasificación.

La tabla ofrece búsqueda por descripción y paginación “Máis”, pero no expone
un selector de archivo ni un listado histórico separado. La captura cubre todas
las filas públicas que la sede ofrece actualmente en ese tablón. No se encontró
otra réplica oficial dedicada del tablón en la Diputación; el directorio
provincial únicamente enlaza a esta sede:
<https://entidadeslocais.dacoruna.gal/sxc/es>.

Enlaces relacionados, no incorporados como tablones adicionales: el Concello
mantiene noticias y su archivo editorial en
<https://moeche.gal/moeche-ao-dia/novas-concello/>; la página de Andaina presenta
una colección de boletines informativos municipales en
<https://moeche.gal/moeche-ao-dia/andaina/>. El perfil del contratante explica
que las licitaciones actuales están en la Plataforma de Contratación del Sector
Público y los expedientes anteriores a agosto de 2018 en la Plataforma de
Contratos de Galicia (<https://moeche.gal/perfil-do-contratante/>). Son feeds
independientes, no archivos del tablón municipal. El BOP general de A Coruña
también queda fuera del alcance.

## Planeamiento

SIOTUGA publica una fila oficial para Moeche (15049): **Normas subsidiarias de
planeamiento**, fecha de aprobación **1996-10-24**, estado “Planeamiento general
no adaptado a la LOUG”:
<https://siotuga.xunta.gal/siotuga/urb?lang=es_ES>. El ayuntamiento enlaza
documentación del PXOM/planeamiento en <https://moeche.gal/pxom/>. El adapter
conserva el único instrumento del inventario y su fecha explícita; no crea
actuaciones o coordenadas. No se verificó geometría enlazable a expedientes
individuales, por lo que `publication_ready` queda en `false`. Las licencias
concedidas no tienen un registro público fiable verificado y permanecen
desactivadas.

## Evidencia y validación

Evidencia local en `evidence/`: HTML del tablón inicial y SIOTUGA,
`anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl`. El estado del
tablón registra `complete: true`, 17 filas y 1 clic/petición de paginación.
Pruebas deterministas ejecutadas con
`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_moeche -v`: **2 pruebas correctas**, incluida una
captura simulada de dos páginas que conserva un aviso de empleo no urbanístico.

`licencias.enabled: false`, `schedule.enabled: false` y
`geocode.jitter_missing: false`. Las fechas y enlaces ausentes en las fuentes
no se infieren.
