# Investigación de Velilla del Río Carrión

## Cobertura de anuncios

El tablón oficial de la sede es Gestiona: <https://velilladelriocarrion.sedelectronica.es/board/>. La lectura anónima del 6 de diciembre de 2026 terminó sin errores ni truncamiento y devolvió **2 avisos**:

| Fecha de publicación | Título | Categoría publicada | Procedimiento | Expediente |
| --- | --- | --- | --- | --- |
| 2026-12-03 | ACTA DEL PLENO 2026-0008 [Acta] | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/10 |
| 2026-04-09 | EDICTO AYTO VELILLA DEL RIO CARRION_firmado | Anuncios | Corporación y Cargos Públicos | 71/2026 |

La página municipal de Urbanismo describe su propio tablón de desarrollo urbanístico y expone estas listas. Se visitaron todas; “No hay contenido de este tipo” confirmó los vacíos de las tres primeras:

| Lista oficial | Resultado observado |
| --- | --- |
| <https://velilladelriocarrion.es/ayuntamiento/urbanismo/?g=10&st=0> Documentación informativa | 0 |
| <https://velilladelriocarrion.es/ayuntamiento/urbanismo/?g=10&st=1> Planeamiento en tramitación / información pública | 0 |
| <https://velilladelriocarrion.es/ayuntamiento/urbanismo/?g=10&st=2> Cerrado (archivo) | 0 |
| <https://velilladelriocarrion.es/ayuntamiento/urbanismo/?g=20> Licencias y otros actos de intervención en el uso del suelo | 1 |

El registro de la última lista es “Reconstrucción de refugio Espigüete en Cardaño de Arriba (Palencia)”; la ficha no documenta fecha de publicación. Su página enlazada ofrece el expediente completo y “Anuncio.Informacion.Publica.II”; se conservaron ambos vínculos y el PDF del anuncio: <https://velilladelriocarrion.es/files/2017/04/Anuncio.Informacion.Publica.II_.pdf>. El documento firmado lleva fecha 2017-04-28 y cita acuerdo de 2017-03-24; no acredita la fecha de publicación del anuncio correctivo. También indica que el primer periodo de exposición fue 2017-02-08 a 2017-03-07 y que se ordenó un nuevo plazo tras corregir un error. La lectura visitó también la página del registro y la página del anuncio. Los metadatos de categoría proceden del encabezado original de la lista; no se mostró procedimiento en esa ficha.

En total, la captura local visitó el tablón Gestiona, las cuatro listas municipales, la página del único registro y la página de su anuncio adjunto. Guardó **3 registros**, todos pendientes de clasificación, con `complete: true`.

## Planeamiento

La página municipal enlaza el archivo oficial de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León (PLAU), específico para el código INE 34199: <https://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=3419910006901%20>. Es un feed de planeamiento verificable y separado del tablón de anuncios, por lo que `proyectos.enabled` permanece activado.

El archivo mostró 17 documentos, en dos páginas (15 y 2). El adaptador siguió el enlace de página siguiente y reunió **17 registros** sin duplicados. Hay fechas explícitas de publicación y de acuerdo; la publicación abarca 1999-03-11 a 2025-04-15. Cada registro conserva título, códigos de libro e instrumento, URL del archivo y fecha disponible. No se asignaron coordenadas: el archivo no vincula geometría al registro. `publication_ready` se deja en `false`.

## Fuentes relacionadas y límites

- La web municipal enlaza su [Perfil del contratante](https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=6bXbZiGo6rs%3D). Es un servicio de contratación separado, no una lista del tablón municipal.
- El [Boletín Oficial de la Provincia de Palencia](https://www.diputaciondepalencia.es/servicios/boletin-oficial-provincia) es un boletín provincial general; no se mezcló con la captura municipal.
- La búsqueda del sitio oficial confirmó el vínculo a la sede Gestiona y a las listas anteriores. No se encontró un archivo histórico adicional del tablón Gestiona; su lectura representa los avisos vigentes que expone la sede.
- Licencias y horarios permanecen desactivados. La lista municipal de actos urbanísticos se captura como anuncio, pero no es un registro fiable y completo de licencias concedidas.
