# Zarza de Granadilla — fuentes y cobertura

Verificación realizada el **2026-12-06** mediante lectura pública de páginas oficiales.

## Tablón municipal

- **Fuente capturada:** [Tablón de anuncios de la sede electrónica municipal](https://zarzadegranadilla.sedelectronica.es/board/), plataforma Gestiona de esPublico. Se configura el lector compartido (`anuncios.enabled: true`) con esta URL oficial.
- **Páginas visitadas en la captura:** una página HTML del tablón; cero peticiones de paginación AJAX. La respuesta expone los 17 registros en una sola página. La cabecera del selector dice «Mostrando: Todos». No se encontró un enlace a otro archivo histórico; el listado incluye ordenanzas de 2010–2012 además de anuncios recientes.
- **Resultado de la captura:** 17 anuncios, `complete: true`, `truncated: false`. Se preservó el resultado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- **Metadatos expuestos en los 17 registros:** identificador documental, título, URL de vista previa del documento, expediente, procedimiento, categoría, descripción y fecha de publicación. Hay fecha de fin en cero registros. Fechas de publicación observadas: 2010-10-01, 2011-04-05, 2012-04-19, 2012-08-24, 2012-09-06, 2012-09-07, 2026-02-12, 2026-03-25 y 2026-11-20. Las categorías de origen son «Anuncios» (7), «Ordenanzas y reglamentos» (9) y «Empleo Público» (1). No se filtraron anuncios por tema.
- Ejemplo no urbanístico comprobado en el listado: «Edicto-doc», expediente «Mis Documentos», procedimiento «Otros», categoría «Anuncios», descripción «Acta de Requerimiento y Tramitación para la Declaración de Herederos Abintestato», publicación 2026-11-20.
- La portada oficial [Inicio de la sede](https://zarzadegranadilla.sedelectronica.es/) y su [página de información](https://zarzadegranadilla.sedelectronica.es/info.0) también enlazan o muestran elementos del mismo tablón; no constituyen una fuente separada.

## Planeamiento urbanístico

- **Fuente oficial:** [Registro Administrativo de Instrumentos de Planeamiento Urbanístico y Ordenación Territorial (SITEX)](https://sitex.juntaex.es/SITEX/ptofiguras/ripu), Junta de Extremadura.
- Se recorrió una página del registro, que contiene 3.270 filas y expone siete registros asignados literalmente a Zarza de Granadilla. El lector de proyectos consulta el registro completo y conserva las siete coincidencias; no descarga datos de otros municipios.
- Instrumentos encontrados: CC/025/2021 (2021-07-27, vigente), CC/023/2022 (2022-05-16, vigente), CC/043/2010 (2010-06-03, vigente), CC/059/2009 (2009-11-13, vigente), CC/009/2008 (2008-03-06, en trámite), CC/001/2007 (2007-01-10, en trámite) y CC/022/2019 (2019-04-30, vigente). Las fechas son de registro, no de publicación; se guardan como `fecha_registro` y no se convierten en fechas de aprobación o publicación. Cada fila conserva su referencia oficial `ptofigura`.
- La ficha de registro permite obtener el estado, referencia y fecha registral. No se verificó geometría asociada en la lista, por lo que las geometrías permanecen vacías. La salida de proyectos se mantiene habilitada, con `publication_ready: false`.

## Límites y fuentes relacionadas

- La consulta cubre el tablón de la sede y el inventario oficial SITEX. La respuesta del tablón mostraba su lista completa y no informó fallos, topes ni páginas pendientes. No se localizó un archivo municipal separado dentro de la sede.
- El [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/bop/) publica también disposiciones y edictos municipales, pero es una gaceta provincial general, no un espejo dedicado exclusivamente al tablón municipal. Se deja como enlace de consulta y no se incorpora al conjunto del tablón.
- El [canal informativo municipal en Bandomóvil](https://www.bandomovil.com/web.php?municipio=zarzadegranadilla) difunde avisos de servicio y noticias; no se identificó como tablón o boletín oficial de anuncios y no se mezcla con la captura. El servicio general de contratación tampoco se incluye como fuente de anuncios municipal.
- No se verificó un registro público fiable de licencias municipales; `licencias.enabled` queda en `false`. El calendario de publicaciones queda desactivado y `geocode.jitter_missing` se mantiene en `false`.
