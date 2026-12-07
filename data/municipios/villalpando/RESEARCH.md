# Villalpando — investigación municipal

## Fuentes oficiales consultadas

- Tablón municipal vigente (Gestiona): https://villalpando.sedelectronica.es/board/
- Sede electrónica: https://villalpando.sedelectronica.es/
- Directorio de Villalpando en la Diputación de Zamora, que enlaza a la sede municipal: https://www.diputaciondezamora.es/opencms/provincia/nuestros-ayuntamientos/detalle-municipio/Villalpando/
- Web municipal: https://ayuntamientodevillalpando.es/
- El menú de la sede enlaza el perfil de contratante a la Plataforma de Contratación del Sector Público. Es una fuente de contratación separada y queda fuera de esta captura: https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=Pj1pa9CYWtY%3D

El tablón `/board/` es el listado oficial municipal aplicable y el lector Gestiona compartido lo recorre hasta que no presenta más resultados. La portada de la sede también expone «Tablón de anuncios», pero enlaza al mismo listado. No se encontró un archivo histórico oficial distinto que ofrezca anuncios retirados; el tablón consultado muestra los anuncios publicados que siguen expuestos. El BOP general de Zamora y la Plataforma de Contratación del Sector Público son fuentes ajenas al tablón municipal y no se incorporan.

## Captura y cobertura

Captura local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, obtenida el **2026-12-06** mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

- Páginas/listados consultados: tablón Gestiona `/board/`, primera página; no expuso botón «Mostrar más» ni paginación adicional.
- Anuncios recuperados: **4**, todos con ID de documento Gestiona estable y URL oficial de vista previa.
- Estado: `complete: true`, `truncated: false`, cero clics de paginación y cero fallos.
- Metadatos de los cuatro: título, descripción, expediente, procedimiento, categoría original (`Anuncios`) y fecha de publicación. La fecha de fin no está informada por el listado.
- Fechas de publicación expresas: **2026-10-19**, **2026-11-04** (dos registros) y **2026-11-20**.
- La captura incluye materias diversas: padrón fiscal, planeamiento, modificación normativa y anuncio sobre parcelas de un coto de caza. No hay filtros por categoría, palabras o fecha; todo registro nuevo queda con `clase: pendiente`.
- El número describe el tablón vigente observado en esa ejecución; no demuestra la cobertura de anuncios históricos ya retirados.

No se verificó un feed municipal fiable y separado de planeamiento: la web municipal consultada es principalmente institucional y la sede concentra sus publicaciones generales en el tablón. Por ello `proyectos.enabled: false`. El tablón sí captura cualquier publicación urbanística que esté expuesta en él. `licencias.enabled: false` y `schedule.enabled: false` reflejan que no se verificó un registro público independiente ni un calendario oficial adecuado. No se crean geometrías ni coordenadas.

## Validación

Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villalpando` — **2 tests aprobados**, incluidos un anuncio no urbanístico y el recorrido de más de una página simulado del lector Gestiona compartido.
