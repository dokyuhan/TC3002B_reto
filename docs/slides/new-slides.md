# Contenido final de diapositivas: TC3002B.570 (Equipo 4)

> **Convenciones del documento:**
> - **Fuente:** estado final del deck en Figma Slides, reconstruido del registro de ediciones del 2 de diciembre de 2026. La última edición registrada es de las 20:37 CST. El archivo de Figma ya no existe.
> - **Deck principal:** 8 diapositivas en `7:45`, con `15 s` de margen antes de `8:00`. Los apéndices A1 a A3 solo se abren en preguntas.
> - **Plantilla:** [Slides Pro Mini](https://www.figma.com/community/file/1671132973903152833/free-figma-slides-pitch-deck-template-slides-pro-mini) en `1920 x 1080`. Palette `Clay`, Type `Swiss` (Chivo e IBM Plex Mono), Density `Regular`. Surface `Ink` (fondo oscuro) en las diapositivas 1 y 8, y `Paper` en el resto. El header y el footer de la plantilla están ocultos en todas las diapositivas.
> - **Idioma:** texto en pantalla en español, con los términos técnicos en inglés (AI, test set, threshold, false alarms, web app, weights). Las notas del ponente siguen el mismo criterio.
> - **Notas del ponente:** copiadas sin cambios de la última versión escrita en Figma.
> - **Texto en `código`:** etiquetas en IBM Plex Mono (eyebrows y etiquetas de tarjeta).
> - **Nodo de plantilla:** ID de la diapositiva en el archivo de plantilla, útil para reconstruir el deck.

## Estado de recuperación

* **Ediciones manuales:** los cambios hechos a mano en Figma solo quedaron registrados cuando una lectura posterior los vio. Cualquier cambio hecho después de las 20:37 CST se perdió.
* **Diapositiva 4:** entre las 19:27 y las 19:32 CST se simplificó a mano en Figma, a propósito. Se quitaron la línea bajo la fórmula (`40 AST states → Markov matrix 40×40 → CNN`) y los 3 valores de la tarjeta de alternativas (`-2.6 pts Java`, `0.849 / 0.888 AUC`, `Requiere GPU`), y se cambió el formato. El texto final está registrado; el formato final no tiene captura. Las notas siguen diciendo esos números en voz alta.
* **Diapositiva 6:** el título y el título de la gráfica derecha se acortaron a mano en Figma; aquí aparecen en su forma corta. Los signos "%" que se iban a agregar a mano a la gráfica izquierda no quedaron registrados. Las notas dicen 4.6% (Java) y 4.4% (Python) por separado; el recuadro dice 4.5%.
* **Diapositiva 8:** entre las 18:01 y las 18:24 CST se quitó a mano en Figma la tarjeta de vista previa de la app: el score `95.7% AI`, la etiqueta `ChatGPT, Python` y la imagen del heatmap. Desde las 18:24 CST, la diapositiva tiene la URL como texto grande con el estilo del título. La posición de ese texto no quedó registrada, y no hay captura de la versión final.
* **`new-slides.pdf`:** cada página es la última captura de esa diapositiva. Las diapositivas 1, 2, 4, 5, 7, A1 y A3 se capturaron a las 19:26 y 19:27 CST, antes del cambio de términos de las 19:31 CST (por ejemplo, IA a AI). La página 4 muestra el formato anterior a la simplificación. Las diapositivas 8 y A2 se capturaron a las 18:01 CST, todavía en inglés, y la página 8 todavía muestra la tarjeta que se quitó. Solo las diapositivas 3 y 6 coinciden con este documento.
* **Capturas en español de 8 y A2:** no existen para la versión final. Las únicas capturas en español de esas diapositivas son borradores de las 16:57 a las 16:59 CST, con otro texto y otro formato.

---

## Deck principal (`0:00` a `7:45`)

### Slide 1: Portada

* **Metadatos:** Slide `1 de 8` | **Ponente 1** | `0:00–0:20` (`20 s`) | Surface `Ink` | Nodo de plantilla `467:1201`

#### Contenido en pantalla

* **Título:** Detección de plagio de código generado por AI
* **Autores:** Diego De la Vega Saishio · Do Kyu Han · Daniel Monroy

#### Diseño

* Portada oscura. El título ocupa 2 líneas y una línea fina lo separa de los autores.
* Sin imágenes. La URL de la app y la etiqueta `APP EN VIVO` existen en la capa de portada, pero están ocultas.

#### Notas del ponente

**PONENTE 1 · 0:00–0:20 · 20 s**

**Contexto:** La portada. Saluda, presenta al equipo y di en palabras simples qué hace la web app. Esta diapositiva responde: ¿qué construimos?

**Guion**
Buenos días. Somos el Equipo 4: Diego, Do Kyu y Daniel. [Señala el título.] Trabajamos en 1 tipo de plagio de código: código escrito por AI, es decir inteligencia artificial, que alguien entrega como propio. Nuestra web app lee 1 función de Java o Python. Da un AI score, de 0 a 100 por ciento, según la estructura del código.

**Transición:** "Primero, el problema."

---

### Slide 2: Problema

* **Metadatos:** Slide `2 de 8` | **Ponente 1** | `0:20–1:25` (`65 s`) | Surface `Paper` | Nodo de plantilla `1187:3424`

#### Contenido en pantalla

* **Eyebrow:** `01 · PROBLEMA`
* **Título:** Por qué falla la detección basada en texto
* **Tarjeta izquierda:**
  * Etiqueta: `DETECTORES BASADOS EN TEXTO`
  * Enunciado: Fallan al renombrar o reformatear
  * Fila: **19–51%** docstrings de AI
  * Fila: **38–43%** imports
* **Tarjeta derecha:**
  * Etiqueta: `NUESTRO ALCANCE`
  * Enunciado: Clasificar 1 función por su sintaxis
  * Fila: Java o Python
  * Fila: Humano vs. AI
* **Fuente:** HumanVsAICode · Cotroneo et al., IEEE ISSRE 2025

#### Diseño

* 2 tarjetas de la misma altura, lado a lado y alineadas arriba. La izquierda es gris; la derecha tiene fondo de acento terracota con texto claro.
* Cada tarjeta tiene su etiqueta, un enunciado grande y 2 filas separadas por divisores finos. Las filas de ambas tarjetas están a la misma altura.
* La fuente va en una línea al pie de la diapositiva.

#### Notas del ponente

**PONENTE 1 · 0:20–1:25 · 65 s**

**Contexto:** Ya dijimos qué construimos. Esta diapositiva responde por qué la detección basada en texto es difícil y qué clasificamos exactamente.

**Guion**
Queremos separar código humano de código escrito por AI. Un detector basado en texto lee el código como texto: nombres, espacios y comentarios. Eso falla por 2 razones.

Primero, basta con renombrar variables o cambiar los espacios. La lógica es la misma, pero el texto cambia.

Segundo, los datos tienen pistas fáciles, que llamamos shortcuts. [Señala la tarjeta izquierda.] En el dataset HumanVsAICode, entre el 19 y el 51 por ciento de las funciones Python de AI tienen un docstring, un comentario de descripción. Solo cerca del 2.5 por ciento de las funciones Python humanas lo tienen. Además, entre el 38 y el 43 por ciento de las respuestas de ChatGPT y DeepSeek empiezan con una línea de import.

Un detector puede aprender estas pistas e ignorar la lógica. Entonces una false alarm, marcar como AI un código humano, puede acusar a quien sí escribió su código.

Por eso quitamos las pistas. Solo miramos la sintaxis de 1 función, en Java o Python.

**Transición:** "Ahora, lo que nuestro sistema debe hacer."

**Si preguntan**
- ¿De dónde salen estos números? Del dataset HumanVsAICode, de Cotroneo y colegas, publicado en IEEE ISSRE 2025, un congreso de confiabilidad de software.
- ¿Había otros shortcuts? Sí. Cerca del 35 por ciento de las respuestas Java del modelo Qwen eran stubs vacíos, es decir funciones sin contenido. También los quitamos.
- ¿Comparan 2 archivos? No. Clasificamos 1 función sola, para decidir si la escribió una persona o una AI.

---

### Slide 3: Objetivos

* **Metadatos:** Slide `3 de 8` | **Ponente 1** | `1:25–2:30` (`65 s`) | Surface `Paper` | Nodo de plantilla `700:1962`

#### Contenido en pantalla

* **Eyebrow:** `02 · OBJETIVO GENERAL`
* **Título (objetivo general):** Detectar código de AI en tareas de programación
* **Evidencia:** 88% de estudiantes encuestados usó AI en tareas de código
* **Etiqueta:** `OBJETIVOS ESPECÍFICOS`
* **01 · Más allá de MOSS:** MOSS no marca el 99% del código de ChatGPT
* **02 · Hecho para código:** GPTZero tiene ~50% de accuracy en código
* **03 · No acusar en falso:** Máx. 5% de false alarms
* **Fuente:** Novak y Maček, JIOS 2026 · Hoq et al., SIGCSE 2024 · Pan et al., 2024

#### Diseño

* Pila vertical alineada arriba: el objetivo general a todo el ancho y, debajo, los objetivos específicos.
* Los 3 objetivos específicos van en 3 columnas iguales. Cada uno tiene un número grande en acento terracota, un título y 1 línea de evidencia.
* La fuente va en una línea al pie de la diapositiva.

#### Notas del ponente

**PONENTE 1 · 1:25–2:30 · 65 s**

**Contexto:** Ya vimos por qué falla la detección basada en texto. Esta diapositiva responde para qué existe el proyecto: el objetivo general y 3 objetivos específicos, cada uno con su evidencia. Última diapositiva de Ponente 1.

**Guion**
Usar AI en tareas de programación ya es lo normal. En una encuesta de 2024 con 182 estudiantes de programación, el 88 por ciento usó AI para escribir su código. Es 1 sola universidad, pero otros estudios dan cifras parecidas. [Señala el título.] Por eso nuestro objetivo general es detectar código escrito por AI en las tareas de los estudiantes.

Las herramientas de hoy no sirven para este caso. [Señala los 3 recuadros.]

Primero, ir más allá de MOSS. MOSS es una herramienta que compara las tareas de los estudiantes entre sí para hallar copias. Pero ChatGPT escribe una respuesta distinta cada vez. En un estudio de 2024, MOSS no marcó el 99 por ciento del código hecho por ChatGPT.

Segundo, un detector hecho para código. Los detectores de AI pensados para texto, como GPTZero, aciertan cerca del 50 por ciento de las veces en código. Es como lanzar una moneda.

Tercero, no acusar a nadie en falso. Un detector que se equivoca castiga a quien sí hizo su trabajo. Por eso fijamos una meta: máximo 5 por ciento de false alarms.

**Transición:** "Ahora le paso la palabra a [Ponente 2], que explica cómo el modelo cumple estos objetivos."

**Si preguntan**
- ¿De dónde sale el 88 por ciento? Del estudio de Novak y Maček, en el Journal of Information and Organizational Sciences, 2026. Son 182 estudiantes de 3 cursos de programación web en Croacia, en 2024. En 2023 era 80 por ciento. Es 1 sola institución.
- ¿Por qué MOSS no lo detecta? MOSS busca código copiado entre estudiantes. Hoq y colegas, en SIGCSE 2024, un congreso de enseñanza de computación, compararon 300 respuestas de ChatGPT por problema. Menos del 1 por ciento de los pares pasó el threshold, el límite, de 20 por ciento de similitud.
- ¿MOSS nunca sirve? Puede servir con ayuda. Un estudio de 2026 en Corea armó 9 respuestas de ChatGPT por problema como referencia y detectó el 96.6 por ciento. Pero exige generar esas respuestas para cada problema y depende de que el estudiante use un prompt, es decir una instrucción, parecido.
- ¿Qué otros detectores fallan? Pan y colegas, 2024, midieron GPTZero en código: accuracy, o sea aciertos, de 0.50. Xu y colegas, ACM TOSEM 2025, midieron ZeroGPT: detecta entre 9 y 22 por ciento del código de ChatGPT. OpenAI, la empresa de ChatGPT, retiró su propio detector en julio de 2023 y avisaba que no era confiable en código.
- ¿Hay evidencia de acusaciones falsas? En texto, sí. Liang y colegas, en Patterns 2023: 7 detectores marcaron como AI el 61 por ciento de ensayos escritos por personas que no hablan inglés nativo.

---

### Slide 4: Modelo

* **Metadatos:** Slide `4 de 8` | **Ponente 2** | `2:30–3:55` (`85 s`) | Surface `Paper` | Nodo de plantilla `1931:4673`

#### Contenido en pantalla

* **Eyebrow:** `03 · MODELO`
* **Título:** Por qué una CNN de Markov 40×40
* **Tarjeta de fórmula:** `P_ij = C_ij / Σ_k C_ik`
* **Etiqueta:** `ALTERNATIVAS`
  * Logistic regression
  * CNN 40×40 (elegida)
  * Transformers
* **Imagen:** heatmap `markov_heatmap_slide4.png`, con título "40×40 Markov Matrix · Java ChatGPT · P(AI) = 87.4%" y ejes "Current AST state i" y "Next AST state j"

#### Diseño

* Columna izquierda: la tarjeta de fórmula arriba y la lista de alternativas abajo. La fila de la CNN tiene fondo de acento claro.
* Columna derecha: el heatmap en una tarjeta gris.
* La diapositiva se simplificó a mano: no tiene línea bajo la fórmula ni valores en las alternativas. El formato final no tiene captura.

#### Notas del ponente

**PONENTE 2 · 2:30–3:55 · 85 s**

**Contexto:** Ponente 1 presentó los objetivos. Esta diapositiva responde cómo ve el modelo una función y por qué elegimos este modelo. El comité revisa la fórmula aquí.

**Guion**
Gracias. Analizamos la gramática del código, no las palabras que usa. Un parser, un programa que lee código, convierte cada función en un AST: un árbol con la estructura del programa. Cada node type del árbol, como un if, es un state. Usamos 40 states.

[Señala la fórmula.] C i j cuenta cuántas veces el state j viene justo después del state i. Dividimos entre el total de la fila, y P i j es la proporción. Así, toda función, corta o larga, da una Markov matrix de 40 por 40. Es la probabilidad de pasar de cada state al siguiente. [Señala el heatmap.]

El modelo es una convolutional neural network, o CNN, un tipo de red neuronal. La loss function, el error que el modelo minimiza, da más weight al código humano, que es minoría. Así, las 2 classes, humano y AI, cuentan igual.

El input es estructura, no texto, así que renombrar no lo cambia. El modelo es pequeño, así que corre en una CPU normal. Supera a un modelo simple, logistic regression, pero por poco: 2.6 puntos en Java. El AUC mide qué tan bien separa humano de AI, donde 1 es perfecto. Es 0.849 en Java y 0.888 en Python. Los Transformers como CodeBERT leen más, pero necesitan una GPU, una tarjeta gráfica potente.

**Transición:** "Ahora veamos cómo corre este modelo en una web app real."

**Si preguntan**
- ¿Qué son los 40 states? Los 39 node types más frecuentes en el training set, los datos de entrenamiento, más 1 state llamado OTHER para el resto.
- ¿Cómo es la CNN por dentro? Tiene 2 convolution layers, 2 dense layers y 150,145 parameters. Entrenamos 1 CNN por lenguaje.
- ¿Qué pasa con un state que no tiene siguiente? No usamos smoothing, es decir no suavizamos los conteos. Ese state queda con una fila de ceros.
- ¿Qué miden los 2.6 puntos? Balanced accuracy: el promedio de aciertos en código humano y en código de AI.
- ¿Por qué 40 states y no 12? 12 states elegidos a mano dieron 0.771 de balanced accuracy en Python. 40 AST states dieron 0.801.
- ¿Por qué una CNN sobre una matriz sin orden espacial? Los states están en orden de frecuencia, así que es una hipótesis. Logistic regression sobre el mismo input queda cerca, y eso apoya esa duda.

---

### Slide 5: Arquitectura

* **Metadatos:** Slide `5 de 8` | **Ponente 2** | `3:55–5:05` (`70 s`) | Surface `Paper` | Nodo de plantilla `1070:2904`

#### Contenido en pantalla

* **Eyebrow:** `03B · ARQUITECTURA`
* **Título:** Entrenar en PyTorch, correr en NumPy
* **Carril 1, etiqueta `TRAINING · OFFLINE`:** 01 Dataset → 02 AST parser → 03 Markov matrix → 04 CNN en PyTorch
* **Barra entre carriles:** `↓   EXPORTAR WEIGHTS (603 KB)`
* **Carril 2, etiqueta `WEB APP · SOLO CPU`:** 01 Web app → 02 API → 03 CNN en NumPy → 04 AI score

#### Diseño

* 2 carriles horizontales de 4 pasos grises unidos por flechas.
* La barra de exportación va entre los carriles, con fondo de acento claro.
* El paso `03 CNN en NumPy` tiene fondo de acento terracota.

#### Notas del ponente

**PONENTE 2 · 3:55–5:05 · 70 s**

**Contexto:** Última diapositiva de Ponente 2. Responde 1 pregunta: ¿cómo corre este modelo en una web app real? El comité quiere ver una app integrada real: página, API y modelo.

**Guion**
Entrenamos el modelo una sola vez, offline, con PyTorch, una librería para entrenar modelos. [Señala la fila de arriba.] Primero el dataset, con funciones humanas y de AI. Luego el AST parser, que lee la estructura del código. Luego la Markov matrix. Luego la CNN en PyTorch. No llevamos PyTorch a producción. Solo guardamos los weights, los valores aprendidos, unos 603 kilobytes por lenguaje. Son 150,145 parameters.

[Señala la fila de abajo.] La web app corre la misma CNN en NumPy puro, una librería básica de cálculo, en una CPU. La página habla con la API solo por HTTP. Las 2 filas usan el mismo parser y el mismo código de la Markov matrix. Así, la web app ve una función igual que en training.

El modelo en NumPy coincide casi exactamente con PyTorch. En el test set, los datos de la prueba final, la mayor diferencia de AI score es 0.000011. Responde en unos 2.9 a 3.6 milisegundos por función. Todo corre en 1 Docker container, sin PyTorch. Antes de cada deploy corren 49 tests automáticos, y los 49 pasan.

**Transición:** "Con la app verificada, le paso la palabra a [Ponente 3], que muestra qué tan bien funciona el modelo."

**Si preguntan**
- ¿Qué son la página y la API? La página es lo que ve el usuario, hecha con Streamlit. La API es el servidor que corre el modelo, hecho con FastAPI. La página le envía la función por HTTP.
- ¿Por qué NumPy y no PyTorch en la app? NumPy mantiene el container pequeño y corre en una CPU normal. El export se detiene si el score de NumPy difiere del de PyTorch por 0.0001 o más.
- ¿Dónde corren los tests? En GitHub Actions, en cada push al main branch, antes del deploy a Render.

---

### Slide 6: Resultados

* **Metadatos:** Slide `6 de 8` | **Ponente 3** | `5:05–6:05` (`60 s`) | Surface `Paper` | Nodo de plantilla `989:3210`

#### Contenido en pantalla

* **Eyebrow:** `04 · RESULTADOS`
* **Título:** Resultados en el test set
* **Tarjetas KPI:**
  * AUC Java: **0.849**
  * AUC Python: **0.888**
  * False alarms: **4.5%**
  * Tiempo de CPU por función: **3.2 ms**
* **Gráfica izquierda: "CNN vs. Regresión Logística".** Leyenda: Java · CNN, Java · Log. Reg., Python · CNN, Python · Log. Reg.

  | Grupo | Java · CNN | Java · Log. Reg. | Python · CNN | Python · Log. Reg. |
  |---|---|---|---|---|
  | Bal. Acc. | 76.2 | 73.6 | 80.1 | 79.6 |
  | Recall | 76.3 | 69.7 | 76.6 | 79.2 |
  | ROC AUC | 84.9 | 81.4 | 88.8 | 87.8 |

* **Gráfica derecha: "Tasa de acierto por autor (%)".** Leyenda: Java · balanced, Java · strict, Python · balanced, Python · strict.

  | Grupo | Java · balanced | Java · strict | Python · balanced | Python · strict |
  |---|---|---|---|---|
  | Humano (aceptado) | 76.2 | 95.4 | 83.5 | 95.6 |
  | ChatGPT (IA) | 75.9 | 47.0 | 77.7 | 54.2 |
  | DeepSeek (IA) | 86.3 | 61.2 | 80.7 | 53.2 |
  | Qwen (IA) | 68.7 | 33.9 | 73.8 | 51.8 |

#### Diseño

* 4 tarjetas KPI en una fila; la de AUC Python tiene fondo de acento claro y número terracota.
* Debajo, 2 gráficas de barras dibujadas con formas de Figma (no son imágenes), con 4 barras por grupo y los números encima de cada barra, sin "%".
* Colores: negro y gris para Java; terracota y terracota claro para Python. En la gráfica izquierda el color oscuro es la CNN; en la derecha es el modo balanced.
* Origen de los KPI: 4.5% es el modo strict en ambos lenguajes juntos (133 + 133 de 2,891 + 2,995 funciones humanas). 3.2 ms es el promedio de 3.55 ms (Java) y 2.93 ms (Python).

#### Notas del ponente

**PONENTE 3 · 5:05–6:05 · 60 s**

**Contexto:** Ponente 3 empieza aquí y presenta las diapositivas 6, 7 y 8. Esta diapositiva responde 1 pregunta: ¿qué tan bien funciona el modelo con datos que nunca vio?

**Guion**
Gracias. Probamos el modelo una sola vez, con el test set: 8,421 funciones Java y 7,349 funciones Python que nunca usamos para entrenar.

El AUC es la probabilidad de que una función de AI al azar tenga un AI score más alto que una función humana al azar. Es 0.849 en Java y 0.888 en Python.

[Señala la gráfica izquierda.] La CNN supera a logistic regression, pero por poco: 2.6 puntos de balanced accuracy en Java.

Ahora, 1 tradeoff: ganar algo cuesta otra cosa. [Señala el recuadro "False alarms".] Este recuadro es el modo strict, el modo estricto. Marca por error solo el 4.6 por ciento del código humano en Java y el 4.4 por ciento en Python. Pero detecta solo cerca de la mitad del código de AI. El modo balanced detecta cerca del 76 por ciento, pero marca por error más código humano.

[Señala la gráfica derecha.] Por modelo de AI, DeepSeek es el más fácil de detectar, cerca del 86 por ciento en Java. Qwen es el más difícil, cerca del 69 por ciento.

**Transición:** "Ahora, cómo nos comparamos con otros y dónde fallamos."

**Si preguntan**
- ¿Qué es balanced accuracy? Es el promedio de 2 proporciones: código humano aceptado correctamente y código de AI detectado. 50 por ciento equivale a adivinar al azar.
- ¿Por qué no accuracy simple, el porcentaje total de aciertos? La mayoría de las funciones del test set son código de AI. Decir siempre "AI" da 65.7 por ciento de accuracy en Java, pero la balanced accuracy de esa estrategia es solo 50 por ciento.
- ¿Cuántas false alarms hay en modo balanced? El 23.8 por ciento del código humano en Java y el 16.5 por ciento en Python.

---

### Slide 7: Estado del arte

* **Metadatos:** Slide `7 de 8` | **Ponente 3** | `6:05–6:55` (`50 s`) | Surface `Paper` | Nodo de plantilla `865:2468`

#### Contenido en pantalla

* **Eyebrow:** `05 · ESTADO DEL ARTE`
* **Tarjeta "Fortalezas":**
  * Ignora nombres y formato
  * Corre en CPU en ~3 ms
  * El heatmap muestra por qué
* **Tarjeta "Limitaciones":**
  * Poca ganancia sobre logistic regression
  * Más débil con modelos de AI no vistos
  * El código humano es más antiguo que el de AI

#### Diseño

* El eyebrow va encima de 2 tarjetas de la misma altura. Los títulos de las tarjetas hacen de título de la diapositiva.
* "Fortalezas" tiene fondo de acento claro y "Limitaciones" fondo gris.
* Cada tarjeta tiene 3 filas de la misma altura separadas por divisores, con el texto centrado en vertical.

#### Notas del ponente

**PONENTE 3 · 6:05–6:55 · 50 s**

**Contexto:** Ya tenemos los números. Esta diapositiva responde 1 pregunta: ¿cómo nos comparamos con otros detectores y dónde fallamos?

**Guion**
Nadie publica resultados sobre nuestro mismo split de datos. Por eso comparamos por enfoque. [Señala "Fortalezas".] Los detectores basados en texto fallan al renombrar. Los Transformers como CodeBERT leen más, pero necesitan una GPU. Nosotros somos el punto intermedio ligero: solo CPU, unos 3 milisegundos.

[Señala "Limitaciones".] Primero, superamos a logistic regression por solo 0.5 a 2.6 puntos. Nuestros 40 states, los node types del código, no tienen orden espacial como los pixeles de una imagen. Por eso una convolution, que busca formas, encuentra poca forma. Segundo, si quitamos el modelo Qwen del training, detectamos solo cerca de la mitad de su código. Tercero, el código humano es de 2019 y el de AI, de 2023 a 2025. Parte de la señal puede ser estilo nuevo, no AI.

**Transición:** "Siguiente paso: AST trigrams, grupos de 3 states, y código humano nuevo. Ahora, la app en vivo."

**Si preguntan**
- ¿Los trigrams les ganaron? Los AST trigrams son grupos de 3 states seguidos. Lograron 0.793 de balanced accuracy en Java, más que nuestro 0.762. Mantuvimos la Markov matrix y la CNN como diseño del proyecto.
- ¿Qué tanto baja con Qwen no visto? Qwen es un modelo de AI. Sin Qwen en el training, detectamos el 52.7 por ciento de su código en Java y el 53.0 por ciento en Python. Con Qwen incluido, detectábamos 68.7 y 73.8 por ciento.
- ¿Superan a los Transformers? No lo afirmamos. No hay un número común sobre este mismo split. Así que solo comparamos por costo y alcance.

---

### Slide 8: Demo en vivo

* **Metadatos:** Slide `8 de 8` | **Ponente 3** | `6:55–7:45` (`50 s`) | Surface `Ink` | Nodo de plantilla `1879:4848`

#### Contenido en pantalla

* **Eyebrow:** `06 · DEMO EN VIVO`
* **Título:** Prueba la web app
* **Pasos:**
  * 01 Compara código humano y de AI
  * 02 Cambia al modo strict
  * 03 Lee el heatmap
* **URL (texto grande):** tc3002b-reto.onrender.com
* **Fuente:** Cotroneo et al. 2025 · Xu et al. 2025 · Husain et al. 2019 · AI usada: Google Antigravity, Gemini

#### Diseño

* Fondo oscuro. El título y los 3 pasos van arriba a la izquierda, con los números de los pasos en acento.
* La URL es un texto de 1 línea en Chivo Black con el tamaño del título (66 px de alto, unos 808 px de ancho). Su posición no quedó registrada.
* La diapositiva ya no tiene la tarjeta de vista previa de la app ni el heatmap. Esa tarjeta tenía la URL en texto pequeño, el score `95.7% AI`, la etiqueta `ChatGPT, Python` y el heatmap oscuro `markov_heatmap_demo_dark.png`.
* La fuente va en una línea al pie de la diapositiva.

#### Notas del ponente

**PONENTE 3 · 6:55–7:45 · 50 s**

**Contexto:** Acabamos de ver los límites. Esta diapositiva responde: ¿lo pueden ver funcionar? Después, el cierre. Los clics toman parte del tiempo, así que el guion es corto. Después quedan 15 segundos de margen.

**Guion**
[Preparación: abre tc3002b-reto.onrender.com 5 minutos antes de empezar, porque el plan gratuito de Render se suspende. Ten `docker compose up` listo como respaldo.]

[Elige Python. En "Try an example", carga "Human (GitHub)" y luego "ChatGPT (gpt-3.5-turbo)".] La función humana obtiene un AI score de cerca del 10 por ciento. La de ChatGPT, cerca del 96 por ciento.

[Cambia "Sensitivity" a "Fewer false alarms". Este es el modo strict.] El AI score no cambia. Solo se mueve el threshold, el punto de corte para decir AI, de 0.52 a 0.79.

[Señala el heatmap.] Este mapa de colores es su Markov matrix. El AI score es una señal, no una prueba.

Para cerrar: un modelo pequeño en CPU logra de 0.85 a 0.89 de AUC. Y no guarda el código que revisa. Listamos las herramientas de AI que usamos en el archivo CITATION.md.

**Transición:** "Gracias. Estamos listos para sus preguntas."

**Si preguntan**
- ¿La app no carga? El plan gratuito de Render, el servicio donde está publicada, se suspende sin uso. Corre `docker compose up` en la laptop y usa la app local.

---

## Apéndice de respaldo para preguntas (fuera de los 8 minutos)

### Apéndice A1: Experimentos previos

* **Metadatos:** Solo Q&A | Surface `Paper` | Nodo de plantilla `1072:2941`

#### Contenido en pantalla

* **Eyebrow:** `APÉNDICE A1`
* **Título:** Lo que probamos antes del modelo final
* **Tarjeta `BALANCED ACCURACY`:**
  * 12 states elegidos a mano · Java 0.747 · Python 0.771
  * 40 AST states · Java 0.783 · Python 0.801
  * 40 states, solo 1 método (final) · Java 0.762
  * AST trigrams (descartados) · Java 0.793 · Python 0.791
* **Imagen:** `leave_one_ai_out_a1.png`, con título "Recall IA: Modelo completo vs. Leave-One-AI-Out (seed=42)" y leyenda "Visto en entrenamiento" y "Excluido (no visto)".

  | Grupo | Visto en entrenamiento | Excluido (no visto) |
  |---|---|---|
  | Qwen Java | 68.7% | 52.7% |
  | Qwen Python | 73.8% | 53.0% |
  | ChatGPT Java | 75.9% | 71.4% |
  | ChatGPT Python | 77.7% | 75.6% |
  | DeepSeek Java | 86.3% | 78.7% |
  | DeepSeek Python | 80.7% | 82.9% |

#### Diseño

* Columna izquierda: la tarjeta de 4 filas de la misma altura. Columna derecha: la gráfica en una tarjeta gris.
* La imagen es la versión en español de la gráfica; sus etiquetas usan "IA".

#### Notas del ponente

**APÉNDICE A1 · SOLO Q&A**

**Contexto:** Abre esta diapositiva si preguntan por: los 40 states, el número más bajo de Java, los trigrams, un modelo de AI nuevo.

**Guion**
Esta diapositiva muestra lo que probamos antes del modelo final. Primero usamos 12 states, categorías de código elegidas a mano. Luego pasamos a 40 AST states, categorías tomadas del AST, el árbol de sintaxis del código. La balanced accuracy de Python, el promedio de aciertos en código humano y en código de AI, subió de 0.771 a 0.801. El modelo final de Java solo acepta código con exactamente 1 método. Su 0.762 es el número honesto de Java, sin el shortcut de los métodos extra. La gráfica muestra cuánto código de AI detectamos cuando el modelo de AI que lo escribió no estuvo en el training.

**Si preguntan**
- ¿Por qué 40 AST states y no 12? Elegimos los 12 states a mano. Los 40 states son los 39 node types más frecuentes en los datos de entrenamiento, más 1 state llamado OTHER para el resto. Esto subió la balanced accuracy de 0.747 a 0.783 en Java y de 0.771 a 0.801 en Python.
- ¿Por qué Java bajó a 0.762? Solo dejamos código con exactamente 1 método. Las respuestas de AI solían agregar helper methods, métodos extra de apoyo. El modelo usaba eso como shortcut, un atajo. 0.762 es el número honesto sin ese shortcut.
- ¿Por qué no usar AST trigrams? Los AST trigrams son grupos de 3 states seguidos. Lograron más en Java, cerca de 0.793. Mantuvimos el diseño original del proyecto, con una Markov matrix y una CNN. Los trigrams son nuestro primer siguiente paso.
- ¿Funciona con un modelo de AI nuevo? En parte. Quitamos el modelo Qwen de los datos de entrenamiento y luego probamos con código de Qwen. El código de AI detectado bajó del 68.7 al 52.7 por ciento en Java. En Python bajó del 73.8 al 53.0 por ciento.
- ¿Y ChatGPT y DeepSeek? La caída es menor. ChatGPT en Java pasó de 75.9 a 71.4 por ciento. DeepSeek en Python incluso subió, de 80.7 a 82.9 por ciento. Es 1 solo run, una sola ejecución, con seed 42, el valor fijo que hace repetible el experimento.
- ¿Qué escala tiene la balanced accuracy? 0.5 equivale a adivinar y 1 es perfecto.

**Regresar a:** Diapositiva 4 o diapositiva 7

---

### Apéndice A2: Resultados por modo

* **Metadatos:** Solo Q&A | Surface `Paper` | Nodo de plantilla `1946:4883`

#### Contenido en pantalla

* **Eyebrow:** `APÉNDICE A2`
* **Título:** Resultados de test en cada modo
* **Tabla:**

  | Modo | `CÓDIGO HUMANO MARCADO COMO AI` | `CÓDIGO DE AI DETECTADO` |
  |---|---|---|
  | Java, balanced | 23.8% | 76.3% |
  | Java, strict | 4.6% | 46.6% |
  | Python, balanced | 16.5% | 76.6% |
  | Python, strict | 4.4% | 53.0% |

* **Tarjeta de acento:** `PYTORCH VS. NUMPY` · **0.000011** · Mayor diferencia de score entre ambos

#### Diseño

* La tabla va en una tarjeta gris a la izquierda. Los valores 4.6% y 4.4% del modo strict van en terracota.
* A la derecha, una tarjeta con fondo de acento terracota y el número grande.

#### Notas del ponente

**APÉNDICE A2 · SOLO Q&A**

**Contexto:** Abre esta diapositiva si preguntan por: conteos de errores, thresholds, precision del modo strict, la CNN en NumPy, la configuración de training.

**Guion**
Esta tabla muestra los resultados sobre el test set, el código que guardamos aparte para la prueba final. Una false alarm es código escrito por una persona que el modelo marca como AI. [Señala las 2 columnas.] El modelo tiene 2 modos. En el modo balanced detectamos cerca del 76 por ciento del código de AI en ambos lenguajes. El costo es tener más false alarms. El modelo de Java marca como AI cerca del 24 por ciento del código humano. El de Python marca cerca del 16 por ciento. El modo strict baja las false alarms a menos del 5 por ciento. A cambio, detecta solo cerca de la mitad del código de AI. Entrenamos la CNN en PyTorch y la reescribimos en NumPy para la web app. La tarjeta muestra que las 2 versiones dan los mismos scores, con una diferencia máxima de 0.000011.

**Si preguntan**
- ¿Cómo eligieron los thresholds? Un threshold es el punto de corte que decide si algo se marca como AI. Los elegimos solo con el validation set, un conjunto aparte para ajustar el modelo. El modo balanced toma el threshold con la mejor balanced accuracy, el promedio de aciertos en código humano y en código de AI. El modo strict toma el threshold más bajo que marca como máximo el 5 por ciento del código humano. Java usa 0.46 y 0.75. Python usa 0.52 y 0.79.
- ¿Qué tan seguido acierta el modo strict cuando dice AI? Cerca de 19 de cada 20 veces. La precision del modo strict, la parte de sus avisos que son correctos, es 95.1 por ciento en Java y 94.6 por ciento en Python.
- ¿Cuáles son los conteos exactos en el test set? Aquí una función es 1 método de Java. En modo balanced, marcamos 689 de 2,891 funciones humanas y detectamos 4,219 de 5,530 funciones de AI. En modo strict, las false alarms bajan a 133.
- ¿Cómo saben que la versión en NumPy es correcta? El proceso de export compara las 2 versiones con el test set. La mayor diferencia de score fue 0.000011. El export se detiene si la diferencia llega a 0.0001.
- ¿Cuál fue la configuración de training? Usamos Adam, learning rate 0.001, batch size 64, dropout 0.1 y una weighted loss. Esa loss da más weight al código humano, que es minoría, para balancear las 2 classes. Paramos tras 10 epochs sin mejora.

**Regresar a:** Diapositiva 6 o diapositiva 5

---

### Apéndice A3: División de los datos

* **Metadatos:** Solo Q&A | Surface `Paper` | Nodo de plantilla `716:2124`

#### Contenido en pantalla

* **Eyebrow:** `APÉNDICE A3`
* **Título:** Cómo dividimos los datos
* **Tabla:**

  | Split | `JAVA` | `PYTHON` |
  |---|---|---|
  | Train | 39,174 | 34,306 |
  | Validation | 8,359 | 7,326 |
  | Test | 8,421 | 7,349 |
  | Total | 55,954 | 48,981 |

* **Tarjeta de acento:** `ANTES DE LOS FILTROS` · **507,045** · Filas en el raw dataset
* **Fuente:** HumanVsAICode · Cotroneo et al., IEEE ISSRE 2025

#### Diseño

* La tabla va en una tarjeta gris a la izquierda. La fila Test va en terracota.
* A la derecha, una tarjeta con fondo de acento terracota y el número grande.
* La fuente va en una línea al pie de la diapositiva.

#### Notas del ponente

**APÉNDICE A3 · SOLO Q&A**

**Contexto:** Abre esta diapositiva si preguntan por: el tamaño del dataset, el split, el tamaño del sample, licencias y privacidad, fuentes.

**Guion**
Esta diapositiva muestra cómo dividimos los datos para el proyecto. El raw dataset, es decir el conjunto de datos original, tiene 507,045 filas. Cada fila trae 1 función escrita por una persona y hasta 3 versiones escritas por AI. Tomamos un sample, una muestra, de 20,000 filas por lenguaje de programación. Usamos una seed fija, un número que hace la selección repetible. Cortamos los datos en bloques de 50 filas vecinas. [Señala la tabla.] Cada bloque entero va a 1 de 3 grupos: train, validation o test. Train sirve para entrenar el modelo. Validation sirve para ajustarlo. Test sirve para la prueba final. La tabla muestra los conteos después de nuestros filtros. El test set no se toca hasta los resultados finales.

**Si preguntan**
- ¿Por qué tan pocas filas del raw dataset? Tomamos cerca del 9 por ciento de las filas de Java y el 7 por ciento de las de Python. Son 20,000 filas por lenguaje, suficiente para entrenar y probar con un split limpio, es decir sin mezclar grupos.
- ¿Cómo evitaron data leakage, que datos de prueba se filtren al entrenamiento? Usamos un block split, un corte por bloques, no por filas sueltas. Todas las versiones de 1 función, y las funciones cercanas, quedan en el mismo grupo. Esto baja el riesgo de leakage, pero no lo elimina, porque el raw data no tiene una columna que indique el proyecto. Los 40 AST states, los node types del árbol que representa el código, salen solo del training set.
- ¿De dónde vienen los datos? Del dataset HumanVsAICode, de Cotroneo y colegas, publicado en IEEE ISSRE 2025. Tiene 221,796 filas de Java y 285,249 filas de Python. Las filas vienen de 16,928 proyectos de GitHub.
- ¿Qué hay de licencias y privacidad? La licencia del dataset es CC-BY-SA-4.0: permite reutilizar los datos si se cita la fuente y se comparte con la misma licencia. La web app guarda el código solo en memoria. No tiene database y no escribe nada en disco. Así apoya el cumplimiento del GDPR, la ley europea de datos personales, y de la ley mexicana LFPDPPP.
- ¿Qué fuentes citan? Cotroneo y colegas, IEEE ISSRE 2025, para el dataset. Xu y colegas, ACM TOSEM 2025, para HMCorp. Husain y colegas 2019, para CodeSearchNet. Declaramos Google Antigravity y Gemini como herramientas de AI en el archivo CITATION.md.

**Regresar a:** Diapositiva 2 o diapositiva 6, o fin de las preguntas
