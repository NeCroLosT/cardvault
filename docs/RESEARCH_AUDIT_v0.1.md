# CARDVAULT
## Auditoría funcional y diseño técnico inicial

**Fecha de revisión:** 30 de diciembre de 2026  
**Objetivo:** construir una aplicación propia que reúna y amplíe las funciones útiles de SetOScan y Sorted, sin suscripciones ni límites artificiales para uso personal.  
**Alcance inicial recomendado:** Yu-Gi-Oh! primero; arquitectura preparada para otros TCG.

---

## 1. Conclusión ejecutiva

SetOScan y Sorted resuelven problemas relacionados, pero no son idénticas:

- **SetOScan** destaca en el flujo específico de Yu-Gi-Oh!: identificar cartas e impresiones, archivadores con página y casilla, cajas y mazos como ubicaciones, seguimiento por expansión, filtros especializados y precios europeos de Cardmarket.
- **Sorted** destaca en una colección digital multi-TCG: escáner individual y masivo, carpetas, listas de deseos, mazos, productos sellados, gráfica de valor de la colección, importación/exportación y navegación unificada entre juegos.
- **CARDVAULT** debería combinar ambos enfoques y mejorar los puntos débiles observados: trabajo sin conexión, menos pasos para añadir lotes a una carpeta, mejor control de impresiones concretas, revisión de resultados inciertos, rendimiento del escáner y preservación/exportación completa de los datos.

No se conoce públicamente el código ni el algoritmo interno exacto de reconocimiento de ninguna de las dos aplicaciones. La descripción técnica de CARDVAULT que sigue es una propuesta de implementación propia, no una afirmación sobre su código privado.

## 2. Auditoría de SetOScan

### 2.1 Escáner

**Comportamiento documentado:**
- Escaneo individual y continuo con la cámara.
- SetOScan indica aproximadamente 0,5 segundos por identificación y unas 3 imágenes analizadas por segundo en modo continuo.
- Puede reconocer cartas dentro de fundas y páginas de archivador. Las cartas muy reflectantes requieren ajustar el ángulo para reducir brillos.
- El sistema intenta identificar la edición. Si no está seguro, muestra las distintas impresiones candidatas.
- No identifica automáticamente la rareza cuando una misma carta aparece con varias rarezas dentro del mismo set: solicita que el usuario seleccione la correcta.
- El idioma se intenta detectar y puede fijarse manualmente mediante filtros.
- Permite restringir previamente el lote por idioma, rareza o edición para reducir ambigüedades.
- Necesita conexión porque la identificación y la sincronización se realizan en sus servidores.

**Lo que no está documentado:** arquitectura de visión artificial, modelo utilizado, método de comparación de imágenes, umbrales de confianza, OCR concreto ni tratamiento interno de los errores.

**Implicación para CARDVAULT:** reproducir el flujo, no copiar su tecnología. El escáner tendrá detección de carta, corrección de perspectiva, lectura de texto/código, búsqueda de candidatos y confirmación cuando no exista suficiente certeza.

### 2.2 Catálogo y búsqueda

- La web declara más de 15.000 cartas catalogadas.
- Filtros anunciados: nombre, tipo, atributo, rareza, estado, idioma y precio.
- La base de datos se describe como TCG, incluyendo exclusivas regionales. La FAQ consultada indica que las impresiones OCG japonesas y asiáticas estaban previstas para más adelante; por tanto, no debe darse por hecho que la cobertura mundial esté completa.
- SetOScan informa que utiliza datos de YGOPRODeck y Yugipedia.

### 2.3 Organización física

- Ubicaciones configurables: archivadores, cajas y mazos.
- Para un archivador, la búsqueda puede devolver página y casilla; para cajas, posición o hueco; para mazos, el mazo correspondiente.
- La ficha de la colección contempla cantidad, idioma, estado y primeras ediciones.
- La vista de archivador permite recorrer páginas y añadir cartas escaneadas.

### 2.4 Sets y estadísticas

- Navegación por expansión.
- Seguimiento de las cartas que faltan para completar un set.
- Seguimiento del progreso de fullsets.
- Valor total de la colección y resaltado de las cartas más valiosas.

### 2.5 Precios

- Fuente declarada: Cardmarket.
- Actualización diaria por carta e impresión.
- Se muestran precio mínimo, tendencia y medias de 1, 7 y 30 días.
- El total de colección se puede calcular usando mínimo, tendencia o media.
- La FAQ advierte que el precio mostrado no refleja actualmente el idioma ni el estado de conservación.
- La página de suscripciones consultada describe Free: 2.000 cartas, 100 escaneos al día, 300 escaneos extra en la primera semana y 5 minutos de escaneo continuo al día; Standard: cartas y escaneos ilimitados, 30 minutos de continuo al día y fluctuaciones de precio; Premium: continuo ilimitado, fluctuaciones, soporte prioritario y acceso anticipado. Los precios publicados en esa página eran 3,99 €/mes para Standard y 9,99 €/mes para Premium, sujetos a cambios.

### 2.6 Importación y exportación

- Importación y exportación de colección mediante CSV y Excel (.xlsx).
- La importación de mazos .ydk aparece con información no totalmente consistente: la web anuncia gestión/importación de mazos, pero la FAQ también indica que la importación de mazos estaba en preparación y la sección de completar mazos figuraba como próxima. Hay que comprobar su estado real dentro de la versión instalada antes de tratarlo como una función plenamente disponible.

## 3. Auditoría de Sorted

### 3.1 Escáner individual y masivo

- Escaneo de una carta cada vez.
- Modo Bulk Scanner: flujo continuo sin pulsar entre cartas.
- Las cartas detectadas se apilan en una cola/revisión y se pueden corregir antes de incorporarlas todas de una vez.
- La ficha de la tienda indica que registra condición, variantes, sets y rarezas.
- No se publica el algoritmo interno, el OCR ni el modelo de reconocimiento.
- En una respuesta pública, el desarrollador explicó que el escáner ajusta su ritmo cuando el teléfono se calienta y que corrigió actividad innecesaria en pantalla de inicio. CARDVAULT debe evitar bucles de cámara permanentes y adaptar la carga a temperatura/batería cuando la plataforma lo permita.

### 3.2 Colección y carpetas

- Una colección unificada para varios TCG: Pokémon, Magic: The Gathering, Yu-Gi-Oh!, One Piece, Lorcana, Flesh and Blood, Riftbound y Gundam según la documentación consultada.
- Carpetas para organizar cartas y productos.
- Ordenación y agrupación por colección/set, rareza, valor, tipo y condición.
- Búsqueda en toda la colección.
- Se anuncian carpetas ilimitadas gratuitas.

### 3.3 Listas de deseos

- Se pueden guardar cartas y productos sellados desde su ficha.
- La lista permite seguir precios y ordenar por valor.
- La ficha de la tienda anuncia acceso al marketplace favorito para comprar.
- El desarrollador anunció que está trabajando en una versión mejorada de la función de amigos/conexión social; no debe contarse como función actual confirmada.

### 3.4 Mazos

- Crear y gestionar varios mazos.
- Construir usando cartas que ya pertenecen a la colección.
- Organizar por formato.
- La ficha de la tienda anuncia gestión de mazos en varios juegos.
- Los comentarios de usuarios consultados notifican fricción al importar y añadir cartas a mazos; CARDVAULT debe incluir importación validada, selección múltiple y explicación precisa de errores.

### 3.5 Precios y valor de colección

- Precios de mercado para cartas y productos sellados.
- Valor agregado de toda la colección.
- Historial de valor en gráfica con rangos desde 7 días hasta todo el tiempo.
- La ficha de App Store habla de precios del marketplace seleccionado.
- No se ha encontrado documentación pública suficiente para afirmar qué proveedor alimenta cada mercado ni qué incluye exactamente el plan Pro.

### 3.6 Productos sellados

- Registro de cajas de sobres, Elite Trainer Boxes, bundles, tins, mazos y otros productos sellados.
- Seguimiento de su valor de mercado junto al de las cartas.
- Filtro por tipo de producto y organización mediante carpetas.

### 3.7 Compartir, importar y exportar

- Importar colecciones de otras aplicaciones o CSV.
- Exportar a CSV o texto.
- Función Share Card para generar una imagen configurable de una carta, variante, acabado, tamaño y opción de incluir precio.

### 3.8 Premium: límite de lo verificable

- La documentación oficial dice que escaneo, gestión de colección y consulta de precios son gratuitas y que existen herramientas extra dentro de la app.
- La App Store estadounidense lista Pro Monthly (3,99 USD) y Pro Yearly (39,99 USD). La ficha española consultada listaba 3,99 € al mes y 44,99 € al año.
- El centro de ayuda público no enumera de forma exhaustiva las ventajas concretas de Pro. Por rigor, no se atribuyen funciones exclusivas concretas sin revisar la pantalla de suscripción dentro de la app.

### 3.9 Limitaciones y aprendizajes observados

En reseñas recientes y respuestas del desarrollador se han mencionado problemas de rendimiento/calentamiento, resultados que confundían algunas variantes o idiomas, cartas nuevas que faltaban en la base, fricción al enviar lotes a carpetas, carga de imágenes y falta de funcionamiento sin conexión. El desarrollador confirmó que Sorted no soportaba modo offline en la respuesta consultada. Son reportes de usuarios, no una tasa de fallos medida, pero sirven como pruebas que CARDVAULT debe superar.

## 4. Tabla de funciones objetivo de CARDVAULT

| Módulo | Función | Comportamiento previsto |
|---|---|---|
| Escáner | Individual | Capturar una carta, detectar sus límites y proponer la impresión exacta. |
| Escáner | Continuo | Detectar varias cartas sin pulsar repetidamente; evitar duplicar una carta que permanezca varios fotogramas. |
| Escáner | Lote | Mantener una cola revisable; corregir variantes y confirmar destino antes de guardar. |
| Escáner | Página de archivador | Detectar múltiples rectángulos de carta dentro de una página y asignar coordenadas. |
| Escáner | Confianza | Mostrar resultado automático solo si supera umbral; de lo contrario, solicitar confirmación. |
| Identidad | Carta canónica | Mantener un registro de la carta como entidad, independiente de su idioma o reimpresión. |
| Identidad | Impresión | Cada set/código/idioma/rareza/edición/región es una impresión separada. |
| Colección | Copias | Registrar cantidad, estado y ubicación para cada grupo de copias idénticas. |
| Colección | Carpetas | Carpetas libres para binder, cajas, mazos, intercambios, venta o categorías propias. |
| Colección | Ubicación física | Archivador → página → bolsillo; caja → separador → hueco; ubicación libre configurable. |
| Colección | Mover cartas | Selección múltiple y mover lote a carpeta/ubicación con una sola operación. |
| Búsqueda | Búsqueda avanzada | Nombre, código de set, passcode, idioma, rareza, edición, condición, tipo, atributo y precio. |
| Sets | Progreso | Ver obtenidas, pendientes, porcentaje, rarezas y variantes por expansión. |
| Mazos | Editor | Main/Extra/Side, cantidades, formatos y validación de lista de prohibidas. |
| Mazos | Colección | Comparar mazo con inventario y mostrar faltantes por impresión o por carta. |
| Mazos | YDK | Importar/exportar .ydk, preservar IDs de carta y pedir impresión preferida al asignar. |
| Wishlist | Objetivos | Añadir cartas/productos, cantidad deseada, prioridad, presupuesto y precio objetivo. |
| Intercambios | Calculadora | Comparar ambos lados con el mismo proveedor, fecha y criterio de precio. |
| Mercado | Precio actual | Mostrar low, trend, average y promedios históricos disponibles con fecha de actualización. |
| Mercado | Gráfica | Guardar una captura diaria y construir historial desde el primer día de uso. |
| Mercado | Alertas | Avisar por debajo/encima de precio objetivo o por variación porcentual. |
| Sellado | Productos | Registrar sobres, displays, cajas, tins, estructuras y otros productos, separado de cartas sueltas. |
| Estadísticas | Colección | Valor, cantidad, duplicados, rarezas, idiomas, sets, evolución y cartas destacadas. |
| Compartir | Ficha visual | Crear imagen de carta/colección con plantilla propia y precio opcional. |
| Datos | Importar | CSV/XLSX con mapeo de columnas, vista previa, deduplicación y errores por fila. |
| Datos | Exportar | CSV completo, XLSX, JSON de respaldo y YDK para mazos. |
| Datos | Respaldo | Copia local versionada y restauración probada. |
| Privacidad | Offline | Ver y editar colección sin internet; sincronización no obligatoria. |
| Multi-TCG | Extensión | Adaptadores por juego; no mezclar modelos específicos de Yu-Gi-Oh! con otros juegos. |

## 5. Cómo implementaríamos el escáner

El método privado de SetOScan/Sorted no es público. Propuesta propia por etapas:

1. **Captura:** cámara con control de enfoque/exposición y resolución ajustable.
2. **Detección:** detectar el contorno de cada carta; en lotes, localizar varios rectángulos por fotograma.
3. **Rectificación:** corregir perspectiva y rotación para obtener un recorte normalizado.
4. **Calidad:** rechazar desenfoque, reflejo excesivo, movimiento o carta demasiado pequeña.
5. **Lectura:** OCR de nombre, set code, número de colección, idioma y textos cortos que ayuden a distinguir la impresión.
6. **Coincidencia visual:** comparar la carta recortada con referencias conocidas mediante embeddings/hashes visuales y un índice de búsqueda.
7. **Resolución de impresión:** combinar código, set, idioma, edición, rareza y similitud visual. No inferir una rareza con seguridad si la diferencia física no es visible.
8. **Confianza:** puntuación explicable. Resultado seguro = candidato preseleccionado; resultado ambiguo = lista de candidatos; no encontrado = alta manual.
9. **Seguimiento de vídeo:** rastrear la misma carta entre fotogramas para no registrarla tres veces.
10. **Revisión por lotes:** apilar detecciones, permitir correcciones rápidas y seleccionar carpeta/ubicación antes de guardar.

### Regla central de precisión

Una carta canónica no identifica por sí sola la impresión física. La base debe separar `Card` de `Printing`. El OCR puede leer un código, pero no debe inventar el código si está tapado o ilegible. La rareza puede ser ambigua incluso después de identificar el set. En esos casos, la intervención humana es una función correcta, no un fallo del programa.

## 6. Fuentes de datos y precios

### 6.1 Catálogo Yu-Gi-Oh!

- YGOPRODeck API v7 proporciona datos de carta, tipos, atributos, arquetipos, listas de sets, códigos de impresión (`set_code`), rareza (`set_rarity`) y códigos de rareza (`set_rarity_code`). La documentación indica que hay que cachear los datos localmente, respeta un límite de 20 solicitudes/segundo y enumera solo inglés, francés, alemán, portugués e italiano en su endpoint lingüístico. Sus imágenes se sirven en inglés.
- SetOScan declara complementar YGOPRODeck con Yugipedia.
- Yugipedia expone una API MediaWiki: pide un User-Agent identificable, recomienda no superar una petición por segundo y solicita caché/actualizaciones incrementales. Su contenido está sujeto a Creative Commons Attribution-ShareAlike salvo indicación distinta; cualquier incorporación debe respetar atribución y compatibilidad de licencia.
- El catálogo oficial de Konami debe emplearse como referencia de verificación, no asumir que por sí solo sea una API abierta de descarga masiva.

### 6.2 Cardmarket

- Cardmarket publica para todos los usuarios archivos descargables de catálogo de productos y guía de precios; su anuncio oficial dice que la guía de precios se actualiza diariamente y el catálogo cuando se añaden nuevas expansiones.
- La documentación actual indica que no se aceptan nuevas solicitudes de acceso a la API. Las credenciales de API dedicadas tampoco deben compartirse con software de terceros.
- Para CARDVAULT, el primer conector viable será importar los ficheros públicos de producto y precio de Yu-Gi-Oh! (juego 3), con validación de fecha/versionado y unión por ID de producto.
- Los datos de guía de precios son una fotografía diaria. CARDVAULT debe conservar sus propias snapshots diarias para crear un gráfico histórico propio. No puede reconstruir años de historial si el fichero importado solo contiene el estado actual y sus promedios 1/7/30 días.
- No se debe mostrar el precio como una tasación exacta de cada copia: idioma, estado, edición y liquidez pueden modificar el valor real. La interfaz mostrará fuente, fecha y limitaciones.
- No se debe hacer scraping agresivo del sitio web ni depender de credenciales de usuario compartidas.

### 6.3 Imágenes y propiedad intelectual

Los nombres, imágenes, símbolos y textos de las cartas pertenecen a sus titulares. YGOPRODeck advierte expresamente que la información gráfica y textual presentada en su web está protegida por derechos de Konami/4K Media, y recomienda almacenar imágenes en caché en vez de hotlinking repetido. Para un proyecto personal local se puede evaluar el uso de fuentes existentes respetando sus instrucciones; antes de distribuir públicamente CARDVAULT, habrá que revisar permisos, atribución y términos de cada fuente, o permitir que el usuario aporte sus propias imágenes.

## 7. Arquitectura propuesta

### Principios

- **Local-first:** la colección y sus cambios no dependen de una cuenta externa ni de internet.
- **Sin límites artificiales:** sin cuotas diarias de escaneo/cartas ni funciones bloqueadas por una suscripción propia.
- **Modular:** los conectores de catálogo/precios no deben contaminar el núcleo de colección.
- **Trazable:** cada dato externo conserva fuente, ID de origen, fecha de consulta y nivel de confianza.
- **Recuperable:** exportación y backup antes que sincronización obligatoria.

### Capas

1. **Frontend:** React + TypeScript + Vite, interfaz adaptable a móvil y escritorio.
2. **Aplicación de escritorio:** Tauri 2 si se prioriza Windows y acceso local a cámara/archivos.
3. **Servicio de dominio:** módulos TypeScript/Python para importación, sincronización y reconocimiento; FastAPI puede servir de puente local cuando aporte valor.
4. **Persistencia:** SQLite para base local; almacenamiento de imágenes en caché; índices de búsqueda.
5. **Escáner:** OpenCV para geometría/calidad, OCR local y modelo visual ONNX para similitud. El hardware disponible determinará si el modelo corre en CPU, GPU o NPU.
6. **Conectores:** adaptadores independientes para YGOPRODeck, Yugipedia, Cardmarket y futuras fuentes.
7. **Sincronización futura:** opcional, con cifrado y resolución de conflictos; no necesaria para la primera versión.

### Modelo de datos esencial

- `game`: juego/TCG.
- `card`: entidad canónica, ID externo, nombres por idioma, tipo y propiedades.
- `printing`: impresión concreta, código, set, número, idioma, región, rareza, rareza física, edición, fecha y fuente.
- `artwork`: imagen/referencia de arte y procedencia.
- `collection_item`: impresión poseída, cantidad, condición, acabado y notas.
- `storage_location`: archivador, caja, deckbox, carpeta y jerarquía.
- `storage_slot`: página, bolsillo, separador o hueco.
- `folder`: carpeta virtual para clasificación libre.
- `deck` / `deck_card`: mazos, secciones y cantidades.
- `wishlist_item`: objetivos, cantidades y precio objetivo.
- `sealed_product`: productos sellados y sus variantes.
- `price_snapshot`: fuente, producto, divisa, low, trend, average, avg1/7/30 y timestamp.
- `scan_session` / `scan_detection`: sesiones, candidatos, confianza, correcciones y resultado final.
- `data_source_record`: trazabilidad, fecha, versión y estado de verificación.

## 8. Fases de desarrollo

### Fase 0 — Preparación
- Crear repositorio y estructura de la aplicación.
- Definir plataforma objetivo y mecanismo de cámara.
- Crear base SQLite y migraciones.
- Importar una muestra del catálogo y validar el modelo `Card` / `Printing`.

### Fase 1 — Colección manual funcional
- Buscador.
- Ficha de carta/impresión.
- Añadir, editar, duplicar, mover y eliminar copias.
- Carpetas y ubicaciones físicas.
- CSV/XLSX y backup.

### Fase 2 — Sets y mazos
- Progreso por expansión/impresión.
- Wishlist e intercambios.
- Importación/exportación YDK.
- Comparador de mazos contra inventario.

### Fase 3 — Escáner
- Primero captura individual y confirmación.
- Después cámara continua y cola de revisión.
- Después detección de varias cartas en un archivador/página.
- Añadir pruebas de reflejos, fundas, rotación, recortes y cartas similares.

### Fase 4 — Precios
- Importar catálogo de productos de Cardmarket.
- Importar guía diaria de precios.
- Resolver mapeo `printing` ↔ `idProduct`.
- Guardar snapshots y generar gráficas.
- Alertas y calculadora de intercambios.

### Fase 5 — Sellados y multi-TCG
- Productos sellados.
- Abstracción genérica de juegos.
- Nuevos conectores de catálogo y precio.

## 9. Criterios de aceptación antes de considerar una función terminada

- No se duplica una carta por cada fotograma del vídeo.
- Toda impresión que no pueda identificarse inequívocamente queda pendiente de confirmación.
- Se puede guardar el mismo nombre de carta en diferentes impresiones, idiomas, rarezas y ediciones sin mezclar datos.
- Mover 50 cartas a una carpeta/ubicación requiere una sola operación de lote.
- La búsqueda devuelve ubicación física exacta cuando existe.
- El progreso por set diferencia cartas únicas de impresiones concretas.
- Los mazos importados no pierden cartas desconocidas: se registran como errores recuperables.
- Los precios muestran moneda, fuente y fecha; una ausencia de precio no se convierte en cero.
- Un fallo de red no impide abrir ni editar la colección local.
- Exportar y restaurar una copia de seguridad reproduce la colección y ubicaciones.
- El escáner no mantiene la cámara/procesador activos cuando no se usa.

## 10. Pendientes que requieren comprobación práctica

1. Ver en la versión instalada de Sorted qué incluye exactamente Pro/Premium; su ayuda pública no desglosa sus ventajas.
2. Probar escaneo real de SetOScan y Sorted con cartas españolas, primeras ediciones, raridades brillantes, fundas, páginas de archivador y cartas con códigos parecidos.
3. Comprobar qué flujo exacto usa Sorted para seleccionar carpeta al añadir una tanda y si la versión actual ya corrige la fricción indicada en reseñas antiguas.
4. Comprobar la disponibilidad real de la importación YDK y el gestor de mazos actual de SetOScan.
5. Medir cobertura de impresiones TCG/OCG y regiones en cada fuente; ninguna fuente por sí sola debe declararse catálogo mundial completo.
6. Revisar licencias de datos e imágenes antes de distribuir la aplicación a otras personas.

---

## Fuentes consultadas

- SetOScan, funciones y planes: https://setoscan.fr/es
- SetOScan, FAQ: https://setoscan.fr/es/faq
- Sorted, web oficial: https://www.tcgsorted.com/
- Sorted, centro de ayuda: https://www.tcgsorted.com/help
- Sorted, Google Play: https://play.google.com/store/apps/details?id=com.ccc.tcgsorted
- Sorted, App Store: https://apps.apple.com/us/app/sorted-tcg-collection-manager/id6756323940
- YGOPRODeck API v7: https://ygoprodeck.com/api-guide/
- Yugipedia API: https://yugipedia.com/wiki/API
- Cardmarket, anuncio de catálogos y guías descargables: https://news.cardmarket.com/en/Magic/were-making-the-price-guide-and-product-catalogue-available-for-download
- Cardmarket, API y restricciones de acceso: https://help.cardmarket.com/de/cardmarket-api
- Cardmarket, documentación de acceso API: https://apiv2.cardmarket.com/ws/documentation/API:Auth_Overview
