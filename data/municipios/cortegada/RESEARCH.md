# Cortegada — INE 32027

Verificado el 2026-12-07 mediante lectura pública de la sede electrónica y de
la web municipal oficial.

## Tablón municipal

Fuente primaria: [Taboleiro de anuncios da sede electrónica](https://cortegada.sedelectronica.es/board/).
Es un tablón municipal Gestiona (esPublico). El manifest activa `anuncios` y
configura su URL oficial; la descarga la realiza `municipio.gestiona_board`,
que recorre la paginación «Mostrar máis» y conserva los avisos sin filtrar por
tema, categoría ni antigüedad. La páxina inicial de la sede enlaza este mismo
tablón y muestra una selección reciente; no es una lista adicional que sustituya
al tablón. La web municipal [cortegada.es](https://www.cortegada.es/) también
publica noticias, pero no se verificó allí otro archivo completo de edictos.

Captura local solicitada, ejecutada con `municipio.anuncios_runner.update` y
`manifest._output_dir = evidence/`: **26 avisos**, **2 páginas consultadas**
(página inicial y una llamada «Mostrar máis»), **1 clic**, `complete: true`,
`truncated: false`. El lector alcanzó el final indicado por la sede. La
captura incluye empleo público, modificaciones presupuestarias, servicios
sociales, contratación patrimonial, delegaciones, ordenanzas y otras materias;
se conserva la categoría original (`Anuncios`, `Orzamento` y
`Ordenanzas e regulamentos`) y el procedimiento original cuando el tablón los
expone. No se hallaron páginas fallidas ni límites alcanzados.

Todas las 26 filas incluyen fecha de publicación documentada, expediente,
descripción, categoría, procedimiento y UUID del documento. Fechas publicadas:
2012-03-09 a 2026-12-01; ninguna fila expone fecha de fin. Los enlaces de
documento registrados son URLs absolutas `https://cortegada.sedelectronica.es/preview-document/<UUID>`;
estas páginas oficiales muestran el PDF y ofrecen su descarga. El PDF se carga
con una URL temporal del visor, por lo que se conserva el enlace estable a su
página de documento. No se construyen fechas ni documentos adicionales. La salida de evidencia está
en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El BOP general de Ourense queda fuera del alcance: no es un tablón municipal ni
un archivo dedicado únicamente a Cortegada. La sede ya publica los anuncios
municipales accesibles desde su propio tablón, incluidos aquellos cuyo título
indica publicación en BOP. No se encontró una réplica oficial dedicada a
Cortegada alojada en la Diputación.

## Proyectos, licencias y otros datos

La web municipal publica la documentación del [PXOM vigente](https://www.cortegada.es/urbanismo_pxom.html),
aprobado definitivamente en 2012. También informa del departamento de
[urbanismo](https://www.cortegada.es/urbanismo.html), pero no ofrece un
inventario verificable, actualizado y paginado de nuevos expedientes de
planeamiento. Por eso `proyectos.enabled: false`: la documentación estática del
plan no se presenta como un feed de proyectos. `licencias.enabled: false`
porque no se verificó una lista pública fiable de licencias concedidas.
`schedule.enabled: false`; no se configuró geometría ni se inventaron
coordenadas (`geocode.jitter_missing: false`).

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cortegada`
ejecuta 2 pruebas correctas: parsing de un anuncio de empleo ajeno a urbanismo,
con sus metadatos originales, y lectura determinista de avisos en dos páginas.
La captura real finalizó correctamente con 26 filas y estado completo.
