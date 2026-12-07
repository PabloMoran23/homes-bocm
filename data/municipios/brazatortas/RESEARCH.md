# Brazatortas: fuentes de anuncios y cobertura

Consulta y captura en vivo: 2026-12-07.

## Fuentes oficiales consultadas

- [Tablón de anuncios de la sede electrónica de Brazatortas](https://brazatortas.sedelectronica.es/board/): sede Gestiona, configurada en el manifest y leída con `municipio.gestiona_board.read_board`.
- [Portal municipal de Brazatortas de la Diputación de Ciudad Real](https://sedescr.dipucr.es/brazatortas/): identifica un tablón municipal y enlaza al [eTablon de la entidad 105](https://etablon.dipucr.es:4443/eTablon/tablon.jsf?entidad=105), réplica oficial dedicada a Brazatortas.
- [Web oficial del Ayuntamiento](https://brazatortas.es/): consultadas la portada, sus novedades y la página de ordenanzas. Las novedades son noticias y las ordenanzas son un repositorio normativo; no se verificó en ellas otro índice completo de publicaciones ni un feed de planeamiento.

La sede Gestiona no muestra una opción de archivo separada en el listado consultado. El portal de Diputación anuncia que no hubo publicaciones recientes en los últimos veinte días y enlaza el tablón general municipal; al abrir ese enlace, la aplicación pública respondió HTTP 200 con una página de error `Cant instantiate class: es.dipucr.tablon.view.beans.BeanEntidad`. Por tanto, no es posible confirmar desde ese mirror si ofrece un archivo accesible ni recuperar sus registros. El adapter combina los listados y marca `truncated=true` ante este fallo, para no declarar completa la unión ni retirar registros del mirror.

No se incorporó el BOP general de Ciudad Real ni el perfil independiente de contratación: no son tablones ni archivos municipales dedicados. Pueden consultarse en [BOP Ciudad Real](https://bop.dipucr.es/) y la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/).

## Captura de evidencia

`municipio.anuncios_runner.update` se ejecutó con `manifest._output_dir` apuntando a `evidence/`. El lector visitó una página Gestiona (cero clics de paginación) y recuperó cinco registros. Gestiona no mostró un control «Mostrar más» en esta lectura. El segundo listado no pudo leerse, así que el resultado contiene cinco avisos y está marcado incompleto.

La muestra conserva los campos publicados: título, URL de previsualización del documento, expediente, procedimiento, categoría, descripción y fecha de publicación. La fuente no proporcionó fecha de fin. Todas las cinco categorías observadas fueron «Anuncios»; los procedimientos originales incluyen «Certificados o Informes», «Subvenciones Solicitadas a Otra Administración», «Concesión de Subvenciones» y «Participación Ciudadana y Consultas Populares». El pipeline marcó las cinco filas como `pendiente`.

| Fecha de publicación | Título | Expediente | Procedimiento |
| --- | --- | --- | --- |
| 2026-11-18 | acta de notoriedad para inmatriculación C/ San Isidro, 6 | 435/2026 | Certificados o Informes |
| 2026-11-18 | acta de notoriedad para inmatriculación en C/ San Isidro, 4 | 436/2026 | Certificados o Informes |
| 2026-09-03 | Nota Informativa PAAE | 131/2026 | Subvenciones Solicitadas a Otra Administración |
| 2025-11-14 | ANUNCIO PUBLICACIÓN | 401/2025 | Concesión de Subvenciones |
| 2025-01-14 | Lista definitiva candidatos a jurado correspondiente al bienio 2025-2026 | 217/2022 | Participación Ciudadana y Consultas Populares |

Los documentos de evidencia son `evidence/brazatortas_gestiona_board.html`, `evidence/brazatortas_diputacion_municipal_portal.html`, `evidence/brazatortas_diputacion_etablon.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. El estado de la captura registra cinco filas, cero clics y `complete: false`.

Las pruebas usan respuestas HTML sintéticas para comprobar un aviso no urbanístico y la segunda página Wicket; el listado real consultado solo tenía una página. El sitio oficial no proporcionó un inventario o feed actual de planeamiento que permita una salida normal de proyectos; por eso `proyectos.enabled` permanece en `false`. Licencias y agenda también quedan desactivadas, y no se generan coordenadas.
