# Villahermosa (13089): fuentes y cobertura

Captura comprobada el **2026-12-06** con acceso público de solo lectura. El resultado de anuncios y su estado se guardan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` durante esta ejecución local.

## Anuncios

El manifest dirige la captura al tablón oficial de Gestiona en [villahermosa.sedelectronica.es/board](https://villahermosa.sedelectronica.es/board/). El adaptador llama al lector compartido `municipio.gestiona_board.read_board`; el tablón respondió públicamente y se leyó una página sin pulsaciones de «Mostrar más». Había **2 anuncios**:

| Título | Publicación | Expediente | Procedimiento | Categoría |
|---|---|---:|---|---|
| BAREMACION MONITOR PUNTO PID | 2026-12-02 | 639/2026 | Selecciones de Personal y Provisiones de Puestos | Anuncios |
| Anuncio en sede electrónica de licitación explotación bar Centro Social Polivalente | 2026-11-20 | 319/2026 | Contrataciones Patrimoniales | Anuncios |

También se recorre el archivo completo de la categoría oficial [Tablón Informativo](https://www.villahermosa.es/category/tablon-informativo/) del sitio municipal. Se consultó la API pública de WordPress (categoría 15, paginación informada por `X-WP-TotalPages`): **1 página, 7 publicaciones**, todas con fecha, categorías editoriales originales, contenido y enlaces de adjuntos disponibles. Las fechas abarcan 2020-07-05 a 2020-11-21. Incluye avisos de empleo, formación y actividades; no se filtra por tema.

El municipio mantiene además el archivo público [Villahermosa Informa de Bandomóvil](https://www.bandomovil.com/web_widget.php?municipio=villahermosa&pag=1), con paginación expuesta. Se siguieron sus **56 páginas** y se capturaron **1.388 publicaciones** sin filtrar por categoría; todas muestran fecha de publicación y un campo de categoría (algunas categorías están vacías). Las fechas abarcan 2020-04-03 a 2026-12-03. Las tarjetas conservan texto, categoría y URL permanente; se conservaron **1.263 enlaces de imagen o archivo** expuestos en las tarjetas. Los IDs utilizan el identificador de publicación de Bandomóvil.

La captura de anuncios terminó con **1.397 registros** (2 Gestiona, 7 Tablón Informativo y 1.388 Bandomóvil), sin páginas fallidas ni truncamiento (`complete: true`). Los IDs de Gestiona se derivan de sede y documento; los de WordPress y Bandomóvil usan la identidad estable del documento. Los anuncios nuevos quedan como `pendiente` para clasificación posterior. No se asignaron fechas no acreditadas.

El canal Bandomóvil es un archivo oficial de comunicaciones municipales con categorías variadas; se incluye por ser una publicación municipal expuesta y archivada. El [BOP de Ciudad Real](https://bop.dipucr.es/) y el perfil general de contratación se consideran feeds provinciales o servicios separados, no tablones municipales dedicados, y quedan fuera de esta captura. La sede ofrece el [perfil del contratante](https://villahermosa.sedelectronica.es/); no se integra como feed independiente de anuncios.

## Planeamiento / proyectos

La página municipal [Urbanismo](https://www.villahermosa.es/ayuntamiento/urbanismo/) es un inventario expuesto de documentos urbanísticos municipales. En la lectura verificada mostró cuatro ficheros enlazados, todos publicados en la página con fecha **2020-07-12**:

- Modificaciones puntuales
- Plano – Santa María y Cañamares
- Plano – Clasificación del suelo en el Término Municipal
- Normas Subsidiarias de Ordenación Municipal

Se conserva para cada registro la página de inventario y el enlace de descarga original. El inventario acredita documentación de planeamiento; no aporta geometría ni fechas de aprobación diferenciadas. Por eso `proyectos.enabled` permanece activado con `publication_ready: false`. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` permanecen desactivados.

## Evidencia y límites

Las URL y los metadatos expuestos se conservan en los registros JSONL locales. La ejecución capturó los tres feeds indicados; no se observó un fallo de página. Los archivos municipales generales de ordenanzas (`https://www.villahermosa.es/ayuntamiento/ordenanzas-municipales/`) son repositorios de normativa vigente, no un registro de publicaciones nuevas, por lo que se citan como referencia y no se mezclan en la captura de anuncios. El Bandomóvil y la categoría Tablón Informativo sí se recorren enteros, incluidos los avisos no urbanísticos.
