# Tipo de registro de una ficha de Radar: guía para clasificar

Radar publica registros de boletines, tablones y portales municipales para promotores, constructoras e inversores inmobiliarios. Cada ficha recibe **un solo tipo**, el del asunto del registro, no el del organismo que lo publica ni el de la página donde estaba.

| Código | Nombre para el cliente | Qué entra |
|---|---|---|
| `urbanistica` | Operación urbanística | Planeamiento (planes generales, parciales, especiales, de reforma interior, normas subsidiarias, modificaciones puntuales, estudios de detalle, catálogos, avances, evaluación ambiental estratégica de un plan, planos y fichas de un plan), gestión (reparcelación, compensación, juntas, PAI, normalización de fincas, parcelaciones y segregaciones, convenios urbanísticos, expropiaciones de un ámbito urbanístico), proyectos y obras de urbanización de un sector o unidad, ordenanzas de edificación o de licencias urbanísticas, usos excepcionales o proyectos de actuación en suelo rústico para edificar, vivienda protegida, alineaciones y rasantes |
| `obra` | Licencia u obra | Licencias de obra, primeras ocupaciones, cédulas, certificados de edificios, órdenes de ejecución, ruinas, demoliciones; obra pública: proyectos, licitaciones y adjudicaciones de obras (calles, asfaltado, redes de agua y saneamiento, depuradoras, alumbrado, edificios y pabellones públicos, carreteras) |
| `actividad` | Actividad o medio ambiente | Licencias de actividad o apertura, calificación ambiental, autorizaciones y evaluaciones ambientales de proyectos (no de planes), energía (fotovoltaica, eólica, líneas eléctricas, subestaciones, hidrógeno), telecomunicaciones, explotaciones agrarias, minería, vertidos, aguas |
| `patrimonio` | Patrimonio o suelo público | Venta, subasta, permuta, cesión o arrendamiento de suelo, viviendas o locales públicos; concesiones de dominio público (quioscos, bares, uso privativo); desafectaciones; inventario de bienes; vías pecuarias y montes; expropiación forzosa fuera de un ámbito urbanístico |
| `normativa` | Normativa general | Ordenanzas y reglamentos que no son urbanísticos (convivencia, aguas, residuos, honores, archivo, tráfico), leyes y decretos autonómicos o estatales, planes autonómicos sin ámbito |
| `otro` | Otro trámite municipal | Presupuesto y créditos, tasas e impuestos y sus ordenanzas fiscales, personal (plazas, oposiciones, nombramientos), órganos de gobierno, contratos de servicios o suministros, subvenciones, cultura, fiestas, deporte, formación, tráfico y vehículos, notificaciones, páginas o documentos sin asunto identificable |

Reglas de desempate:
- Si nombra un instrumento urbanístico concreto y el asunto es ese instrumento → `urbanistica`, aunque hable de una piscina o un hotel.
- Si el instrumento solo es el marco y el asunto es otro (calificación ambiental de un bar «en el sector 4», licitación de las obras de urbanización, quiosco en la UE-30) → el tipo del asunto.
- Una página, un PDF o un plano de un portal de planeamiento que es parte de un plan → `urbanistica`; si no se sabe de qué trata → `otro`.
- Proyectos de obra pública que no son urbanización de un ámbito → `obra`.
