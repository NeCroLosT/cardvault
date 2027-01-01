# CARDVAULT · Registro central de coordinación

**Responsable:** 00 · Dirección General y Coordinación  
**Revisión inicial:** 2027-01-01  
**Rama base revisada:** `main`  
**Commit base:** `15f9fb86f29667bd37cd79c232a254a45e856630`

## Propósito

Este documento es el punto común de coordinación entre los departamentos. Los chats no se comunican directamente entre sí: cada departamento debe consultar este registro antes de iniciar trabajo dependiente y dejar aquí un handoff breve al terminar. Dirección mantiene decisiones y prioridades; 06 · Arquitectura revisa coherencia técnica.

Este registro no sustituye al código, los contratos ni los informes de evidencia. GitHub es la fuente canónica del proyecto versionado.

## Reglas de comunicación

Cada handoff debe incluir únicamente:

1. Departamento y fecha.
2. Estado: propuesta, en curso, bloqueado, entregado o validado.
3. Resultado o hallazgo verificable.
4. Archivos/áreas afectados y commit de referencia.
5. Dependencias o impacto en otros departamentos.
6. Decisión requerida, si existe.
7. Pruebas ejecutadas y resultado, distinguiéndolas de revisión estática.

No copiar informes completos aquí. Enlazar el documento de detalle y resumir lo necesario. No presentar propuestas como decisiones aceptadas.

## Registro de situación inicial

### Dirección 00

- Se establece este registro como mecanismo compartido de coordinación.
- Dirección consolidará prioridades, decisiones aceptadas y dependencias.
- Ningún departamento debe esperar una respuesta de otro chat para avanzar tareas independientes y seguras.
- Las contradicciones entre contratos o informes se registran como pendientes de resolución, no se resuelven por suposición.

### Hallazgos técnicos que requieren seguimiento

| ID | Asunto | Prioridad | Responsable principal | Estado |
|---|---|---:|---|---|
| CV-COORD-001 | El importador puede reasignar `printing.card_id` mediante `ON CONFLICT DO UPDATE`. | P0 | 02 Catálogo + 07 Backend | Pendiente de corrección |
| CV-COORD-002 | PUT de colección puede borrar el bolsillo al reenviar la misma ubicación. | P0 | 03 Colecciones + 07 Backend | Pendiente de corrección |
| CV-COORD-003 | Contrato de atributos personales y campos reales del esquema no está reconciliado entre informes. | P0 | 06 Arquitectura + 03/07 | Pendiente de inspección de migraciones |
| CV-COORD-004 | Definir semántica de cantidad/lote y exclusividad de bolsillo antes de alterar restricciones. | P1 | 00 Dirección + 03 Colecciones + 06 Arquitectura | Pendiente de decisión |
| CV-COORD-005 | La API de edición no expone todos los atributos personales existentes o previstos. | P1 | 03 Colecciones + 07 Backend + 04 UI | Pendiente de contrato |

Estos puntos proceden de la revisión del código e informes contra el commit indicado. No implican que se haya ejecutado una nueva suite de pruebas en esta revisión.

## Decisiones

| ID | Decisión | Estado | Responsable | Evidencia |
|---|---|---|---|---|
| D-001 | Mantener `main` de GitHub como referencia canónica para las revisiones remotas. | Aceptada | 00 | `docs/REPOSITORY-PROTOCOL.md` |
| D-002 | No borrar informes históricos ni backups sin inventario, clasificación y comprobación de referencias. | Aceptada | 00 / 01 | Este protocolo |
| D-003 | Mantener un registro central breve y enlazar los informes detallados en lugar de duplicarlos. | Propuesta | 00 | Este documento |

## Higiene documental y almacenamiento

Objetivo: evitar que el repositorio, los directorios locales y el registro de coordinación se conviertan en un vertedero de copias.

### Dentro del repositorio

- No guardar bases de datos runtime, catálogos descargados, imágenes masivas, logs, backups, ZIP de trabajo, `node_modules`, entornos virtuales ni artefactos de compilación.
- Mantener esos elementos fuera del repositorio y cubiertos por `.gitignore`.
- No duplicar un informe completo para cada departamento. Mantener una fuente detallada y enlazarla.
- Los documentos de estado vivo (`STATUS.md`, `CURRENT-STATE.md`, contratos y roadmap) se actualizan en su sitio; no crear una nueva copia fechada por cada cambio menor.
- Conservar informes históricos que documenten auditorías, validaciones o decisiones relevantes. No eliminarlos solo por antigüedad.
- Antes de proponer una limpieza: inventariar ruta, tamaño, propósito, referencias y si está versionado; clasificar como fuente, documentación vigente, histórico, generado, runtime o backup.
- Las eliminaciones o movimientos de archivos versionados requieren revisión de referencias y una propuesta separada. Nunca borrar a ciegas.

### Fuera del repositorio

- Los datos de usuario y la base SQLite activa permanecen en la ubicación de datos de CARDVAULT, no en el repo.
- Los backups se gestionan con retención explícita y comprobación de restaurabilidad; no se borran automáticamente desde scripts de desarrollo.
- Las cachés descargables pueden regenerarse solo si su procedencia y mecanismo de recuperación están documentados.
- No ejecutar limpiezas automáticas sobre carpetas de datos, backups o archivos del usuario.

### Ritmo de mantenimiento

- Al cerrar cada bloque de trabajo: actualizar el documento existente pertinente y este registro solo si cambió una decisión, dependencia, riesgo o estado importante.
- En cada revisión de Dirección: comprobar tamaño del repositorio, archivos grandes/nuevos, duplicados documentales y exclusiones de `.gitignore`.
- Como norma, no añadir más de una entrada por asunto; actualizar la existente y enlazar evidencia.
- Los elementos completados permanecen en el historial breve con fecha/commit. Los detalles extensos permanecen en el informe de origen.

## Handoff de departamento (plantilla)

```md
### [Departamento] · [fecha]
- Estado:
- Resultado verificable:
- Archivos/commit:
- Impacto y dependencias:
- Decisión requerida:
- Pruebas ejecutadas:
- Próximo paso:
```

## Limitaciones del mecanismo

Este documento no crea mensajería automática entre conversaciones. La coordinación funciona cuando cada departamento consulta y actualiza el mismo archivo versionado. Dirección revisará las actualizaciones y consolidará decisiones; 06 revisará contradicciones técnicas. Si un departamento no puede acceder al repositorio, debe entregar su handoff a Phantom para incorporarlo, sin fingir que el registro se actualizó.
