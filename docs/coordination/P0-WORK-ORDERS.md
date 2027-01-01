# CARDVAULT · Órdenes de trabajo P0 · Multiplataforma

**Emite:** 00 · Dirección General y Coordinación  
**Fecha:** 2027-01-01  
**Base examinada:** `main` · `15f9fb86f29667bd37cd79c232a254a45e856630`  
**ADR:** ADR-0001 · Tauri 2 Android + Windows (aceptación condicionada)  
**Objetivo:** cerrar viabilidad, contratos y riesgos para iniciar P1 sin bloquear tareas independientes.

## Instrucciones comunes

- Consultar `docs/PLATFORM-STRATEGY.md`, la ADR-0001 y el informe de OPHION.
- Trabajar sobre la base de commit indicada, no asumir que ramas de propuesta ya están fusionadas.
- Esta fase es de inventario, investigación y spikes aislados. No modificar la base real, no migrar datos y no reemplazar FastAPI.
- Cada departamento debe distinguir: comprobado, revisión estática, hipótesis y no ejecutado.
- No duplicar informes completos. Entregar un informe conciso y enlazable.
- No esperar a otros departamentos para tareas independientes.
- Antes de añadir dependencias, comprobar compatibilidad de versiones y licencia.
- No abrir PRs de implementación hasta que 06 y Dirección hayan cerrado los contratos afectados.

## 06 · Arquitectura e Integración Técnica (OPHION)

**Prioridad de coordinación.** Consolidar la propuesta en una arquitectura verificable.

Entregar:
1. Diagrama de capas y límites del núcleo Rust, servicios de aplicación, adaptador SQLite, Tauri y UI.
2. Contrato tipado React ↔ Tauri commands/events, con errores, serialización, versionado y límites de payload.
3. Política de una sola autoridad de escritura SQLite durante cada etapa.
4. Estrategia de convivencia y retirada gradual de FastAPI, sin dos escritores activos.
5. Contrato de migraciones común y gestión de `schema_version`.
6. Matriz de plugins Tauri 2 por Android y Windows, versiones y limitaciones.
7. Decisiones que requieren Dirección, con recomendación y consecuencias.
8. Propuesta de ADR revisada, sin modificar código.

No asumir que el plugin SQL debe ser la autoridad: justificar si se recomienda repositorio SQLite propio en Rust o plugin SQL y explicar transacciones, migraciones y pruebas.

## 07 · Backend y Servicios

Inventariar la API y su dependencia real de SQLite.

Entregar:
1. Lista de endpoints, casos de uso, modelos Pydantic y tablas afectadas.
2. Identificar operaciones de escritura, transacciones, lógica de dominio y dependencias Python.
3. Clasificar cada caso de uso: portar a Rust, mantener como ETL/servicio de mantenimiento o retirar después.
4. Contratos de entrada/salida propuestos independientes de FastAPI.
5. Plan de pruebas contractuales para comparar FastAPI y Rust sobre DB temporales.
6. Recomendación de secuencia para trasladar autoridad de escritura.
7. Señalar riesgos de datos y operaciones que requieren atomicidad.

No portar ni cambiar código en esta fase. No ejecutar contra la DB real.

## 04 · Aplicaciones e Interfaz

Inventariar la UI existente y preparar la estrategia responsive.

Entregar:
1. Mapa de pantallas, flujos y componentes existentes frente a los previstos.
2. Dependencias de la UI respecto a REST, almacenamiento local, archivos y navegador.
3. Propuesta de adaptador de plataforma para que React no dependa directamente de Tauri ni FastAPI.
4. Flujos táctiles Android y escritorio Windows.
5. Identificar funcionalidades que pueden ser comunes y las que requieren adaptación.
6. Propuesta de estructura de carpetas incremental que no obligue a reescribir App.tsx de golpe.
7. Criterios de accesibilidad, navegación y estados offline.

No rediseñar ni reescribir pantallas todavía.

## 08 · Escáner e Inteligencia Artificial

Investigar y diseñar el pipeline de captura multiplataforma.

Entregar:
1. Spike técnico Android: Tauri plugin Kotlin + CameraX Preview, ImageAnalysis e ImageCapture.
2. Evaluación de Android API mínima y compatibilidad con Nubia Z60S Pro Android 15.
3. Política de resolución, orientación, rotación, enfoque, zoom, exposición, flash y lifecycle.
4. Diseño de pipeline para no transferir frames completos continuamente a JavaScript.
5. Contrato neutral de candidatos: carta, impresión, evidencia, confianza, recorte y estado de confirmación.
6. Estrategia de escaneo individual, continuo y masivo/página.
7. Windows: evaluar getUserMedia en WebView2 y alternativa MediaCapture, con pruebas reales si el entorno lo permite.
8. Limitaciones de MuMuPlayer y plan de pruebas con cámara virtual.

No implementar reconocimiento automático ni confirmar impresiones ambiguas en P0.

## 05 · Calidad y Pruebas

Definir la estrategia de calidad multiplataforma.

Entregar:
1. Matriz de pruebas común de dominio para Android y Windows.
2. Pruebas de migraciones en DB temporales.
3. Pruebas de persistencia tras cierre/reinicio y funcionamiento offline.
4. Pruebas de integridad: card/printing/collection_item, precio/moneda/notas/estado/ubicación/bolsillo.
5. Pruebas contractuales FastAPI/Rust.
6. Matriz de dispositivo: Nubia Z60S Pro Android 15, MuMuPlayer y Windows.
7. Qué puede automatizarse en CI y qué requiere dispositivo físico.
8. Criterios de aceptación para P1.

No modificar código ni datos.

## 09 · Infraestructura y Distribución

Preparar la viabilidad de builds reproducibles.

Entregar:
1. Toolchain exacta para Tauri 2 Android y Windows, versiones compatibles.
2. Requisitos Windows: Rust targets, Visual Studio Build Tools, WebView2 y herramientas Tauri.
3. Requisitos Android: JDK, Android SDK, NDK, Gradle/Android Studio y variables.
4. Comandos reproducibles para debug APK y release APK; MSI/EXE Windows.
5. Estrategia de firma y almacenamiento seguro de claves, sin secretos en Git.
6. Tamaño esperado y artefactos generados; exclusiones .gitignore.
7. Plan de CI y cachés para evitar consumir almacenamiento innecesariamente.
8. Procedimiento de instalación y actualización de prueba.

No instalar toolchains en el equipo de Phantom ni modificar workflows todavía.

## 01 · Auditoría y Saneamiento Técnico

Revisar los riesgos de adoptar Tauri y Rust.

Entregar:
1. Inventario de dependencias y licencias relevantes.
2. Riesgos de permisos Android, almacenamiento, cámara y archivos.
3. Riesgos de seguridad del bridge React/Tauri y comandos expuestos.
4. Política de secretos y firma.
5. Política de almacenamiento y limpieza de artefactos de build/cachés.
6. Comprobaciones de supply chain y reproducibilidad.
7. Recomendaciones P0/P1 clasificadas por severidad.

No borrar archivos, no cambiar dependencias y no ejecutar limpieza automática.

## 00 · Dirección General

Consolidará los informes, resolverá contradicciones de producto, priorizará y publicará la decisión P0. Se mantiene la responsabilidad de coordinación en Dirección; Phantom no debe actuar como mensajero técnico salvo que una conversación independiente requiera trasladar una orden.

## Formato de entrega obligatorio

```md
# P0 · [Departamento] · Informe
- Commit/base revisada:
- Estado:
- Hallazgos comprobados:
- Revisión estática/inferencias:
- Recomendación:
- Dependencias:
- Riesgos:
- Pruebas ejecutadas:
- Pruebas no ejecutadas:
- Decisiones requeridas:
- Próximo paso:
```

## Criterio de cierre P0

Dirección no cerrará P0 hasta disponer de:
- arquitectura y contratos coherentes;
- una estrategia de autoridad SQLite sin doble escritura;
- inventario FastAPI y plan de paridad;
- cámara Android y Windows evaluadas;
- matriz QA;
- toolchain reproducible;
- revisión de seguridad y almacenamiento;
- criterios claros para el primer shell instalable.

**P0 no autoriza migraciones, cambios en la base real ni eliminación de FastAPI.**
