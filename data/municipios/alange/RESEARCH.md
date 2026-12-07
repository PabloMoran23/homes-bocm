# Alange: fuentes oficiales y cobertura

## Tablón municipal

- Fuente principal verificada: [Tablón Electrónico del Ayuntamiento de Alange](https://sede.alange.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=16&idioma=1).
- Captura automatizada: [réplica oficial dedicada de Diputación de Badajoz](https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=16&idioma=1), misma entidad `ent_id=16`. La réplica expone los mismos datos, secciones y cantidades que la sede municipal y admite acceso HTTPS verificado.
- El HTML del tablón carga el endpoint JSON público `/sede/tablonElectronico.do`. Se recorren todas las secciones y subsecciones anunciadas por el servicio, sin filtros por contenido o fecha, todos los documentos y todos los expedientes visibles, incluidos los documentos asociados a expedientes. La lista se entrega completa y la interfaz la pagina en el navegador; se procesa la lista entera, sin limitarla a la página visual inicial.
- Secciones observadas en la raíz: `1.- Anuncios` (6 documentos), `1.- Ayuntamiento` (6 y 3 expedientes), `2.- Bandos` (4), `2.- Otras Administraciones` (1), `3.- Empleo Público` (176 documentos y 4 expedientes), `4.- Ordenanzas y Reglamentos` (25), `5.- Órganos de Gobierno` (9), `6.- Presupuesto y Urbanismo` (2). El contador de Empleo Público es 198 porque los 176 documentos visibles no incluyen los documentos ligados a los cuatro expedientes; se capturan esos detalles.
- La web municipal enlaza además [Alange Informa / Bandos](https://www.bandomovil.com/alange) desde su página de transparencia. Se recorren todos los avisos visibles (sin filtro) y sus páginas de detalle/adjuntos. En la lectura del 2026-12-06, el feed mostró 25 publicaciones (9 `Empleo`, 16 `Info General`), sin control de archivo ni página siguiente. El lector conserva los 25 y marca el resultado global como parcial porque el canal no expone cómo recuperar avisos anteriores.
- La sede `sede.alange.es` respondió públicamente, pero el certificado TLS no valida en el entorno de captura. Por ello la lectura utiliza la réplica de Diputación, que es oficial, específica para Alange y valida TLS. No se usó acceso autenticado.
- Fuentes útiles de contexto, fuera del tablón: [Bandos municipales](https://alange.es/bandos), [ordenanzas](https://alange.es/ordenanzas), [convocatorias y actas](https://alange.es/convocatorias-y-actas). No se sustituyen los anuncios del tablón por estas páginas, ni se añaden el BOP provincial general o el perfil independiente de contratación.

## Planeamiento

- Feed oficial verificado: [Registro de Instrumentos de Planeamiento (SITEX, Junta de Extremadura)](https://sitex.juntaex.es/SITEX/ptofiguras/ripu). El listado devuelve seis registros de Alange, con cuatro vigentes y dos no vigentes; el output normal conserva las cuatro filas vigentes (PGM base y modificaciones registradas), sin inferir coordenadas ni geometría.
- Referencia pública de la ficha/registro por cada instrumento: `https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=<identificador>`.
- [Página municipal del Plan General](https://alange.es/plan-general-municipal) y la consulta de planeamiento SITEX son enlaces de contexto. La fuente estructurada usada para el inventario es el registro RPIU. Licencias y agenda se mantienen desactivadas.

## Captura de evidencia local

Captura local ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`:

- 282 registros deduplicados: 257 del tablón de la sede y 25 del feed Bandos de Bandomovil; todos quedaron como `pendiente`.
- 42 páginas/llamadas públicas: HTML raíz y 8 secciones del tablón, 7 detalles de expediente, página de lista Bandomovil y sus 25 detalles.
- 282/282 avisos llevan fecha de publicación documentada, rango `2020-05-13` a `2026-12-04`; no hay fecha de fin documentada. Hay 28 registros asociados a expediente/procedimiento, 25 con descripción y 277 con adjuntos. Los IDs son únicos y las URLs de fuente HTTPS.
- `anuncios_state.complete=false` por el archivo no expuesto de Bandomovil; las ocho secciones y los expedientes visibles del tablón de Diputación se leyeron completos, sin errores ni límite alcanzado.
- Feed normal de proyectos ejecutado en `evidence/proyectos.jsonl`: 4 instrumentos de planeamiento vigentes SITEX. Licencias y agenda siguen desactivadas.
