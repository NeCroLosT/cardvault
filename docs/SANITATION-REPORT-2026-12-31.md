# CARDVAULT · Informe de saneamiento técnico

Fecha de intervención: 31-12-2026  
Versión de aplicación observada: 0.3.1  
ZIP de referencia: `cardvault(2).zip`  
SHA-256: `f820688d732a7c315377b0f6d160e124fe1b006c853ec4f9b29e13fe9fb0ac8e`

## 1. Resultado ejecutivo

Se preparó un conjunto acotado de cinco archivos para corregir riesgos confirmados sin tocar catálogo, esquema SQLite, registros personales ni el importador. Los cambios se aplicaron y probaron únicamente en una copia de trabajo aislada. El ZIP de entrada y el repositorio local del usuario permanecen intactos.

## 2. Cambios realizados

| Archivo | Cambio | Motivo |
|---|---|---|
| `apps/api/main.py` | Sanitización de valores CSV de texto con prefijo de fórmula; exportación incremental por fila | Mitigar CSV formula injection y evitar acumular todo el resultado en memoria |
| `tests/test_api.py` | Nueva prueba de regresión con `=`, `+`, `-` y `@` en campos exportados | Evitar reaparición de CSV-01 |
| `scripts/Start-CARDVAULT.ps1` | Validación efectiva de `sys.version_info >= (3, 11)` | El mensaje exigía Python 3.11+, pero antes solo comprobaba que existiese `python` |
| `Install-CARDVAULT.ps1` | Exclusión explícita `.env.*` | Evitar copiar configuraciones locales de entorno al instalar desde una carpeta fuente |
| `docs/STATUS.md` | Actualización de fecha, exportación y número de pruebas | Corregir estado documental obsoleto |

La neutralización CSV añade un apóstrofo inicial a cadenas que, tras espacios o caracteres de control iniciales, comienzan por `=`, `+`, `-` o `@`. Los números se conservan como números. La exportación usa un cursor SQLite y emite una cabecera y una fila por iteración.

## 3. Pruebas ejecutadas

| Prueba | Resultado |
|---|---|
| Integridad ZIP (`ZipFile.testzip`) | PASS, sin entradas corruptas |
| Suite API sobre copia aislada | 31 passed |
| Compilación bytecode Python (`compileall`) | PASS |
| `pip check` del entorno general de ejecución | WARN, conflicto ajeno al proyecto: `moviepy 2.2.1` requiere `pillow<12`, pero el entorno tiene `pillow 12.3.0` |
| `npm ci` | No completó dentro del límite de ejecución; no se declara build frontend verificado |
| Scripts PowerShell | No ejecutables en este entorno Linux; requieren validación en Windows |

No se ejecutó el importador completo, no se aplicaron migraciones, no se accedió a la base de datos real y no se modificó `catalog_importer.py`.

## 4. Problemas abiertos

1. **Importación CSV no implementada.** Sigue fuera de alcance de esta intervención y necesita contrato de importación, vista previa, validación por filas, gestión de duplicados y rollback.
2. **Paginación de colección ausente.** `GET /api/collection` devuelve el inventario completo. Debe diseñarse una respuesta paginada coordinada con frontend.
3. **Autenticación inexistente.** La API está limitada a loopback y CORS no constituye autenticación. Android o acceso por LAN requieren diseño de identidad, permisos y transporte seguro antes de exponerla.
4. **`/api/health` revela la ruta absoluta de la base de datos.** No es una exposición remota en el modo loopback actual, pero se recomienda devolver un estado opaco o restringir el detalle a diagnóstico local.
5. **`PRAGMA journal_mode=WAL` se ejecuta en cada conexión.** Conviene mover la configuración a inicialización controlada y medir concurrencia/arranque antes de cambiarlo.
6. **Búsqueda frontend sin debounce/abort de red.** El control de respuesta obsoleta no cancela solicitudes ya enviadas; revisar con Arquitectura/UX.
7. **Etiqueta fija “UNVERIFIED DEMO PRINTING” en el modal.** No representa correctamente impresiones reales cuando el catálogo YGJSON está importado; requiere ajuste de estado visual y pruebas.
8. **Auditoría de dependencias no cerrada.** `npm audit` y `pip-audit` no se pudieron completar con garantías de red en esta ejecución.
9. **Build frontend y scripts Windows pendientes de validación en Windows.** La instalación de npm en este entorno no terminó y PowerShell no está disponible.
10. **Retención/rotación de backups.** Existe copia y restauración, pero no se verificó una política automática de retención.

## 5. Estado técnico actual

La suite API de esta copia pasa 31/31. Los cambios propuestos no alteran esquema ni contratos JSON de colección. El export CSV cambia intencionadamente la representación de texto potencialmente peligroso para proteger hojas de cálculo; el apóstrofo forma parte del contenido CSV y los consumidores que no sean hojas de cálculo deberán tenerlo en cuenta.

No se puede declarar CARDVAULT listo para producción ni para distribución nativa. Se considera una base de desarrollo más segura para continuar el trabajo coordinado, condicionada a la verificación Windows y al tratamiento de los riesgos abiertos anteriores.

## 6. Dependencias y avisos para Arquitectura e Integración Técnica

- No hay cambios en `requirements.txt`, `requirements-dev.txt`, `package.json` ni `package-lock.json`.
- No hay migraciones ni cambios en `database/schema.sql`.
- No hay cambios en `apps/api/catalog_importer.py` ni en el formato de los registros importados.
- La exportación CSV ahora protege las celdas textuales. Si otro departamento crea una importación CSV, debe mantener separación entre validación de datos y neutralización para hojas de cálculo; no debe asumir que el apóstrofo de exportación es parte del dato canónico.
- La API sigue siendo local/loopback. No exponerla a Android por red hasta acordar autenticación, emparejamiento, autorización, CORS/orígenes y estrategia de sincronización.
- La paginación de colección debe acordarse con frontend antes de cambiar la respuesta de `/api/collection`.
- La base SQLite y sus migraciones permanecen bajo el control de Catálogo y Datos / Arquitectura; este paquete no las modifica.

## 7. Aplicación automatizada

Usar `Apply-CARDVAULT-Sanitation.ps1` y seguir `README.md`. El script valida hashes previos y posteriores, realiza backup y revierte los archivos si falla la aplicación. Si los hashes de destino no coinciden con la copia auditada, se detiene sin sobrescribir trabajo local.
