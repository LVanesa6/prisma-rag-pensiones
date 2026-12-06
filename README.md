# Prisma: asistente sobre pensiones en Colombia

Taller final de Aprendizaje Automático I (UPTC): sistema RAG multi-documento con tools y búsqueda web.

Prisma responde preguntas sobre el sistema pensional colombiano y la reforma pensional (Ley 2381 de 2024),
que empieza a regir el 1 de abril de 2027. Primero busca en cuatro documentos oficiales y, si la respuesta
no está ahí, lo dice y busca en internet con Tavily. También tiene calculadoras para casos personales: si
una persona queda en el régimen de transición, a dónde va su aporte con la reforma y cuánto sería su pensión.

**Autor:** Laura Vanesa Fernández Barreto

**App en línea:** https://prisma-pensiones.streamlit.app

## Documentos

| Documento | Páginas | Fuente |
|---|---|---|
| Ley 100 de 1993 | 67 | [Función Pública](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=5248) |
| Ley 797 de 2003 | 11 | [Función Pública](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=7223) |
| Ley 2381 de 2024 (reforma pensional) | 35 | [Función Pública](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=246356) |
| Sentencia C-264 de 2026 | 128 | [Corte Constitucional](https://www.corteconstitucional.gov.co/relatoria/2026/C-264-26.htm) (la guardé como PDF) |

En total son 241 páginas y están en la carpeta `docs/`. Se complementan entre sí: la Ley 100 es cómo
funcionaba el sistema antes, la Ley 797 es cómo funciona hoy, la Ley 2381 es la reforma y la sentencia dice
desde cuándo aplica. Por ejemplo, para saber cómo cambiaron las semanas exigidas hay que leer las tres
leyes, y para saber cuándo empieza la reforma hay que cruzar la Ley 2381 con la sentencia.

## Cómo funciona

```mermaid
flowchart LR
    A["PDFs (docs/)"] --> B["Chunks con documento y página"] --> C["Embeddings"] --> D[("ChromaDB")]
    U["Usuario"] --> P["Asistente (LLM en Groq)"]
    P --> T1["buscar_en_documentos"] --> D
    P --> T2["buscar_en_web (Tavily)"]
    P --> T3["Tools propias"]
    P --> R["Respuesta con fuentes"]
```

1. **Ingesta** (`ingesta.py`, se corre una vez): carga cada PDF página por página, lo parte en chunks,
   calcula los embeddings y los guarda en ChromaDB en la carpeta `chroma_pensiones/`. Cada chunk guarda
   el nombre del documento y el número de página.
2. **Preguntas** (`asistente.py`): el LLM recibe la pregunta, el system prompt y la lista de tools, y
   decide qué tool usar. El código ejecuta la tool, muestra en pantalla qué tool se usó, con qué
   argumentos y qué fuentes devolvió, y le pasa el resultado al LLM. Esto se repite hasta que responde.

**Chunking:** chunks de 1.200 caracteres con 200 de traslape. Un artículo de estas leyes tiene entre 600
y 2.500 caracteres, así que con 1.200 la mayoría queda en uno o dos chunks. El splitter intenta cortar
primero donde empieza un artículo (`ARTÍCULO`), para que cada chunk tenga su número de artículo. El
traslape evita que se pierda la frase que queda justo en el corte.

**Modelos:** embeddings `intfloat/multilingual-e5-small` (entiende español) y LLM `openai/gpt-oss-120b` en Groq.

## Tools

| Tool | Qué hace |
|---|---|
| `buscar_en_documentos` | Busca en la base vectorial y devuelve los fragmentos con documento y página. Se puede filtrar por un documento. |
| `buscar_en_web` | Busca en internet con Tavily. Solo se usa si la respuesta no está en los PDFs. |
| `leer_articulo` (propia) | Trae el texto exacto de un artículo, por ejemplo el art. 36 de la Ley 2381. La búsqueda semántica no es buena con números exactos. |
| `analizar_mis_semanas` (propia) | Dice si la persona queda en el régimen de transición, cuántas semanas le faltan y cuándo se podría pensionar. |
| `distribuir_aporte` (propia) | Calcula cuánto de su aporte va a Colpensiones y cuánto al fondo privado con la reforma. |
| `estimar_pension` (propia) | Estima la mesada con la fórmula de la ley. |

Las calculadoras están en `calculos.py` y además devuelven el pedazo del artículo en que se basan, con
su página, para que la respuesta también cite la ley.

## Reglas del prompt

El prompt está en `asistente.py`. Las reglas principales:

1. Se llama Prisma y es una asesora en pensiones de Colombia.
2. Siempre busca primero en los documentos. Esto también está en el código: si el LLM intenta ir a la
   web sin buscar antes en los PDFs, el código busca en los PDFs primero.
3. Si no encuentra la respuesta en los documentos, lo dice ("No encontré esto en los documentos") y
   después busca en la web.
4. Lo que viene de la web va aparte, marcado como información externa.
5. Al final siempre pone las fuentes: documento y página, o las URLs.
6. No inventa. Si no lo encuentra en ningún lado, dice que no sabe.

## Instalación

Se necesita Python 3.11 o superior, una clave de [Groq](https://console.groq.com) y una de
[Tavily](https://app.tavily.com) (las dos son gratis).

```powershell
git clone https://github.com/LVanesa6/prisma-rag-pensiones.git
cd prisma-rag-pensiones
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # luego poner las claves en el archivo .env
python ingesta.py           # crea la base vectorial (solo la primera vez)
streamlit run app.py        # abre la app en http://localhost:8501
```

También se puede usar desde la consola con `python cli.py`. En los dos casos la conversación se
termina escribiendo `salir`.

## La app

- **Pregúntale a Prisma:** el chat. Debajo de cada respuesta se puede abrir "Cómo llegó a esta respuesta"
  para ver las tools que usó, los argumentos y las fuentes. Se puede escribir o preguntar por voz con el
  micrófono (el audio se pasa a texto con Whisper, también en Groq).
- **Mi pensión:** pones tus datos en la barra de la izquierda y te muestra un resumen de tu caso
  (usa las mismas calculadoras, sin el LLM).
- **Antes y después:** una tabla con los cambios entre las tres leyes y una línea de tiempo de la reforma.

## Ejemplos

| Pregunta | Qué hace |
|---|---|
| ¿Qué es el régimen de transición? | Busca en los documentos y responde con la Ley 2381, art. 75, pág. 29 |
| Soy hombre, tengo 52 años y 870 semanas. ¿Quedo en transición? | Usa `analizar_mis_semanas`: llegaría a unas 887 semanas en abril de 2027 y no alcanza las 900 |
| Gano 6 millones, ¿a dónde va mi aporte? | Usa `distribuir_aporte`: $644.333 a Colpensiones y $315.667 al fondo privado |
| ¿Qué votó la Cámara en octubre de 2026 sobre la reforma? | No está en los PDFs: lo dice, busca en la web y cita las URLs |
| ¿Quién ganó el último mundial? | Dice que eso no es de su tema y no usa tools |

## Batería de pruebas e informe

- `informe/bateria_de_pruebas.md`: la tabla con las 12 preguntas (7 correctas, 3 parciales y 2 incorrectas).
- `informe/informe_tecnico.pdf`: el informe, con el análisis de los dos casos que fallaron.

La batería se corre con `python bateria.py`.

## Limitaciones

- Las calculadoras dan estimaciones. La cifra oficial la da Colpensiones o el fondo de pensiones.
- La búsqueda semántica falla con números exactos y con listas largas dentro de la sentencia.
- Con el plan gratis de Groq se pueden hacer pocas preguntas por día.

## Uso de inteligencia artificial

Usé Claude (Claude Code) como apoyo para programar y para redactar parte de la documentación. Revisé el
código, verifiqué las cifras contra el texto de las leyes y armé y califiqué la batería de pruebas.
