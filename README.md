# Proyecto final CEIA

Sistema de perfilado y recomendación híbrida para retail, con transfer learning desde Amazon Reviews'23, pensado como herramienta de un agente conversacional.

- [Workflow y convenciones](agents/WORKFLOW.md)
- [Specs de las máquinas](agents/SYSTEM_SPECS.md)

La fuente de verdad de la planificación es `charter.tex`, en el repo `Planificacion-AGILE`. Si cambia el plan, hay que actualizar este README.

## Product backlog

| Épica | HU | Prioridad | SP | Historia |
|---|---|---|---:|---|
| 1. Perfilado de usuarios | [HU1](#hu1) | Alta | 8 | Como responsable del proyecto, quiero calcular las variables RFM (recencia, frecuencia, valor monetario) de cada usuario a partir de sus reseñas para poder clasificarlo según su comportamiento de consumo. |
| 1. Perfilado de usuarios | [HU2](#hu2) | Media | 5 | Como responsable del proyecto, quiero enriquecer el perfil RFM con atributos de comportamiento adicionales. Por ejemplo, categorías más frecuentes, o recencia por categoría para mejorar la calidad de la segmentación. |
| 2. Motor de recomendación híbrido | [HU3](#hu3) | Alta | 13 | Como agente conversacional, quiero recibir un ranking de ítems que combine señales colaborativas, de contenido y de co-compra, para poder ofrecer recomendaciones más relevantes que con un solo enfoque aislado. |
| 2. Motor de recomendación híbrido | [HU4](#hu4) | Media | 5 | Como agente conversacional, quiero recibir un score de confianza junto con cada recomendación, para poder decidir cuándo mostrarla u ofrecer alternativas. |
| 3. Transfer learning entre modelos | [HU5](#hu5) | Alta | 13 | Como responsable del proyecto, quiero entrenar un modelo sobre el dataset Amazon Reviews'23 para contar con una base amplia de productos y perfiles de usuario. |
| 3. Transfer learning entre modelos | [HU6](#hu6) | Alta | 13 | Como responsable del proyecto, quiero ajustar un modelo dedicado a partir del pre entrenado sobre un dataset más acotado para validar que se pueden lograr buenas recomendaciones con menos datos. |
| 4. Exposición vía API y prueba de concepto | [HU7](#hu7) | Alta | 8 | Como agente conversacional, quiero consultar `get_profile(user)` y `recommend(context)` a través de un contrato de API estable para poder recomendar productos sin conocer el detalle interno del motor. |
| 4. Exposición vía API y prueba de concepto | [HU8](#hu8) | Media | 8 | Como usuario final, quiero recibir recomendaciones de productos dentro de una conversación de compra simulada para validar que el sistema funciona de punta a punta. |

## Criterios de aceptación

### HU1

- Para todo usuario con al menos una reseña, se calculan recencia, frecuencia y valor monetario sin valores nulos.
- Los tres valores se normalizan en una escala común y el cálculo es reproducible ante los mismos datos de entrada.
- El usuario queda asignado a un segmento RFM discreto y documentado. Por ejemplo, "cliente valioso", "cliente en riesgo" o "cliente nuevo".

El criterio de éxito será que al menos el 80% de los usuarios con reseñas registradas queda correctamente segmentado, sin valores nulos ni indefinidos.

### HU2

- El perfil incluye al menos dos atributos de comportamiento adicionales a RFM.
- Dichos atributos no duplican información ya cubierta por RFM.
- Se documenta el criterio de selección y el rango de valores esperado de cada atributo.

El criterio de éxito será que los atributos adicionales mejoren la separación entre segmentos respecto de usar solo RFM. Por ejemplo, mayor distancia o cohesión entre clústers.

### HU3

- Dado un perfil de usuario, se devuelve un ranking de al menos N ítems combinando las tres señales.
- Cada ítem recomendado incluye la traza de qué señal(es) contribuyeron a su score.
- El ranking no repite ítems ya comprados o reseñados por el usuario, salvo que se solicite explícitamente.

El criterio de éxito será que el ranking híbrido obtenga una métrica de calidad superior a la de cualquiera de las tres señales evaluadas de forma aislada. Por ejemplo, mejor precisión de clasificación (precision@10) o mejor NDCG@10.

### HU4

- Cada recomendación devuelta incluye un score de confianza numérico en un rango definido. Un buen rango es [0,1] ya que está normalizado y facilita comparar recomendaciones entre sí.
- El score decrece de forma consistente ante menor evidencia disponible, como sería en el caso de un usuario nuevo.
- Existe un umbral configurable por debajo del que la recomendación puede omitirse.

El criterio de éxito será que aplicar el umbral de confianza reduzca la proporción de recomendaciones de baja relevancia sin descartar más del 20% de las recomendaciones totales.

### HU5

- Se documenta la muestra de Amazon Reviews'23 utilizada (tamaño, categorías, período).
- Se reporta al menos una métrica de calidad sobre un conjunto de validación.
- El modelo y sus artefactos (pesos, features) quedan versionados y son reutilizables por el modelo dedicado.

El criterio de éxito será que el modelo pre entrenado supere a un baseline aleatorio o de popularidad en la métrica de calidad reportada sobre el conjunto de validación.

### HU6

- Se declara explícitamente el dataset acotado utilizado para el ajuste.
- Se compara al menos una métrica de calidad entre el modelo dedicado y una alternativa entrenada desde cero.
- El proceso de ajuste es reproducible sobre el mismo dataset acotado.

El criterio de éxito será que el modelo dedicado iguale o supere la métrica de calidad del modelo entrenado desde cero, usando el mismo dataset acotado, lo que validaría la ganancia del transfer learning.

### HU7

- `get_profile(user)` responde en un formato de contrato documentado.
- `recommend(context)` responde un ranking en formato documentado dentro de un tiempo inferior a 2 segundos en la prueba de concepto.
- Ambos contratos se mantienen estables ante cambios internos del motor, y se versionan si cambian.

El criterio de éxito será que el 100% de las pruebas realizadas completen el ciclo `get_profile` → `recommend` sin errores y dentro del tiempo de respuesta acotado.

### HU8

- Un usuario simulado recibe al menos una recomendación dentro de una conversación con el agente.
- El flujo de punta a punta queda documentado con al menos un ejemplo registrado.
- Se documentan al menos dos casos límite, como un usuario nuevo o un ítem sin metadata, y cómo los maneja la prueba de concepto.

El criterio de éxito será que al menos una conversación simulada de punta a punta concluya con una recomendación mostrada al usuario, incluyendo el manejo correcto de los casos límite documentados.

## Sprints

El sprint 0 es la planificación; los sprints 1 a 10 duran dos semanas. Total: 600 h (354 técnicas y 246 no técnicas).

| Sprint | Fechas | Técnicas | No técnicas | Total | HU |
|---|---|---:|---:|---:|---|
| [Sprint 0](#sprint-0) | 25/08/2026 a 13/10/2026 | 0 h | 60 h | 60 h | — |
| [Sprint 1](#sprint-1) | 14/10/2026 a 27/10/2026 | 34 h | 20 h | 54 h | HU1, HU2 |
| [Sprint 2](#sprint-2) | 28/10/2026 a 10/11/2026 | 38 h | 16 h | 54 h | HU1, HU2 |
| [Sprint 3](#sprint-3) | 11/11/2026 a 24/11/2026 | 30 h | 24 h | 54 h | HU2, HU3 |
| [Sprint 4](#sprint-4) | 25/11/2026 a 08/12/2026 | 32 h | 22 h | 54 h | HU3 |
| [Sprint 5](#sprint-5) | 09/12/2026 a 22/12/2026 | 34 h | 20 h | 54 h | HU3, HU4 |
| [Sprint 6](#sprint-6) | 23/12/2026 a 05/01/2027 | 38 h | 16 h | 54 h | HU4, HU5 |
| [Sprint 7](#sprint-7) | 06/01/2027 a 19/01/2027 | 38 h | 16 h | 54 h | HU5, HU6, HU7 |
| [Sprint 8](#sprint-8) | 20/01/2027 a 02/02/2027 | 36 h | 18 h | 54 h | HU6 |
| [Sprint 9](#sprint-9) | 03/02/2027 a 16/02/2027 | 34 h | 20 h | 54 h | HU6, HU7, HU8 |
| [Sprint 10](#sprint-10) | 17/02/2027 a 02/03/2027 | 40 h | 14 h | 54 h | HU7, HU8 |

### Hitos y ceremonias

- Entrega del plan de proyecto: 13/10/2026.
- Al cierre de cada sprint: sprint review, retrospectiva y reunión con el tutor.
- Fin del sprint 10: 02/03/2027. El margen hasta la defensa se reserva para la revisión final de la memoria.
- Defensa pública: abril de 2027.

## Tareas por sprint

Las horas son las planificadas (las técnicas ya incluyen el doble de la estimación del desglose). El avance se sigue en el tracker de `Planificacion-AGILE` (`tracker/`).

### Sprint 0

25/08/2026 a 13/10/2026 · 60 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| Planificación | Definir el alcance del proyecto | 8 h |
| Planificación | Elaborar el cronograma | 7 h |
| Planificación | Redactar la descripción, los interesados, el propósito, el alcance y los supuestos del plan | 8 h |
| Planificación | Redactar el product backlog y los criterios de aceptación del plan | 8 h |
| Planificación | Redactar las fases de CRISP-DM y el desglose de tareas del plan | 7 h |
| Planificación | Redactar la planificación de sprints, el diagrama de Gantt, la gobernanza de datos y la gestión de riesgos del plan | 7 h |
| Planificación | Reunión con el tutor y el cliente | 5 h |
| Planificación | Ajustar las secciones 1 a 9 del plan según las devoluciones | 5 h |
| Planificación | Ajustar las secciones 10 a 15 del plan según las devoluciones | 5 h |

### Sprint 1

14/10/2026 a 27/10/2026 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU1 | Realizar un análisis exploratorio de datos (EDA) sobre las reseñas del dataset, para entender distribución, calidad y cobertura por usuario | 8 h |
| HU1 | Extraer y limpiar la fecha de reseña, el rating o monto, y el producto de cada reseña por usuario | 8 h |
| HU1 | Calcular recencia y frecuencia por usuario | 6 h |
| HU1 | Calcular valor monetario (o proxy, dado que el dataset son reseñas) por usuario | 6 h |
| HU2 | Explorar candidatos de atributos de comportamiento adicionales, como categorías frecuentes, recencia por categoría y diversidad de compra | 6 h |
| Documentación | Redactar la introducción de la memoria | 8 h |
| Documentación | Redactar el contexto de la memoria | 8 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 2

28/10/2026 a 10/11/2026 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU1 | Detectar y tratar outliers en las variables RFM (usuarios con actividad atípica) | 8 h |
| HU1 | Normalizar las tres variables en una escala común y validar reproducibilidad | 6 h |
| HU1 | Definir umbrales/quantiles de segmentación RFM y documentar los segmentos resultantes | 8 h |
| HU2 | Diseñar el modelo de datos (esquema) del objeto "perfil de usuario", integrando las variables RFM y los atributos seleccionados | 8 h |
| HU2 | Calcular los atributos seleccionados por usuario | 8 h |
| Documentación | Redactar la descripción del dataset en la memoria | 6 h |
| Documentación | Redactar el cálculo y la segmentación RFM en la memoria | 6 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 3

11/11/2026 a 24/11/2026 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU2 | Validar, mediante un análisis de correlación y redundancia, que los nuevos atributos no dupliquen información ya cubierta por RFM | 6 h |
| HU2 | Integrar los atributos calculados en el objeto perfil de usuario y documentar su rango esperado | 6 h |
| HU3 | Realizar un EDA de ítems y de interacciones (compras/co-compra) para dimensionar sparsity y cobertura de metadata | 8 h |
| HU3 | Diseñar el esquema de salida del recomendador (ranking, score, señales que contribuyeron a cada ítem) | 6 h |
| HU3 | Filtrar del ranking final los ítems ya comprados/reseñados por el usuario, salvo pedido explícito | 4 h |
| Documentación | Redactar los atributos de comportamiento del perfil en la memoria | 6 h |
| Documentación | Redactar la integración y la validación del perfil de usuario en la memoria | 6 h |
| Contingencia | Buffer para desvíos del sprint | 8 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 4

25/11/2026 a 08/12/2026 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU3 | Explorar enfoques de filtrado colaborativo y preparar la matriz de interacciones usuario-ítem | 8 h |
| HU3 | Entrenar un modelo de filtrado colaborativo que aprenda afinidades usuario-ítem a partir del historial de reseñas | 8 h |
| HU3 | Construir la representación de cada ítem a partir de su categoría, sus atributos y su descripción | 8 h |
| HU3 | Calcular la similitud entre ítems y generar la señal de contenido | 8 h |
| Documentación | Documentar técnicamente la señal colaborativa | 5 h |
| Documentación | Documentar técnicamente la señal de contenido | 5 h |
| Contingencia | Buffer para desvíos del sprint | 8 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 5

09/12/2026 a 22/12/2026 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU3 | Procesar la tabla de co-compra para identificar qué ítems suelen comprarse juntos | 6 h |
| HU3 | Construir la señal de co-compra a partir de esos pares de ítems | 6 h |
| HU3 | Diseñar un modelo dedicado (ranker) que combine las tres señales en un único score de recomendación | 8 h |
| HU3 | Entrenar y validar el ranker | 8 h |
| HU4 | Definir qué señales de evidencia disponible se usan para estimar la confianza, como la cantidad de señales activas, la cobertura de datos o el cold-start | 6 h |
| Documentación | Redactar las señales del recomendador híbrido en la memoria | 8 h |
| Documentación | Redactar el ranker y la combinación de señales en la memoria | 8 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 6

23/12/2026 a 05/01/2027 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU4 | Diseñar la fórmula o heurística de score de confianza en función de esas señales | 6 h |
| HU4 | Implementar el cálculo del score y exponerlo junto con cada recomendación | 6 h |
| HU4 | Definir y calibrar un umbral configurable por debajo del que la recomendación se omite o se reemplaza por un fallback | 8 h |
| HU5 | Consolidar el perfilador (HU1/HU2) y el recomendador híbrido (HU3/HU4), entrenados sobre Amazon Reviews'23, como un único artefacto "modelo pre entrenado" | 8 h |
| HU5 | Definir la métrica de calidad y el conjunto de validación para evaluar el modelo pre entrenado | 4 h |
| HU5 | Evaluar el modelo pre entrenado de punta a punta (perfilado + recomendación) sobre el conjunto de validación | 6 h |
| Documentación | Documentar el pre entrenamiento | 6 h |
| Documentación | Documentar la evaluación del modelo pre entrenado | 6 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 7

06/01/2027 a 19/01/2027 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU5 | Versionar y persistir los artefactos del modelo pre entrenado para que el modelo dedicado (HU6) pueda reutilizarlos | 6 h |
| HU6 | Relevar candidatos de datasets más acotados, con menor volumen o riqueza de atributos | 6 h |
| HU6 | Seleccionar y preparar el dataset acotado para el ajuste | 6 h |
| HU6 | Definir el alcance del modelo dedicado: qué componentes del pre entrenado se reutilizan y cuáles se reentrenan/ajustan | 8 h |
| HU7 | Diseñar y documentar el contrato de `get_profile(user)` (esquema de entrada/salida) | 6 h |
| HU7 | Diseñar y documentar el contrato de `recommend(context)` (esquema de entrada/salida) | 6 h |
| Contingencia | Buffer para desvíos de las tareas de HU5 y HU6 | 6 h |
| Contingencia | Buffer para desvíos de las tareas de HU7 | 6 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 8

20/01/2027 a 02/02/2027 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU6 | Preparar el ajuste del modelo dedicado, fijando los componentes reutilizados y configurando los que se reentrenan | 8 h |
| HU6 | Ajustar el modelo dedicado a partir del pre entrenado (fine-tuning / transfer learning) sobre el dataset acotado | 8 h |
| HU6 | Entrenar un modelo de referencia desde cero sobre el mismo dataset acotado, como línea base de comparación | 8 h |
| HU6 | Ajustar los hiperparámetros del modelo de referencia | 4 h |
| HU6 | Comparar las métricas de calidad entre el modelo dedicado y el modelo entrenado desde cero, y documentar la diferencia | 8 h |
| Documentación | Redactar el enfoque y el ajuste del modelo dedicado en la memoria | 7 h |
| Documentación | Redactar la comparación contra el modelo de referencia en la memoria | 7 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 9

03/02/2027 a 16/02/2027 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU6 | Validar que el proceso de ajuste es reproducible sobre el mismo dataset acotado | 6 h |
| HU7 | Implementar el endpoint `get_profile(user)` sobre el perfilador | 8 h |
| HU7 | Implementar el endpoint `recommend(context)` sobre el recomendador | 8 h |
| HU7 | Definir una estrategia de versionado del contrato ante cambios internos del motor | 6 h |
| HU8 | Diseñar el flujo conversacional básico de la prueba de concepto, que incluye saludo, búsqueda, recomendación y cierre | 6 h |
| Documentación | Redactar el capítulo de API y prueba de concepto | 8 h |
| Documentación | Redactar las conclusiones de la memoria | 8 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |

### Sprint 10

17/02/2027 a 02/03/2027 · 54 h

| HU o fase | Tarea | Horas |
|---|---|---:|
| HU7 | Probar ambos endpoints de punta a punta, midiendo tiempos de respuesta y formatos, y documentar los resultados | 6 h |
| HU8 | Implementar el agente orquestador sobre la API de Claude | 6 h |
| HU8 | Definir las herramientas `get_profile`/`recommend` del agente | 6 h |
| HU8 | Integrar el agente con la API del motor (llamadas reales a `get_profile`/`recommend`) | 8 h |
| HU8 | Definir escenarios de prueba simulados que cubran un usuario recurrente, un usuario nuevo o cold-start, y un ítem sin metadata | 6 h |
| HU8 | Ejecutar y registrar al menos un ejemplo de conversación de punta a punta (log o transcripción) | 4 h |
| HU8 | Documentar la manera en que la prueba de concepto maneja los casos límite identificados | 4 h |
| Defensa | Preparar la presentación de la defensa | 5 h |
| Defensa | Ensayar la exposición | 5 h |
| Seguimiento | Sprint review, retrospectiva y reunión con el tutor | 4 h |
