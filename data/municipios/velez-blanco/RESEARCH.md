# Vélez-Blanco: fuentes municipales

## Tablón de anuncios

Fuentes oficiales comprobadas:

- [Tablón municipal por categorías](https://velezblanco.es/Servicios/cmsdipro/index.nsf/tablon_view_categoria123Grupo.xsp?p=VelezBlanco): tablón del Ayuntamiento alojado en la CMS de Diputación de Almería. Expone categorías municipales como Alcaldía, Empleo Público, Pleno, Economía y Hacienda, Normas, Territorio y categorías de contratación.
- [Vista pública de Diputación por entidad](https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&Start=1&Count=5000&ExpandView&RestrictToCategory=Ayuntamiento+de+Velez+Blanco): réplica oficial de la lista municipal vigente, expandida por todas sus categorías. Es el listado que lee el adaptador; la vista usa enlaces Domino `Next` para continuar.
- [Tablón Histórico Público](https://www.velezblanco.es/Servicios/cmsdipro/index.nsf/tablonhp_view.xsp?p=SedeVelezBlanco) y [vista histórica de Diputación](https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria/?OpenView&RestrictToCategory=Ayuntamiento+de+Velez+Blanco): el menú municipal ofrece archivo público. La vista histórica de Diputación y la página histórica municipal devolvieron una página `Request Rejected` en la comprobación anónima. No se interpreta la respuesta vacía como archivo completo; el lector pone `truncated=true` y conserva los avisos vigentes.
- [Tablón de interés para contratantes](https://www.velezblanco.es/Servicios/cmsdipro/index.nsf/tablon_view_perfil.xsp?p=VelezBlanco): vista municipal adicional con categorías de concesiones y contratos. La página devolvió una verificación humana al lector anónimo. Se comprobó la vista pública de Diputación descrita en su [documentación de consultas](https://www.dipalme.org/Servicios/cmsdipro/index.nsf/informacion.xsp?documentId=5B4D5ACCE8847FA4C1256CEC002F04FB&p=dipalme); la ruta de filtro por canal/perfil no está publicada en el servidor actual (HTTP 404). El listado general municipal sí contiene las categorías de contratación y sus publicaciones accesibles. La vista dedicada queda registrada como limitación.

La captura no filtra por tema. La vista activa expuso 365 filas de documento en dos páginas; un mismo documento aparecía dos veces, por lo que la unión estable por identidad de documento produjo 364 avisos. Se visitaron las dos páginas de lista, los 364 detalles únicos y se intentó la vista histórica: 367 solicitudes del proceso local. La captura del 2026-12-06 produjo `evidence/anuncios.jsonl` con 364 avisos, estado `complete=false`, un clic de paginación y `truncated=true` por el archivo inaccesible. Los registros nuevos permanecen `clase=pendiente`.

En los detalles capturados hay fecha de publicación, categoría 1 y procedimiento/categoría 2 en los 364 registros; categoría 3 en 337; campo de expediente en 364; descripción narrativa en 18; y 521 enlaces de adjuntos repartidos entre 357 avisos. La fecha de publicación documentada va de `2006-03-09` a `2026-08-27`. El tablón no ofrece una fecha de fin consistente. Los campos se toman del documento oficial (`desde`, `categoria_1`, `categoria_2`, `categoria_3`, `expediente`) y de sus adjuntos; no se derivan fechas de texto libre.

Se revisó un aviso no urbanístico, «Ampliación de horario Festividad de Todos los Santos» (publicado `2025-10-27`), además de las categorías de empleo, pleno, cuentas, contratación, patrimonio, elecciones y normas. El tablón contiene publicaciones municipales de urbanismo, pero no se aplica ningún filtro de categoría ni de palabras clave.

El [BOP general de Almería](https://bop.almeria.es/) y la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) son fuentes independientes. Se mencionan como enlaces útiles; no se incorporan a esta captura municipal.

## Planeamiento

- [Normas municipales](https://velezblanco.es/Servicios/cmsdipro/index.nsf/tablon_view_entidad_categoria1.xsp?cat=Normas&p=VelezBlanco) expone «Planeamiento Urbanístico» como categoría oficial.
- El registro oficial del [PGOU de Vélez-Blanco](https://www.velezblanco.es/Servicios/cmsdipro/index.nsf/tablon.xsp?documentId=9AD4599A8BC7A5DFC125712C005DAA5D&p=VelezBlanco) indica publicación `2006-03-09`; el planeamiento figura como aprobado definitivamente. Es el feed fiable verificado para la salida normal de proyectos.
- Se conserva la ficha del PGOU en proyectos con `publication_ready=false`, sin geometría ni coordenadas inventadas. Las publicaciones urbanísticas activas y sus adjuntos también se capturan sin filtrar en el tablón general. La ficha histórica del PGOU no representa por sí sola un inventario de modificaciones posteriores.

No se encontró un registro público fiable de licencias concedidas; licencias y calendario quedan desactivados. No se aplica jitter a ubicaciones ausentes.

## Validación local

- `python -m unittest municipio.test_velez_blanco`: 2 pruebas correctas (incluye un aviso no urbanístico y paginación entre dos páginas).
- Captura en `evidence/` mediante `municipio.anuncios_runner.update`: 364 avisos; estado parcial por las vistas histórica y de contratantes inaccesibles desde lectura anónima.
