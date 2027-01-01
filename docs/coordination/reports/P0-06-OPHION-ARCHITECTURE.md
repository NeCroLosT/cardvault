# P0 · 06 Arquitectura e Integración Técnica · Informe

- Commit/base revisada: `15f9fb86f29667bd37cd79c232a254a45e856630` (main, referencia fijada por Dirección). Órdenes P0: `f473b16e011673677e30f6aeb7131832d0eb61e4`. Estrategia: HEAD de PR #2. ADR: PR #3.
- Estado: revisión documental/estática completada; arquitectura recomendada; P0 del Departamento 06 parcialmente completado porque no se han ejecutado spikes de compilación ni persistencia.
- Hallazgos comprobados:
  1. La base examinada tiene React 19, TypeScript, Vite, FastAPI/Python y SQLite; no contiene shell Tauri ni proyecto Android.
  2. `apps/api/main.py` declara `LATEST_SCHEMA_VERSION = 4`, usa `sqlite3`, aplica migraciones secuenciales y ejecuta backup previo cuando actualiza una base existente.
  3. `database/migrations/README.md` define `schema.sql` como baseline inmutable v1 y exige migraciones secuenciales, transaccionales y probadas sobre DB temporales.
  4. La migración 0003 crea `idx_collection_unique_storage_slot`, índice único parcial sobre `collection_item(storage_slot_id)`. Es incompatible con el modelo futuro de múltiples entradas/lotes/copias compartiendo bolsillo, salvo revisión contractual y migración posterior.
  5. `package.json` no contiene dependencias Tauri; el frontend actual se comunica con FastAPI REST.
  6. Tauri 2 soporta Android y Windows y permite plugins móviles Kotlin. Windows utiliza WebView2; Android utiliza el WebView del dispositivo, por lo que su versión depende del proveedor del sistema.
  7. El plugin oficial SQL declara SQLite y soporte Android/Windows, pero expone operaciones SQL al frontend JavaScript. No satisface por sí solo la separación de dominio requerida.
  8. La documentación oficial consultada indica Rust >= 1.94 para la versión actual documentada de varios plugins oficiales (incluido SQL, dialog, fs, log y HTTP). Esto es un suelo documental de la documentación consultada, no una versión de toolchain probada en CARDVAULT.
  9. Dialog no soporta selector de carpetas en Android; devuelve content URI en Android. El plugin FS restringe Android al directorio de la aplicación por defecto.
  10. El plugin Shell en Android solo permite abrir URLs, no lanzar procesos arbitrarios. El plugin Notification no declara Android en su matriz actual de plataformas soportadas. El plugin Updater no instala actualizaciones Android mediante `downloadAndInstall`; su instalación es rechazada en Android.
  11. La ADR-0001 de PR #3 ya fija como principios una autoridad SQLite única, FastAPI durante transición, historial SQL común, CameraX y pruebas aisladas. Este informe concreta esos principios.
- Revisión estática/inferencias:
  1. Arquitectura objetivo: React/TypeScript (presentación) → adaptador frontend de plataforma → comandos Tauri tipados → servicios de aplicación Rust → dominio Rust y puertos → adaptador SQLite Rust. Adaptadores nativos Kotlin/CameraX y Windows/WebView2 o MediaCapture quedan fuera del dominio.
  2. El dominio no debe depender de Tauri, SQLite, React ni APIs de SO. Los servicios de aplicación coordinan casos de uso; repositorios encapsulan persistencia; comandos Tauri son adaptadores finos.
  3. Recomiendo acceso SQLite propio desde Rust (preferencia inicial: `rusqlite` encapsulado tras repositorios, con operaciones bloqueantes aisladas del hilo UI mediante worker/ejecución bloqueante). No recomiendo el plugin SQL como autoridad de persistencia porque su API de invitado permite SQL desde JS y facilita saltarse invariantes. `sqlx` interno es alternativa válida si el spike demuestra mejor soporte/ergonomía, pero no se deben mantener dos adaptadores.
  4. Mantener una fuente común de migraciones SQL y `schema_version`. Rust ejecutará el mismo historial secuencial; cada migración y su registro de versión en una transacción. PRAGMA de conexión obligatorios: foreign_keys ON y busy_timeout; WAL debe configurarse de forma controlada y verificada. Las pruebas deben cubrir rollback, DB fresca y actualización desde cada versión soportada.
  5. Contrato React/Rust: comandos con nombres estables y DTO versionados; JSON solo para metadatos/operaciones normales. Respuesta de error estructurada (`code`, `message_key`, `retryable`, `details`, `correlation_id`). No exponer errores internos, SQL ni rutas privadas. Campos omitidos y null deben mantener semántica distinta donde aplique. IDs de operación para acciones reintentables.
  6. Eventos para progreso/estado; canales Tauri para streams de alto volumen. No enviar frames de cámara, imágenes ni binarios como base64 repetido en eventos/invoke. Transferir handles/URIs opacos o referencias temporales gestionadas por el adaptador nativo. Límite recomendado de aplicación: eventos pequeños de metadatos (objetivo <64 KiB); no es un límite impuesto por Tauri.
  7. Política de escritura: P0/P1, FastAPI sigue siendo único escritor de la base activa actual. Los spikes Tauri prueban una DB descartable independiente. Durante paridad, Rust prueba contra copias temporales; Python no escribe en la DB activa compartida. En el corte, detener FastAPI, crear/verificar backup, validar versión e integridad, transferir autoridad a Rust. FastAPI podrá quedar como herramienta ETL/compatibilidad sobre staging o modo lectura, nunca como segundo escritor concurrente.
  8. El importador Python/ygjson puede seguir como ETL y generar un paquete de catálogo versionado/checksummed; Rust valida y aplica el paquete en la DB activa. Evitar que Python y Rust dupliquen reglas de colección.
  9. Plugins candidatos: Dialog (Windows completo; Android sin folder picker), FS (solo acceso app-scoped en Android por defecto; no usar como autoridad de datos), Log (Android/Windows), HTTP (Android/Windows), Store (Android/Windows para preferencias pequeñas, no colección), Shell (Android limitado a abrir URLs), Updater (Windows; instalación Android no soportada por API documentada), SQL (Android/Windows pero no recomendado para persistencia de dominio desde JS), Notification (Windows declarado; Android requiere solución nativa/propia). No añadir todos en P1; incluir solo los estrictamente necesarios.
  10. Versiones: fijar Tauri y plugins en rama 2.x compatible, alinear crates y paquetes npm por major, conservar Cargo.lock/package-lock.json y fijar toolchain Rust/Node/JDK/SDK en CI. No se asignan números patch inventados: deben resolverse con cargo/npm en el spike y quedar registrados en un manifest de toolchain. La documentación actual consultada muestra Rust >=1.94 para varios plugins.
  11. Conflicto de migraciones: propuestas anteriores contemplan una migración 0005 para `catalog_import_issue` y otra 0005 para operaciones de lotes/copias. No pueden coexistir con la secuencia contigua actual. Antes de crear archivos, consolidar cambios en una 0005 coordinada o secuenciar 0005/0006 tras verificar el estado real de main. No ejecutar ni crear migraciones en P0.
  12. WebView Android variable frente a WebView2 autoactualizable: probar el Nubia Z60S Pro Android 15 y documentar versión WebView. No asumir paridad Chromium idéntica.
- Recomendación:
  1. Aprobar la arquitectura por capas y un único núcleo Rust independiente de Tauri.
  2. Elegir repositorio SQLite propio en Rust, no SQL accesible directamente desde React. Ejecutar spike de compilación Android/Windows antes de cerrar rusqlite como dependencia definitiva.
  3. Definir contrato DTO y error común antes de que 04 y 07 implementen adaptadores.
  4. Mantener FastAPI como único escritor de la DB actual hasta el corte formal. Rust usa DBs temporales para P1/P2.
  5. Mantener SQL migrations como fuente común; nunca bifurcar esquema por plataforma.
  6. Tratar cámara, selector de carpetas, notificaciones y actualizador como capacidades específicas de plataforma, no como garantías de plugins universales.
- Dependencias:
  - 07: inventario de operaciones y confirmar compatibilidad del runner/migraciones con Rust.
  - 04: adaptador frontend y DTO compartidos; no llamar REST/Tauri desde componentes directamente.
  - 08: confirmar lifecycle y superficie de preview CameraX; definir transporte de frames/candidatos.
  - 09: fijar toolchain real y reproducible para Windows/Android.
  - 05: pruebas contractuales, migraciones y DB temporal.
  - 01: CSP, capabilities, permisos mínimos, manejo de content URI y seguridad de comandos.
  - 03/Dirección: cerrar modelo lote/copia y ocupación de bolsillo antes de resolver índice único 0003.
- Riesgos:
  - Doble escritor FastAPI/Rust: crítico; evitar con política de autoridad anterior.
  - Acceso SQL desde JS: alto; facilita saltarse dominio y amplía superficie de ataque.
  - Migraciones divergentes/numeración 0005 duplicada: alto.
  - Bloqueo del hilo UI por SQLite sync: medio-alto; aislar operaciones.
  - WebView Android heterogéneo y APIs de plugins parciales: medio-alto.
  - Android SAF/content URI, permisos y lifecycle cámara: medio-alto.
  - Plugin Notification y Updater no equivalentes entre plataformas: alto para promesas de producto.
  - Catálogo grande y actualización de imágenes: requiere paquete de datos separado y staging; no incluir catálogo entero en APK.
- Pruebas ejecutadas:
  - Ninguna prueba de código, compilación, plugin, SQLite o dispositivo fue ejecutada.
  - Sí se recuperaron y leyeron los archivos remotos indicados y se contrastaron las matrices/documentación oficial de Tauri.
- Pruebas no ejecutadas:
  - Compilación mínima Tauri Android/Windows.
  - SQLite Rust en Android/Windows, PRAGMA, migraciones y backup/restore.
  - Pruebas de transacciones y concurrencia.
  - Pruebas WebView Android y WebView2.
  - Plugins en dispositivo Nubia Z60S Pro Android 15.
  - Cámara, notificaciones, SAF y updater.
  - Comparación de FastAPI/Rust sobre DB temporales.
- Decisiones requeridas:
  1. Dirección debe ratificar repositorio SQLite propio Rust frente a SQL plugin. Recomendación OPHION: repositorio propio.
  2. Dirección debe fijar el instante y protocolo de corte de autoridad FastAPI→Rust.
  3. Dirección + D03 + D07 deben resolver bolsillo/lotes y numeración de migraciones antes de cualquier migración.
  4. 09 debe proponer versiones exactas de toolchain tras compilar el spike; OPHION no recomienda fijarlas solo desde documentación.
  5. Dirección debe aceptar que notificaciones Android y autoactualización Android requieren vías nativas/distribución externa, no el plugin común.
- Próximo paso:
  - P1 solo tras consolidación P0: spike mínimo Tauri en rama aislada, DB SQLite descartable, un comando de lectura y uno de escritura transaccional, persistencia tras reinicio y build Android/Windows. Sin DB real, sin reemplazar FastAPI y sin implementar catálogo/cámara completa.

## Fuentes

- [Órdenes P0](../P0-WORK-ORDERS.md)
- [Estrategia multiplataforma (PR #2)](https://github.com/NeCroLosT/cardvault/blob/refs/pull/2/head/docs/PLATFORM-STRATEGY.md)
- [ADR-0001 (PR #3)](https://github.com/NeCroLosT/cardvault/blob/9770808647bd93e0ab723b7b8b0dfe4293fa60c3/docs/decisions/ADR-0001-tauri2-android-windows.md)
- [Tauri SQL](https://v2.tauri.app/plugin/sql/)
- [Tauri plugins móviles](https://v2.tauri.app/develop/plugins/develop-mobile/)
- [Tauri capabilities](https://tauri.app/security/capabilities/)
- [Tauri CSP](https://tauri.app/security/csp/)
- [Versiones WebView](https://tauri.app/reference/webview-versions/)
- [Tauri Dialog](https://tauri.app/plugin/dialog/)
- [Tauri File System](https://tauri.app/plugin/file-system/)
- [Tauri Shell](https://tauri.app/plugin/shell/)
- [Tauri Notifications](https://tauri.app/plugin/notification/)
- [Tauri Updater](https://tauri.app/plugin/updater/)
