# Investigación de fuentes: Íllora

## Tablón oficial

- Fuente capturada: [Tablón de anuncios de la Sede Electrónica de Íllora](https://illora.sedelectronica.es/board/).
- Plataforma: Gestiona (`illora.sedelectronica.es`). El manifest activa `anuncios.enabled` y fija la URL oficial; el adaptador de portal está registrado y el runner usa el lector Gestiona compartido.
- Enlaces comprobados: la portada incluye un módulo “Tablón de anuncios” y la ruta `/board/` abre el listado. La portada `/` y `/info.0` devolvieron una cadena de redirección al cliente HTTP usado; esto no impidió acceder a la ruta del tablero. No se halló un enlace a archivo histórico o listado separado en el tablón inspeccionado.
- Cobertura de captura: lectura del tablón vigente completo que expone la página. La página examinada no incluye control “Mostrar más”; se capturaron siete anuncios. No se filtra por tema, categoría o fecha. La página de inicio también muestra muestras recientes del mismo tablón, no una fuente adicional.
- El BOP de Granada es una gaceta provincial general y el perfil de contratante es un servicio separado; se excluyen del flujo municipal, conforme al alcance. Se pueden consultar como referencias independientes: [BOP de Granada](https://bop.dipgra.es/) y [perfil de contratante del Ayuntamiento](https://illora.sedelectronica.es/).

## Planeamiento

- La Junta mantiene [SITUA y el visor VITUA](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html), con consulta territorial y documental de instrumentos vigentes/en trámite. Su [consulta pública](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf) es una interfaz de búsqueda, no se verificó un feed estable de Íllora que pudiera capturarse con registros y documentos completos. La Junta indica que SITUA no sustituye al Registro Autonómico.
- Se localizaron documentos oficiales puntuales del planeamiento, como el [anuncio BOJA de modificación de planeamiento de 2020](https://www.juntadeandalucia.es/boja/2020/176/37), pero no un inventario vivo verificable del municipio. Por eso `proyectos.enabled=false`; cobertura de proyectos no disponible mediante este adaptador.

## Captura local y evidencia

- Captura ejecutada con `municipio.anuncios_runner.update`; `_output_dir` se configuró en `evidence/`.
- Páginas: una página del tablero (`https://illora.sedelectronica.es/board/`), cero solicitudes “Mostrar más”.
- Resultado: 7 anuncios, `clicks=0`, `truncated=false`, estado completo. Se visitó una página del tablero y no hubo páginas adicionales; el tablero no expone en esa lectura una opción de archivo.
- Fechas de publicación documentadas: 2025-01-22 a 2026-11-23. Metadatos de categoría: 2 «Órganos de gobierno», 1 «Empleo Público», 1 «Bandos» y 3 «Anuncios». Los siete registros contienen título, URL de documento y expediente; también se conservan procedimiento, descripción y fechas cuando están disponibles.
- Los títulos capturados incluyen dos convocatorias plenarias, una convocatoria de empleo, un bando sobre campaña de sacrificio de cerdos y tres anuncios adicionales (uno titulado «AUDIENCIA PROVINCIAL DE GRANADA»). Los registros completos, incluidos sus valores originales, se conservan en `evidence/anuncios.jsonl`; el estado y los contadores están en `evidence/anuncios_state.json`.
- La captura fue no vacía y completa para lo que expone el tablón vigente. El root/info con redirección defectuosa no amplían cobertura al margen del endpoint de tablero; no se identificó un archivo histórico en la sede.
