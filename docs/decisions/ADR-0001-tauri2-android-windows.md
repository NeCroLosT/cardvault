# ADR-0001 · Tauri 2 para Android y Windows

- **Estado:** Aceptada como dirección tecnológica; arquitectura definitiva condicionada a P0.
- **Fecha:** 2027-01-01
- **Responsable:** 00 · Dirección General y Coordinación
- **Revisión técnica:** 06 · Arquitectura e Integración Técnica (OPHION)
- **Base de revisión:** `main` · `15f9fb86f29667bd37cd79c232a254a45e856630`
- **Propuesta:** `docs/PLATFORM-STRATEGY.md`
- **Informe:** Revisión Multiplataforma de OPHION, recibido el 2027-01-01.

## Contexto

CARDVAULT debe ofrecer una aplicación Android instalable y una aplicación Windows instalable, con el máximo de funcionalidad y reglas compartidas. El proyecto existente utiliza React 19, TypeScript, Vite, FastAPI/Python y SQLite. No hay todavía shell Tauri ni proyecto Android en la base examinada.

La revisión de OPHION considera Tauri 2 viable y apropiado, con modificaciones obligatorias para definir las capas, la autoridad SQLite, la transición FastAPI/Rust y las cámaras de cada plataforma.

## Decisión

Se acepta **Tauri 2 como plataforma tecnológica objetivo para Android y Windows**, condicionando el cierre de la arquitectura a la demostración de P0.

La solución deberá compartir UI y contratos siempre que sea razonable, y mantener un núcleo de dominio único. Android y Windows podrán tener adaptadores nativos específicos sin duplicar reglas de negocio.

## Principios obligatorios

1. **Separación de capas:** React/TypeScript es presentación; el núcleo de dominio no depende de Tauri, SQLite ni APIs específicas de plataforma.
2. **Servicios de aplicación:** los casos de uso y reglas de negocio se ejecutan fuera de la UI.
3. **Una autoridad de escritura SQLite:** FastAPI y Rust no escribirán simultáneamente sobre la base activa.
4. **Transición controlada:** FastAPI se mantiene hasta demostrar paridad y aprobar explícitamente el cambio de autoridad. No se elimina por anticipado.
5. **Migraciones comunes:** conservar el historial SQL secuencial y `schema_version`; no crear migraciones divergentes por plataforma ni modificar migraciones históricas.
6. **Cámara por adaptadores:** Android mediante plugin Kotlin/CameraX; Windows empieza con `getUserMedia` en WebView2 y evaluará MediaCapture si el spike no satisface requisitos.
7. **Catálogo distribuido:** no incluir el catálogo completo en el APK. Usar paquetes versionados, verificables y actualizables de forma segura.
8. **Integridad de colección:** ninguna actualización de catálogo o cambio de plataforma puede alterar silenciosamente identidad de impresión o atributos personales.
9. **Pruebas aisladas:** spikes, paridad y migraciones se prueban con bases temporales; no con la base real del usuario.
10. **Paridad demostrada:** no declarar una plataforma funcional por tener una ventana o compilar; debe persistir datos, operar offline y superar pruebas de dominio.

## Restricciones y asuntos que permanecen abiertos

- La exclusividad de un registro por bolsillo (migración 0003) se revisará junto al contrato de lotes/copias físicas antes de modificarla.
- La transición de autoridad FastAPI/Rust requiere inventario de operaciones, pruebas contractuales y decisión explícita de Dirección.
- Debe validarse el rendimiento con el catálogo completo de referencia: 14.751 cartas, 3.526 expansiones y 409.676 impresiones. Estos recuentos son referencias históricas, no una prueba de rendimiento ejecutada en esta ADR.
- Debe demostrarse captura y análisis de frames reales en Android y Windows.
- Deben concretarse API mínima Android, formato de actualización de catálogo, índices/FTS y estrategia de backup/restore.

## P0 · Condiciones previas a implementar el núcleo

| Responsable | Entregable |
|---|---|
| 06 · Arquitectura | Arquitectura por capas, límites del dominio, contratos tipados y ADR técnica revisada. |
| 07 · Backend | Inventario FastAPI, dependencias SQLite, casos de uso y plan de paridad/transición. |
| 04 · Aplicaciones | Inventario frontend, estrategia responsive y contrato React/Rust. |
| 08 · Escáner | Spike Android CameraX y evaluación de captura Windows WebView2/MediaCapture. |
| 05 · Calidad | Pruebas de paridad, persistencia, migraciones y matriz de regresión. |
| 09 · Infraestructura | Build reproducible APK y MSI/EXE, firma, distribución y requisitos de toolchain. |
| 01 · Auditoría | Revisión de dependencias, permisos, almacenamiento, seguridad y recuperación. |
| 00 · Dirección | Resolver decisiones de producto y autorizar el cambio de autoridad SQLite cuando exista evidencia. |

## Criterios de aceptación del spike P1

1. APK instalable y ejecutable en Nubia Z60S Pro con Android 15.
2. Pruebas complementarias en MuMuPlayer, identificando limitaciones de cámara virtual.
3. Instalador Windows MSI/EXE que abra correctamente.
4. Ambos entornos usan SQLite local independiente y conservan una operación de dominio tras reinicio.
5. Pruebas de migración sobre bases temporales.
6. Android produce preview y frames analizables de CameraX.
7. Windows produce captura y frames analizables, o se documenta una limitación concreta aceptada por Dirección.
8. Consulta y modificación de colección disponibles sin conexión.

## Consecuencias

- Se evita mantener dos aplicaciones con reglas divergentes.
- Se añade Rust y trabajo nativo Kotlin al stack.
- La transición incrementa temporalmente la complejidad porque FastAPI seguirá existiendo hasta demostrar paridad.
- El coste de plugins, builds y mantenimiento multiplataforma debe validarse mediante spikes antes de comprometer el calendario.
- No se autoriza todavía ninguna migración de base de datos, sustitución de backend ni cambio destructivo.

## Historial

- 2027-01-01: OPHION emite revisión técnica favorable con modificaciones obligatorias. Revisión estática/documental; sin compilaciones, pruebas ni migraciones.
- 2027-01-01: Dirección acepta Tauri 2 como dirección tecnológica condicionada a P0 y establece los principios anteriores.
