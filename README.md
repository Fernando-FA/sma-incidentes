# SMA de triaje de incidentes TI

Proyecto académico del curso **Innovación Disruptiva y Transformación Digital** — Maestría en Gobierno de TI, UNMSM (Ciclo II).
Repositorio: [github.com/Fernando-FA/sma-incidentes](https://github.com/Fernando-FA/sma-incidentes) (privado).

## ¿Qué hace?

Es un **sistema multiagente (SMA)** que recibe un incidente de TI y devuelve un plan de atención.

Caso de ejemplo (aseguradora ficticia **Horizonte**): *el portal de emisión falla y los corredores no pueden emitir pólizas*. El texto está en `examples/incidente.txt`.

Tres agentes con IA (Gemini) colaboran:

| Agente | Qué hace | Puerto |
|---|---|---|
| **Coordinador** | Recibe el incidente, elige a qué especialista delegar y resume el resultado | 9200 |
| **Impacto** | Consulta el catálogo de servicios (vía MCP) y evalúa a quién afecta | 9201 |
| **Respuesta** | Calcula la prioridad (P1–P4) y propone acciones | 9202 |

Resultado esperado: **prioridad P1**, iniciar la atención en 15 minutos, responsables, acciones, comunicación y condiciones de escalamiento.

> El sistema **solo propone** acciones; no modifica ninguna infraestructura.

## ¿Cómo funciona? (explicación funcional)

Funciona como una **mesa de ayuda con tres especialistas**:

1. **Llega el incidente**, descrito en lenguaje natural, por ejemplo: *"el portal de emisión falla y los corredores no pueden emitir pólizas"*.
2. **El coordinador lee el caso** y decide a qué especialista pedirle cada parte del análisis, según lo que cada uno declara saber hacer.
3. **El especialista de impacto investiga** en el catálogo de servicios de la empresa: qué sistema falló, de qué depende, qué procesos de negocio afecta y quién es el responsable. Con eso **juzga qué tan grave es** (impacto alto, medio o bajo).
4. **El especialista de respuesta decide la urgencia** y aplica la **matriz de prioridad** de la empresa: impacto × urgencia = P1, P2, P3 o P4. Luego **redacta las recomendaciones**: acciones, responsables, comunicación a corredores, cómo validar la recuperación y cuándo escalar.
5. **El coordinador entrega un informe final** que separa los **hechos** de las **hipótesis** y lista los pendientes.

### ¿Qué decide la IA y qué es fijo?

| Parte | ¿Quién la hace? |
|---|---|
| Entender el incidente | **Gemini (IA)** |
| Elegir qué especialista atiende cada etapa | **Gemini (IA)** |
| Decidir el impacto y la urgencia (1 alto, 2 medio, 3 bajo) | **Gemini (IA)** |
| Convertir impacto × urgencia en P1–P4 | **Regla fija** (matriz de prioridad, como en ITIL), para que la prioridad sea consistente y auditable |
| Datos del catálogo (servicios, dependencias, responsables) | **Datos ficticios fijos**, consultados como si fueran la CMDB de la empresa |
| Recomendaciones, plan de comunicación e informe final | **Gemini (IA)**: el texto se redacta en cada ejecución y su redacción varía |

En resumen: **con API key, nada del resultado está escrito de antemano**. Si cambia el incidente, cambian el impacto, la urgencia, la prioridad y las recomendaciones. Las respuestas fijas solo existen en el **modo simulado**, que sirve para ensayar y está rotulado como SIMULADO.

### Dos casos de ejemplo

| Caso | Archivo | Situación | Resultado esperado |
|---|---|---|---|
| **Grave** | `examples/incidente.txt` | Portal de emisión caído para todos los corredores, sin alternativa manual | Impacto 1 × Urgencia 1 → **P1**: iniciar la atención en 15 min |
| **Moderado** | `examples/incidente-p3.txt` | Portal de consulta lento con falla parcial, con alternativa por correo | Probablemente Impacto 2 × Urgencia 2 → **P3**: iniciar la atención en 240 min |

En el caso moderado, Gemini decide los valores. Si elige otra combinación, la prioridad puede variar, por ejemplo P4. Eso demuestra que el resultado no está fijo.

## Tecnologías que demuestra

| Concepto | Dónde se ve |
|---|---|
| **LLM con herramientas** (function calling) | Cada agente usa Gemini y decide qué herramienta llamar (`sma/llm.py`) |
| **MCP** (Model Context Protocol) | Servidor propio con 2 herramientas y 1 recurso: `buscar_servicio`, `consultar_dependencias`, `catalogo://servicios` (`sma/catalogo.py`) |
| **A2A** (Agent-to-Agent) | Los agentes se descubren con *Agent Cards* y se envían tareas por HTTP con estados `SUBMITTED → WORKING → COMPLETED` (`sma/app.py`, `sma/transport.py`) |
| **Selección por capacidades** | Gemini elige el especialista leyendo sus fichas; no hay nombres fijos en el código (`sma/agents.py`) |
| **Distribución** | Dos contenedores Docker que se comunican por red |

## Requisitos

- **Docker Desktop** encendido.
- Una **API key de Gemini** gratuita ([Google AI Studio](https://aistudio.google.com/apikey)). Solo se necesita para el modo real; el modo simulado funciona sin clave.

## Uso paso a paso

Abre una terminal (PowerShell o la terminal de VS Code) **dentro de la carpeta `sma-incidentes`**.

### 1. Configurar la clave (solo la primera vez)

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Pega tu clave en `GEMINI_API_KEY=` y guarda. El archivo `.env` **no se sube a Git**.

### 2. Levantar los agentes

```powershell
docker compose -f compose.yaml up --build -d --wait
docker compose ps
```

Deben aparecer dos contenedores en estado **healthy**: `coordinador` y `especialistas`. Quedan esperando incidentes; levantarlos no gasta cuota de Gemini.

### 3. Enviar el incidente

Usa **dos terminales**:

```powershell
# Terminal 1 — ver lo que hacen los agentes en tiempo real
docker compose logs --tail 0 -f coordinador especialistas
```

```powershell
# Terminal 2 — caso grave (P1)
docker compose exec -T coordinador python -m sma.client --url http://coordinador:9200

# Terminal 2 — caso moderado (P3)
docker compose exec -T coordinador python -m sma.client --url http://coordinador:9200 --file /app/examples/incidente-p3.txt
```

Verás seis avances numerados y luego el reporte final:

```
[1] Coordinador: descubriendo especialistas por sus Agent Cards.
[2] Impacto: buscando el servicio en el catálogo MCP.
[3] Impacto: consultando dependencias del servicio.
[4] Respuesta: evaluación de impacto recibida; preparando la atención.
[5] Respuesta: prioridad calculada → P1 (impacto 1, urgencia 1).
[6] Coordinador: evaluaciones completadas; entregando el plan final.
... A2A | Coordinador de triaje | COMPLETED
```

### 4. Detener

```powershell
docker compose down
```

## Modo simulado (sin clave, para ensayar)

Usa respuestas fijas en lugar de Gemini. Sirve para ensayar la demostración **sin gastar cuota**. MCP, A2A y Docker funcionan igual; lo único simulado es la decisión del LLM, y la salida aparece rotulada como **SIMULADO**.

```powershell
docker compose -f compose.yaml -f compose.mock.yaml up --build -d --force-recreate --wait
docker compose exec -T coordinador python -m sma.client --url http://coordinador:9200
```

Para volver al modo real con Gemini:

```powershell
docker compose -f compose.yaml up -d --force-recreate --wait
```

## Cuota gratuita de Gemini

- El plan gratuito limita las **solicitudes por día y por modelo**. Cada ejecución completa hace unas **10 solicitudes**.
- Modelo por defecto: `gemini-3.5-flash-lite`. Si se agota, cambia `GEMINI_MODEL` en `.env` por otro *flash-lite* (por ejemplo `gemini-3.1-flash-lite` o `gemini-2.5-flash-lite`) y recrea los contenedores con el comando de arriba.
- Recomendación: ensaya en modo simulado y usa Gemini solo para la ejecución final o la grabación.

## Problemas comunes

| Mensaje | Causa | Solución |
|---|---|---|
| `Gemini no respondió (código 429)` | Se agotó la cuota diaria del modelo | Esperar al reinicio o cambiar de modelo en `.env` |
| `Gemini no respondió (código 404)` | El modelo no está disponible para tu cuenta | Usar un modelo *flash-lite* reciente |
| `Falta GEMINI_API_KEY` | No existe `.env` o la clave está vacía | Repetir el paso 1 |
| Puerto 9200 ocupado | Ya hay otra instancia corriendo | `docker compose down` |

No hay reintentos automáticos, para no gastar cuota. Si Gemini falla, la tarea termina en **FAILED** con el motivo.

## Cómo funciona por dentro

```mermaid
flowchart LR
    U[Cliente] -->|A2A| C
    subgraph P1["Contenedor coordinador"]
      C["Coordinador + Gemini"]
    end
    subgraph P2["Contenedor especialistas"]
      I["Impacto + Gemini"]
      R["Respuesta + Gemini"]
      M["Servidor MCP<br/>catálogo de servicios"]
      T["calcular_prioridad"]
      I <-->|MCP| M
      R --> T
    end
    C <-->|A2A HTTP 9201| I
    C <-->|A2A HTTP 9202| R
```

1. El cliente envía el incidente al **coordinador** por A2A.
2. El coordinador lee las *Agent Cards* de los especialistas (`directorio.docker.json`) y **Gemini elige** quién evalúa el impacto.
3. El agente de **impacto** descubre las herramientas MCP, consulta el catálogo y las dependencias, y devuelve su evaluación.
4. El coordinador pide a Gemini elegir quién propone la respuesta y le **adjunta la evaluación de impacto completa**.
5. El agente de **respuesta** llama a `calcular_prioridad` (matriz impacto × urgencia) y propone acciones.
6. El coordinador **resume** ambos resultados y entrega el plan final.

Cada agente tiene sus propias instrucciones y su propia conversación con Gemini.

## Evidencias para el informe

```powershell
# Con los contenedores levantados (mock o gemini):
powershell -ExecutionPolicy Bypass -File .\scripts\evidencias.ps1 -Modo mock
# Pruebas automáticas:
.\.venv\Scripts\python.exe -m pytest -q
```

El script guarda en `evidencias/` las versiones, las tres Agent Cards, el descubrimiento MCP, los estados A2A, el resultado final y los logs.

Fichas de los agentes, para verlas en el navegador:

- Coordinador: <http://127.0.0.1:9200/.well-known/agent-card.json>
- Impacto: <http://127.0.0.1:9201/.well-known/agent-card.json>
- Respuesta: <http://127.0.0.1:9202/.well-known/agent-card.json>

> **No muestres en capturas ni en el video** el archivo `.env`, `docker inspect` ni `docker compose config`, porque pueden exponer la clave.

Guía del informe: `docs/guia-informe.md`. Registro de verificación: `docs/VERIFICACION.md`.

## Estructura del proyecto

| Archivo | Contenido |
|---|---|
| `sma/agents.py` | Lógica de los tres agentes y coordinación |
| `sma/prompts.py` | Instrucciones de cada agente |
| `sma/llm.py` | Conexión con Gemini y bucle de llamadas a herramientas |
| `sma/catalogo.py` | Servidor MCP (catálogo ficticio) |
| `sma/mcp_client.py` | Cliente MCP |
| `sma/priority.py` | Matriz de prioridad P1–P4 |
| `sma/app.py` | Servidores A2A y Agent Cards |
| `sma/transport.py` | Descubrimiento y envío de tareas A2A |
| `sma/client.py` | Cliente que envía el incidente |
| `sma/mock_llm.py` | Respuestas fijas del modo simulado |
| `tests/` | Pruebas automáticas (sin Gemini) |

## Desarrollo local sin Docker (opcional)

```powershell
py -m pip install --user "poetry==2.5.2"
py -m poetry install
py -m poetry run python -m pytest -q
$env:LLM_MODE = "mock"
py -m poetry run python -m sma.app        # terminal 1
py -m poetry run python -m sma.client     # terminal 2
```

Detén Docker antes (`docker compose down`) para liberar los puertos.

## Versiones

Python 3.12 (Docker), Poetry 2.5.2, `mcp==2.3.0`, `a2a-sdk[http-server]==1.3.0`, `google-genai` (API `v1beta`), `uvicorn==0.54.0`, `httpx==0.28.1`. Versiones exactas en `poetry.lock`.

Se usa Gemini en lugar de Anthropic con autorización docente. Basado en los [tutoriales del curso](https://github.com/FISI-SM/intelligent-systems-repo/tree/main/Agentes-LLM):

| Tutorial | Aplicación en este proyecto |
|---|---|
| p01 | Gemini genera texto (por sí solo no es un agente) |
| p02 | Bucle manual con herramienta propia (`sma/llm.py`, `sma/priority.py`) |
| p04 | Servidor MCP con 2 tools y 1 resource (`sma/catalogo.py`) |
| p05 | Descubrimiento MCP y adaptación a Gemini (`sma/agents.py`) |
| p06 | Agent Cards, estados y artefactos A2A (`sma/app.py`) |
| p07 | Directorio, selección por capacidades y colaboración |

## Comparación con JADE

| JADE | Este proyecto |
|---|---|
| Agente con Behaviour | Ejecutor A2A + instrucciones + bucle LLM |
| DF (páginas amarillas) | Directorio de URLs y Agent Cards |
| Selección de servicios codificada | Gemini elige según las capacidades anunciadas |
| ACLMessage / FIPA | Message, Task, estados y Artifact de A2A |
| Funciones del dominio | Tools y resource del servidor MCP |
| Contenedores JADE | Dos contenedores Docker comunicados por HTTP |

## Límites del prototipo

- Datos ficticios; las tareas se guardan en memoria y se pierden al reiniciar.
- Sin autenticación A2A ni alta disponibilidad; solo red local de demostración.
- La causa raíz y la aprobación de las acciones siguen a cargo de personas.
