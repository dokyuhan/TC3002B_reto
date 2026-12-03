# Original Slides Transcription

## Slide 1: Detección de Plagio y Código Generado por Inteligencia Artificial

- Análisis estructural de código fuente mediante ASTs, Cadenas de Markov y CNNs
- **Curso:** Desarrollo de aplicaciones avanzadas de ciencias computacionales
- **Equipo 4:**
  - Diego de la Vega Saishio - A01420632
  - Do Kyu Han - A01025119
  - Fernando Daniel Monroy Sanchez - A01750536

## Slide 2: Problemática y Objetivos

- **¿Por qué fallan los detectores tradicionales?**
  - **Cambio de variables:** A veces es suficiente para engañar métodos como (TF-IDF).
  - **Refactorización (IA):** Conservando la misma lógica, se puede cambiar la sintáxis.
- **Objetivo del Proyecto**
  - Desarrollar un sistema capaz de detectar plagio estructural entre programas y estimar el porcentaje de uso de IA en código.

## Slide 3: Nuestra arquitectura

- **Interfaz (Streamlit)** (`ui/app.py`)
  - Carga de 2 archivos (plagio) o 1 archivo (IA)
  - 3 pares demo en Java
  - Mapa de calor y veredicto
- **API REST (FastAPI)** (`src/api/main.py`)
  - Endpoint `POST /predict`
  - Healthcheck `/health`
  - Modos: `balanced` y `low_fpr`
- **Motor de Inferencia** (`src/inference.py`)
  - `tree-sitter` → Markov 12×12
  - CNN en NumPy puro
  - Pesos: `cnn_weights.npz`
- **Despliegue:**
  - Imagen ligera: Entrenamiento de la CNN en PyTorch → Producción: Corre solo el forward pass en NumPy.
  - CI/CD: Uso de pruebas automáticas a través de Github Actions (linterr/ruff + pytest)
  - URL Pública: https://tc3002b-reto.onrender.com/

## Slide 4: Pipeline de procesamiento de datos

- **Importación de código**

```java
int suma(int n) {
  int total = 0;
  for (int i=0; i<n; i++) {
    if (i % 2 == 0)
      total += i;
  }
  return total;
}
```

- **Se ignora:**
  1. Número de variables
  2. Comentarios y espacios
  3. Plantillas boilerplate (ConPlag v2)
- **Secuencia AST**
  - Estructura del código: `FUNCTION` → `ASSIGN` → `FOR` → `IF` → `OP → ASSIGN` → `RETURN`
  - Categorización: `IMPORT`, `FUNCTION`, `CLASS`, `ASSIGN`, `IF`, `FOR`, `WHILE`, `CALL`, `RETURN`, `EXCEPTION`, `OP`, `OTHER`.
- **Matriz de Markov 40x40**
  - Matriz de transición: Medición de la frecuencia con la que un bloque sigue a otro.
  - Placeholder en diapositiva: "Pegar foto"

## Slide 5: Red Neuronal Convolucional (CNN)

- **Detector de plagio**
  - **Entrada:** Tensor 40x40 (3x40x40): `(Matriz P_A) - (Matriz P_B)`
  - **Proceso:** CNN compacta los resultados: PyTorch → NumPy
  - **Salida:** Probabilidad de plagio — Promedio de `[ f(A, B) + f(B, A) ]`
- **Detector de IA**
  - **Entrada:** Matriz (40x40): Estructura y clasificación de las secciones del código.
  - **Proceso:** CNN: Clasificador de IA
  - **Salida:** Probabilidad de uso de IA — Clasificación binaria con umbral (`balanced`/`low_fpr`)

## Slide 6: Nuestros resultados

*(Diapositiva sin contenido adicional al título.)*

## Slide 7: El estado del arte

| Enfoque | Robustez a refactorización | Costo / Velocidad | Explicabilidad | Limitación principal |
| :--- | :--- | :--- | :--- | :--- |
| **Clásico léxico (JPlag / TF-IDF)** | Media (JPlag) / Baja (TF-IDF ante renombrado) | Muy rápido, sin entrenamiento | Alta (coincidencia de tokens) | Sensible a reescritura profunda o sin modelo de IA |
| **Modelos pesados (CodeBERT / LLMs)** | Alta (captura semántica y contexto largo) | Alto (GPU, latencia y memoria) | Baja (caja negra) | Difícil de desplegar gratis o en tiempo real ligero |
| **Nuestro sistema (AST + Markov + CNN)** | Media-Alta (inmune a nombres y formato) | Muy rápido (NumPy puro, sin GPU) | Media-Alta (mapa de calor 12×12) | Matriz 12×12 pierde profundidad de anidamiento |

## Slide 8: CONCLUSIONES

*(Diapositiva de sección sin contenido adicional al título.)*

## Slide 9: Página de recursos

- Usa estos recursos de diseño en tu presentación ¡Feliz diseño!
- Elimina u oculta esta página antes de presentarla.
- TIPOGRAFÍA PRIMARIA
- TIPOGRAFÍA SECUNDARIA

## Slide 10: Página de recursos (Atajos de presentación)

- Descubre la magia y la diversión en nuestras presentaciones. ¡Presiona las siguientes teclas mientras estás en el modo Presentación!
- Elimina u oculta esta página antes de presentarla.
- `B` para desenfoque
- `C` para confeti
- `D` para un redoble de tambores
- `M` para caída de micrófono
- `O` de burbujas
- `Q` de silencio
- `U` para revelar
- Cualquier número del `0` al `9` para un temporizador

## Slide 11: Página de recursos (Grabación)

- ¿Presentar en vivo no es lo tuyo? ¡No hay problema! Graba tu presentación para que tu audiencia la pueda ver a su propio ritmo.
- No olvides borrar u ocultar esta página antes de presentarla.
- Haz clic en el botón Compartir en la esquina superior derecha de tu pantalla y selecciona 'Presentar y grabar'.
- Haz clic en 'Ir al estudio de grabación', donde puedes elegir el video y fuente de audio para tu presentación de video.
- Siéntete libre de elegir la opción 'Sin cámara' y grabar solo tu voz.
- Comienza a grabar y, si es necesario, presiona pausa entre tomas.
- Una vez que hayas terminado, descarga tu presentación en formato MP4 u obtén un enlace a tu Presentación grabada y compártela con otros.
- ¡También puedes grabar un video dentro del editor! En el menú, haz clic en 'Subidos' y luego haz clic en 'Grabar usted mismo'.
