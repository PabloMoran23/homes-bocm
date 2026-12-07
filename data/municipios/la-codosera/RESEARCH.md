# La Codosera: fuentes municipales

## Tablón de anuncios

- Fuente principal: [Tablón municipal](https://lacodosera.es/tablon.php), alojado en la web oficial del Ayuntamiento. La propia web identifica al Ayuntamiento como responsable y a Diputación de Badajoz como prestadora del servicio.
- El listado es un archivo paginado, con diez avisos por página y enlace a `ver.php?pag=<id>` para el detalle. El primer listado verificado ofrece 15 páginas y el enlace final apunta a `ini=148`; la página final expone un aviso.
- Cada ficha pública puede mostrar la fecha en el listado, fecha de alta, descripción y documentos adjuntos. La captura conserva título, ID del documento, URL de ficha, fecha explícita, descripción y adjuntos cuando están disponibles. No se publica categoría ni procedimiento en la ficha revisada.
- También se verificó el [Tablón Virtual de la sede electrónica](https://sede.lacodosera.es/portal/noEstatica.do?ent_id=13&idioma=1&opc_id=271&pes_cod=-1), enlazado desde la sede del Ayuntamiento. La consulta pública devolvió “No se han encontrado expedientes” y “No se han encontrado documentos”; por tanto no añade avisos visibles a la captura. El certificado HTTPS de ese host no valida con el almacén local utilizado durante esta investigación.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, realizada con `municipio.anuncios_runner.update` el 2026-12-06. Resultado: 149 avisos únicos, 41 peticiones de paginación posteriores a la página inicial; 149/149 con fecha de publicación documentada entre 2020-09-24 y 2026-06-03; 36 fichas incluyen fecha de alta, 33 descripción no vacía y 2 adjuntos. La captura conserva los datos de las fichas fuente.
- Cobertura parcial señalada por el lector: `truncated=true` / `complete=false` porque una o más páginas o fichas no se pudieron confirmar durante la lectura en vivo. El primer intento a ritmo rápido recibió redirecciones a error 403 en páginas posteriores; el segundo, a ritmo reducido, obtuvo 149 avisos y la paginación declara un total nominal de 149 elementos. Los fallos no permiten declarar completa la lectura; los avisos recuperados se conservan. Se recomienda repetir una lectura futura para confirmar disponibilidad de los extremos del archivo.
- La portada también ofrece una sección de anuncios del BOP de Badajoz, pero corresponde al boletín provincial general y queda fuera de esta captura municipal. El [BOP de Badajoz](https://www.dip-badajoz.es/bop/) puede servir como enlace de consulta, no se usa como feed sustituto.

## Planeamiento y proyectos

- Las publicaciones del [Diario Oficial de Extremadura](https://doe.juntaex.es/) confirman que La Codosera tiene vigente un Plan de Delimitación de Suelo Urbano aprobado el 1978-05-17. La consulta también encuentra publicaciones del procedimiento de redacción del Plan General Municipal Estructural, por ejemplo el [DOE n.º 128 de 2025](https://doe.juntaex.es/pdfs/doe/2025/1280o/25081105.pdf).
- No se verificó un inventario o feed municipal estable que exponga de forma completa los expedientes de planeamiento. El DOE es una gazeta oficial general y esos anuncios aislados no constituyen tal inventario. Por ello `proyectos.enabled=false`; la cobertura de proyectos y modificaciones de planeamiento no forma parte del output normal.
- La sede ofrece el trámite de [Registro de Entrada - Urbanismo](https://sede.lacodosera.es/sede/catalogoTramites.do?ent_id=13&idioma=1), que es un trámite de presentación, no un registro público de licencias concedidas. `licencias.enabled=false`.

## Validación

- `python -m unittest municipio.test_la_codosera`: 2 pruebas correctas (listado no urbanístico, fechas y descubrimiento de páginas).
- Captura viva con el Python del lote local: `status=ok`, 149 avisos, aunque con `truncated=true` por las incidencias indicadas arriba.
