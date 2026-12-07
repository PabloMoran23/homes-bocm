# Jimena (Jaén)

## Cobertura de anuncios

La web municipal enlaza “Tablón de Edictos” directamente a la sede oficial
[jimena.sedelectronica.es](https://jimena.sedelectronica.es/board/). La sede identifica
un “Tablón de anuncios” en su portada y publica el listado Gestiona en esa URL. Se
configura el lector compartido Gestiona; no se filtran temas, categorías ni fechas.

Captura en vivo verificada el 2026-12-06 mediante
municipio.anuncios_runner.update, con el directorio de salida temporal asignado a
evidence/:

- Fuente consultada: https://jimena.sedelectronica.es/board/
- Páginas: página inicial y 2 páginas adicionales cargadas mediante “Mostrar más”
  (2 llamadas AJAX); el lector terminó sin truncamiento. Las tres respuestas se
  conservaron como evidencia local.
- Resultado: 21 anuncios únicos, 21 con título, expediente, procedimiento, categoría,
  descripción, fecha de publicación y URL oficial preview-document.
- Fechas de publicación observadas: 2026-02-04 a 2026-11-18. No se asignaron fechas
  de fin donde no las mostraba la fuente.
- Metadatos de origen conservados: ID estable Gestiona, sede, UUID del documento,
  título, expediente, procedimiento, categoría “Anuncios”, descripción, fecha explícita
  y URL de documento. Un ejemplo no urbanístico capturado es “Acuerdo de aprobación
  del Plan especial de empleo 2025-2026 y memoria del servicio” (procedimiento
  “Subvenciones Solicitadas a Otra Administración”, fecha 2026-11-18).
- Estado: complete: true; no se observó límite, fallo de página ni loop.

La página de inicio del [Ayuntamiento](https://www.jimena.es/) enlaza este mismo
tablón. La página municipal de transparencia incluye información de ordenación
territorial y urbanismo; su apartado de modificaciones de las Normas Subsidiarias
remite al [servicio de planeamiento de la Junta de Andalucía](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf).
Esos recursos no constituyen una lista municipal completa y actualizable de proyectos.
Por ello proyectos.enabled permanece en false; los anuncios de planeamiento que
aparezcan en el tablón general sí quedan incluidos. No se encontró un archivo histórico
municipal aparte accesible desde la página del tablón: este captura los anuncios que
Gestiona expone actualmente. No se captura el BOP provincial general ni el perfil de
contratante independiente, pues no son espejos dedicados del tablón municipal.

## Otras fuentes oficiales útiles

- [Portal municipal](https://www.jimena.es/) (enlace al tablón y transparencia).
- [Transparencia municipal: ordenación](https://jimena.cumpletransparencia.es/Jimena/Ordenacion).
- [Normas Subsidiarias de Jimena publicadas en BOJA](https://www.juntadeandalucia.es/boja/2020/178/24).
- [Perfil del contratante](https://contrataciondelestado.es/) (servicio independiente, fuera de esta captura).
- [Boletín Oficial de la Provincia de Jaén](https://bop.dipujaen.es/) (boletín general provincial, fuera de esta captura).

## Evidencia local

El JSONL y el estado de la captura en vivo se guardaron bajo evidence/. La respuesta
HTML del tablón también se conserva allí para documentar la estructura pública leída.
