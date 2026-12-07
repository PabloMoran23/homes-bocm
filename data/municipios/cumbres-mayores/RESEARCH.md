# Cumbres Mayores — INE 21029

Verificación en vivo: 2026-12-06. Fuente primaria: tablón oficial eSpublico
Gestiona. La captura usa `municipio.gestiona_board.read_board` sin filtros por
tema, categoría o fecha.

## Fuentes y cobertura

- Tablón municipal oficial: https://cumbresmayores.sedelectronica.es/board/
  HTTP 200; la respuesta se reconoce como tablón Gestiona y usa el botón AJAX
  «Mostrar más». El lector compartido sigue sus páginas con la cookie de sesión.
- Inicio de sede: https://cumbresmayores.sedelectronica.es/info.0 . La página
  de búsqueda redirigió en bucle al consultarla directamente; el tablón enlazado
  sí es accesible y es la URL fijada en el manifest.
- Página municipal de publicaciones oficiales:
  https://www.cumbresmayores.es/es/ayuntamiento/publicaciones-oficiales/ .
  HTTP 200; incluye un buscador de publicaciones y un selector con categorías
  (bandos, edictos, normativas, empleo, ordenanzas, contratación, plenos,
  presupuestos, tablón, trámites y urbanismo), pero la vista sin filtro no
  expone filas/documentos. Las rutas de categoría visibles en el selector
  responden HTTP 404. Por eso no se atribuyen al buscador resultados que no
  devuelve ni se mezclan noticias generales con anuncios. Esta búsqueda no es
  una fuente pública de registros verificable en la respuesta revisada.
- No se identificó un espejo provincial dedicado del tablón. El BOP de Huelva
  general y el perfil de contratación como servicio separado no se incorporan
  a la captura municipal; se pueden consultar desde los enlaces municipales.

El tablón vigente es multipágina: el HTML inicial contiene un botón `more_results`
con petición Wicket AJAX. Se dejan activas todas las páginas accesibles mediante
el lector compartido (límite de 60 clics). El lector marca la captura incompleta
si llega a ese límite o detecta una página siguiente. No hay filtros aplicados.

## Resultado de captura en vivo

Ejecución el 2026-12-06 mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` fijado en `evidence/`: **28 anuncios**, tres páginas del
listado (HTML inicial + 2 respuestas AJAX), 2 clics, `truncated: false` y
`complete: true`. Los 28 registros tienen título, URL oficial de vista previa,
UUID de documento, expediente, procedimiento y categoría originales, descripción
y fecha de publicación documentada. No se expuso fecha de fin. Fechas ISO
publicadas: 2025-02-18 a 2026-12-02 (22 valores distintos). Categorías: Anuncios
(21), Empleo Público (3), Ayudas y Subvenciones (2), Órganos de gobierno (1) y
Bandos (1). Los 28 avisos permanecen `clase: pendiente` para clasificación
posterior.

La captura completa es la del tablón electrónico vigente. La página municipal de
publicaciones oficiales se conserva como enlace útil, pero su búsqueda no mostró
registros en la vista sin filtro ni con consulta de comprobación, y las rutas de
categoría no resuelven (HTTP 404). No se afirma que sus categorías archivadas
estén cubiertas por el resultado del tablón; si el Ayuntamiento reactiva o expone
esas listas con registros, deberán añadirse como fuente municipal adicional.

## Planeamiento y otras fuentes

El Ayuntamiento informó el 2025-05-05 que trabajaba en la tramitación de un Plan
Básico de Ordenación Urbana (antiguo PGOU):
https://www.cumbresmayores.es/es/ayuntamiento/sala-de-prensa/noticia-en-detalle/.detalle/Reunion-con-el-jefe-de-Servicio-de-Urbanismo-de-la-Delegacion-Provincial-de-Fomento-de-la-Junta-de-Andalucia/ .
Esa noticia no constituye un feed de expedientes, ni prueba aprobación o
geometría; por ello `proyectos.enabled: false`. Licencias no tiene un registro
público verificado. La página de indicadores de transparencia dice que hay
información sobre PGOU, pero no enlaza desde la vista examinada un inventario
actual de expedientes: https://www.cumbresmayores.es/es/gobierno-abierto/portal-transparencia.DPH/indicadores-de-transparencia/ .

## Captura y validación

La captura real se ejecuta con `municipio.anuncios_runner.update` y su salida
se dirige al directorio local `evidence/`. La salida de esa ejecución conserva
el número de avisos y páginas/clics en `anuncios_state.json`; los avisos
individuales guardan los campos explícitos disponibles en el tablón. Las fechas
se dejan nulas cuando no se publican en el HTML leído. La prueba determinista
`python -m unittest municipio.test_cumbres_mayores` cubre un aviso de empleo
(fuera de urbanismo) y una lectura con más de una página.

Sin coordenadas inventadas. `schedule.enabled: false`, `licencias.enabled:
false` y `geocode.jitter_missing: false`.
