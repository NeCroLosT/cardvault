# CARDVAULT · Estrategia multiplataforma Android + Windows

**Estado:** propuesta de Dirección, pendiente de revisión técnica por 06 · Arquitectura  
**Fecha:** 2027-01-01  
**Base examinada:** `main` · `15f9fb86f29667bd37cd79c232a254a45e856630`  
**Alcance:** decisión de plataforma y plan incremental. No autoriza migraciones ni cambios destructivos.

## 1. Objetivo de producto

Entregar dos aplicaciones instalables y offline-first:

- Android: APK instalable, interfaz táctil, cámara nativa, captura individual, continua y por lotes/páginas.
- Windows: aplicación instalable (MSI/EXE), interfaz de escritorio, teclado/ratón, gestión completa de catálogo y colección, importación/exportación, backups y cámara cuando exista hardware compatible.

Ambas deben compartir identidad de cartas e impresiones, modelo de colección, reglas de negocio, esquema de datos y la mayor parte posible de la interfaz. No se aceptará que cada plataforma implemente reglas de colección diferentes.

## 2. Estado real de partida

En el commit examinado:

- Frontend: React 19, TypeScript, Vite.
- Backend runtime: FastAPI/Python, ligado a loopback en el flujo actual.
- Persistencia: SQLite, migraciones secuenciales hasta esquema 4.
- No existe directorio Tauri ni proyecto Android nativo en el árbol examinado.
- La hoja de ruta menciona Tauri 2 para Windows en 0.7, pero no establece aún una estrategia Android.
- El backend Python actual no debe asumirse ejecutable como servicio local Android.
- El proyecto tiene API y pruebas existentes que deben mantenerse durante una transición controlada.

Nota de integridad documental: `docs/CURRENT-STATE.md` declara un SHA de publicación distinto del HEAD remoto examinado. Este plan usa el SHA verificado de `main` indicado arriba y no toma el SHA histórico del documento como estado remoto actual.

## 3. Evaluación de opciones

### Opción A · Tauri 2 para Android y Windows

Ventajas:
- Reutiliza el frontend React/Vite.
- Produce APK Android y MSI/EXE Windows.
- Permite lógica Rust común y plugins con implementaciones nativas Kotlin en Android.
- El plugin SQL oficial soporta SQLite en Windows y Android.
- Encaja con la dirección de empaquetado Windows ya prevista en el roadmap.

Limitaciones:
- La compatibilidad de cada plugin debe comprobarse por plataforma.
- El escáner de cartas requiere más que un lector de códigos de barras. Android necesita captura/análisis de frames, control de enfoque/exposición y gestión del ciclo de vida; se recomienda un plugin propio basado en CameraX.
- La experiencia de construcción móvil y permisos nativos exige entorno Android configurado.
- No se debe trasladar sin más FastAPI como proceso runtime Android.

### Opción B · Capacitor para Android y Electron/Tauri para Windows

Ventajas:
- Ecosistema móvil maduro y acceso a APIs Android.
- Reutiliza React.
- Capacitor dispone de plugins nativos y posibilidad de Kotlin personalizado.

Limitaciones:
- Windows requeriría otro contenedor de escritorio (Electron u otro), dos runtimes y una matriz adicional de integración.
- No elimina la necesidad de resolver el backend local y el acceso SQLite.
- Añade complejidad sin una ventaja demostrada frente a Tauri para los requisitos actuales.

### Recomendación de Dirección

Adoptar Tauri 2 como contenedor objetivo de Android y Windows, sujeto a un spike técnico que demuestre build, persistencia y cámara en ambos destinos. No crear dos aplicaciones independientes.

## 4. Arquitectura objetivo propuesta

```
CARDVAULT
├── React + TypeScript + Vite
│   ├── UI responsive compartida
│   ├── flujos de catálogo y colección
│   └── adaptadores de plataforma
├── Núcleo de dominio compartido (Rust)
│   ├── reglas de negocio y validación
│   ├── identidad card / printing / collection_item
│   ├── operaciones transaccionales de colección y ubicaciones
│   ├── import/export y servicios de datos
│   └── repositorios SQLite y migraciones
├── Adaptadores nativos
│   ├── Android: Kotlin + CameraX + permisos + almacenamiento
│   └── Windows: diálogos, sistema de archivos, cámara compatible
└── SQLite local por instalación
    ├── catálogo
    ├── colección física
    ├── organización y ubicaciones
    ├── mazos/listas/precios
    └── configuración e historial
```

El plugin SQL de Tauri demuestra disponibilidad multiplataforma de SQLite, pero no obliga a exponer SQL directamente a React. Las escrituras críticas deben pasar por servicios de dominio con validación y transacciones. El núcleo Rust debe ser la autoridad de reglas.

FastAPI se mantiene temporalmente como API de desarrollo/compatibilidad y herramienta de validación mientras se extraen y portan operaciones. No se elimina hasta que exista paridad funcional, pruebas equivalentes y plan de migración de datos aprobado.

El importador ygjson de Python puede mantenerse inicialmente como herramienta ETL que genere/importa datos de catálogo mediante un contrato versionado. No debe convertirse en una dependencia obligatoria de runtime Android.

## 5. Matriz de capacidades

| Capacidad | Android | Windows | Estrategia |
|---|---|---|---|
| Catálogo y búsqueda offline | Sí | Sí | Núcleo + SQLite |
| Colección física y copias | Sí | Sí | Núcleo compartido |
| Archivadores, páginas y bolsillos | Sí | Sí | Núcleo compartido |
| Precios, notas y estados | Sí | Sí | Núcleo compartido |
| Importar/exportar y backups | Sí, adaptado | Sí | Servicios compartidos + diálogo nativo |
| Cámara / foto individual | Sí | Sí, si hay cámara | Adaptadores nativos |
| Escaneo continuo | Sí | Sí, condicionado al hardware | Pipeline de frames |
| Escaneo masivo de páginas | Sí | Sí, condicionado al hardware | Captura + detección de regiones |
| OCR / candidatos / confianza | Sí | Sí | Motor compartido, optimización por plataforma |
| Actualizar catálogo online | Sí | Sí | Servicio compartido, reanudable |
| Sincronización entre dispositivos | Futuro | Futuro | Fuera del primer bloque |

El escáner no debe confirmar automáticamente una impresión ambigua. Debe devolver candidatos, evidencia y confianza, dejando la confirmación al usuario.

## 6. Plan de ejecución por bloques

### Bloque P0 · Viabilidad y contratos

1. 06 revisa esta propuesta y define límites del núcleo compartido, APIs internas y contratos.
2. 04 inspecciona el frontend actual y propone estructura responsive sin rehacer pantallas todavía.
3. 07 inventaría operaciones FastAPI, dependencias SQLite y estrategia de transición a Rust.
4. 08 define spike de cámara Android CameraX y pipeline de análisis; Windows debe tener alternativa verificable.
5. 05 define pruebas de paridad de dominio y persistencia sobre bases aisladas.
6. 09 define requisitos de build Android APK y Windows MSI/EXE, firmas y distribución.
7. 01 revisa riesgos de dependencias, permisos, almacenamiento y superficie de ataque.

Entregable P0: ADR aceptada, mapa de módulos, inventario de operaciones, matriz de plugins y spike reproducible. No se cambia el esquema de datos.

### Bloque P1 · Esqueleto multiplataforma

- Crear workspace Tauri 2 sin reemplazar aún la app actual.
- Compilar shell mínimo Android y Windows.
- Confirmar persistencia SQLite en directorios privados de cada plataforma.
- Confirmar instalación, apertura, cierre y recuperación.
- Añadir pruebas de humo y CI/build scripts.

### Bloque P2 · Paridad de dominio

- Portar servicios críticos a núcleo compartido Rust.
- Mantener FastAPI compatible durante transición.
- Ejecutar pruebas contractuales y de regresión sobre DB temporales.
- Verificar migraciones y backup/restore en ambos entornos.

### Bloque P3 · Experiencia de uso

- Adaptar navegación táctil Android y escritorio Windows.
- Implementar cámara individual.
- Implementar análisis continuo y flujo masivo.
- Incorporar candidatos y confirmación de impresión.

### Bloque P4 · Entrega

- APK debug para instalación de prueba en dispositivo real.
- APK release firmado para distribución controlada.
- Windows MSI/EXE.
- Validación de actualización, backup, restore y recuperación.
- No declarar producción hasta superar pruebas de integridad y uso offline.

## 7. Reglas de seguridad y datos

- No usar ni modificar la base de datos real del usuario durante spikes.
- No ejecutar migraciones sobre la colección activa.
- No cambiar `printing.id`, `printing.card_id` ni referencias de colección por conveniencia de plataforma.
- Mantener el esquema común, con rutas de almacenamiento locales independientes.
- Backups antes de cualquier migración real, verificados y restaurables.
- No incluir catálogo duplicado en APK si puede instalarse/actualizarse de forma segura como dataset local.
- El catálogo y la colección deben funcionar sin red una vez disponibles localmente.

## 8. Decisiones pendientes de revisión

- Confirmar Tauri 2 como contenedor definitivo después del spike.
- Definir si el núcleo Rust reemplaza completamente FastAPI o si se mantiene un adaptador local para herramientas externas.
- Definir versión mínima Android tras conocer el dispositivo objetivo y evaluar compatibilidad.
- Definir formato/estrategia de actualización del catálogo grande y de imágenes.
- Definir la arquitectura del escáner y modelo de inferencia offline.

## 9. Criterios de aceptación del spike

El spike se considera satisfactorio únicamente si:

1. Se genera APK instalable en dispositivo Android real.
2. Se genera MSI o EXE instalable en Windows.
3. Ambos abren una base SQLite local independiente.
4. Ambos pueden ejecutar una operación de dominio de prueba y conservarla tras reinicio.
5. Las migraciones funcionan sin destruir datos y se prueban sobre DB temporales.
6. Android obtiene preview y frames analizables de cámara.
7. Windows obtiene captura de cámara o documenta limitación concreta de hardware/WebView.
8. No se depende de un servidor externo para consultar y modificar la colección local.

