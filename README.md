# SMA de triaje de incidentes TI — UNMSM

Repositorio privado creado: [https://github.com/Fernando-FA/sma-incidentes](https://github.com/Fernando-FA/sma-incidentes).

Proyecto académico de Innovación Disruptiva y Transformación Digital, Ciclo II de la Maestría en Gobierno de TI. Aseguradora **Horizonte**, completamente ficticia.

Caso: **el portal de emisión falla y los corredores no pueden emitir pólizas**. El archivo `examples/incidente.txt` concreta la demostración: interrupción total, todos los corredores afectados, sin alternativa manual y causa no confirmada. El sistema propone acciones; no cambia infraestructura.

## Arquitectura y comportamiento

```mermaid
flowchart LR
    U[Cliente A2A] --> C
    subgraph P1["Contenedor coordinador"]
      C["Coordinador + Gemini"]
      D["Directorio de URLs"]
      D --> C
    end
    subgraph P2["Contenedor especialistas"]
      I["Impacto + Gemini"]
      R["Respuesta + Gemini"]
      M["Servidor MCP propio"]
      T["calcular_prioridad"]
      I <-->|stdio MCP| M
      R --> T
    end
    C <-->|HTTP A2A 9201| I
    C <-->|HTTP A2A 9202| R
```

1. El cliente lee la ficha del coordinador y envía una tarea A2A.
2. El coordinador lee las fichas de las URLs de `directorio.docker.json`. Las tarjetas completas, incluidos los skills, se presentan a Gemini.
3. Gemini elige el agente por sus capacidades y llama `enviar_tarea` para evaluar el impacto. No existe un if por nombre de especialista en la selección productiva.
4. El especialista de impacto descubre las herramientas con `list_tools`, descubre/lee el recurso `catalogo://servicios` y usa las herramientas MCP. Emite un artefacto con evaluación y evidencia.
5. El coordinador presenta las tarjetas restantes a Gemini para elegir quién evaluará la respuesta. Adjunta **el artefacto de impacto completo**, sin depender de que el LLM lo copie.
6. El especialista de respuesta usa el bucle manual para llamar `calcular_prioridad`, observar su salida y proponer acciones. La salida determinista queda en el artefacto.
7. El coordinador sintetiza ambos artefactos y entrega el resultado final.

Las dos etapas son una regla del proceso; **qué agente atiende cada etapa lo decide Gemini**. Cada agente tiene instrucciones propias y una conversación/cliente LLM independiente. Comparten el modelo configurable y pueden usar una misma API key.

Cada tarea emite `SUBMITTED → WORKING → COMPLETED` (en protobuf: `TASK_STATE_...`), actualizaciones de artefacto y, ante errores, `FAILED`. Se usa JSON-RPC/SSE del SDK oficial A2A. Los procesos escuchan en `0.0.0.0`; entre contenedores se usa `http://especialistas:9201` y `http://especialistas:9202`, no localhost. Solo los puertos publicados al equipo se limitan a 127.0.0.1.

## Versiones y referencia del profesor

- Python 3.12 en Docker; proyecto compatible con Python 3.12–3.14.
- Poetry 2.5.2 y `poetry.lock` incluido.
- `mcp==2.3.0`: `MCPServer`, `input_schema`, `is_error`.
- `a2a-sdk[http-server]==1.3.0`: tipos protobuf, `HasField`, `TaskUpdater`.
- `uvicorn==0.54.0`, `httpx==0.28.1`, `python-dotenv==1.2.4`, como el curso.
- `google-genai` sustituye Anthropic por la autorización docente indicada por el estudiante. La versión exacta está en el lock.
- `GEMINI_MODEL=gemini-2.5-flash-lite`, modificable en `.env`.

Se revisó el esqueleto anterior: se conservaron la idea del catálogo, las dos herramientas, el recurso y la distribución 9200/9201/9202, ampliando e integrando el flujo. No se copió ningún archivo de credenciales.

| Tutorial | Aplicación |
|---|---|
| p01 | Gemini genera texto; por sí solo eso no constituye un agente |
| p02 | `sma/llm.py`: bucle escrito a mano y herramienta propia en `priority.py` |
| p03 | Alternativa del curso; aquí se eligió p02, sin Tool Runner de Anthropic |
| p04 | `sma/catalogo.py`: 2 tools y 1 resource |
| p05 | `sma/agents.py`: descubrimiento MCP y adaptación dinámica a Gemini |
| p06 | `sma/app.py` y `sma/transport.py`: tarjetas, estados y artefactos |
| p07 | Directorio, selección por capacidades y colaboración secuencial |

Fuentes: [tutoriales oficiales del curso](https://github.com/FISI-SM/intelligent-systems-repo/tree/main/Agentes-LLM), [SDK oficial de Gemini](https://github.com/googleapis/python-genai), [function calling](https://ai.google.dev/gemini-api/docs/function-calling), [cuotas](https://ai.google.dev/gemini-api/docs/rate-limits). El código no activa facturación ni garantiza disponibilidad/cuota gratuita: depende del proyecto de Google y del modelo.

## Inicio rápido con Docker, sin clave

Desde PowerShell, dentro de esta carpeta:

```powershell
docker version
docker compose version
docker compose -f compose.yaml -f compose.mock.yaml up --build -d --wait
docker compose ps
docker compose exec -T coordinador python -m sma.client --url http://coordinador:9200
```

`compose.mock.yaml` fuerza `LLM_MODE=mock` y vacía la clave dentro de ambos contenedores, aunque exista un `.env`. El modo mock es una **fixture del caso**, rotulada SIMULADO; prueba el código de herramientas, MCP y A2A reales, pero no las decisiones de Gemini. Nunca se activa automáticamente si Gemini falla.

Resultado esperado de la fixture: impacto alto; prioridad **P1**, objetivo de atención de 15 minutos de una matriz académica; revisión de dependencias, comunicación y validación. Las dependencias no se presentan como causas demostradas.

## Probar con Gemini

Crea `.env` **al lado de `compose.yaml`**, en esta carpeta `sma-incidentes`:

```powershell
# Ejecutar una sola vez. No sobrescribir si ya existe una clave local.
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Coloca tu clave en `GEMINI_API_KEY=`, conserva `LLM_MODE=gemini` y el modelo deseado. No pegues la clave en el chat, README, argumentos de comandos ni capturas. `.env` y sus variantes están excluidos de Git y del contexto Docker; solo `.env.example` se conserva. La clave se inyecta en tiempo de ejecución.

```powershell
# Si definiste LLM_MODE=mock en esta terminal, elimina esa variable:
Remove-Item Env:LLM_MODE -ErrorAction SilentlyContinue
# Usar únicamente compose.yaml retira el override simulado.
docker compose -f compose.yaml up --build -d --force-recreate --wait
docker compose exec -T coordinador python -m sma.client --url http://coordinador:9200
powershell -ExecutionPolicy Bypass -File .\scripts\evidencias.ps1 -Modo gemini
```

Verifica en los logs `modo: gemini`, la selección de agentes y la calidad de las acciones. Un healthcheck exitoso comprueba las fichas HTTP, **no autentica Gemini**. Faltan las pruebas reales de credenciales, disponibilidad del modelo, cuota, decisiones del LLM y calidad del texto hasta ejecutar con la clave.

No hay reintento automático ante errores de Gemini, para no multiplicar consumo. Los errores de autenticación/cuota/modelo producen tarea FAILED. Hay 8 pasos máximos por bucle, 4096 tokens máximos de salida por llamada, 60 segundos de timeout por llamada Gemini y 240 por tarea (configurable). Si la cuota gratuita limita una ejecución, espera su restablecimiento o ajusta el modelo a uno habilitado en tu proyecto; no necesitas activar facturación para ejecutar las pruebas mock.

## Windows con Python y Poetry

Docker es suficiente para la demostración distribuida. Para desarrollo local:

```powershell
py --version
py -m pip install --user "poetry==2.5.2"
py -m poetry install
py -m poetry check --lock
py -m poetry run python -m pytest -q
$env:LLM_MODE = "mock"
py -m poetry run python -m sma.app
```

En otra terminal, desde la misma carpeta:

```powershell
py -m poetry run python -m sma.client
py -m poetry run python -m sma.probe_mcp
```

Detén los contenedores antes de iniciar servidores locales en los mismos puertos: `docker compose down`. Las pruebas automatizadas usan 19200–19202 para coexistir con Docker. Para Gemini local, elimina `Env:LLM_MODE`, completa el `.env` y reinicia la aplicación.

En la preparación de este equipo se instaló Poetry en un entorno temporal aislado, sin cambiar el Python global. El entorno del proyecto `.venv` ya permite `.\.venv\Scripts\python.exe -m pytest -q`. La instalación anterior con `py -m poetry` es la instrucción reproducible para otros integrantes.

## Evidencias para el informe y video

```powershell
# Con los contenedores mock activos:
powershell -ExecutionPolicy Bypass -File .\scripts\evidencias.ps1 -Modo mock
# Pruebas locales y log:
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Tee-Object evidencias\pytest.txt
# Seguir tareas en las terminales:
docker compose logs -f coordinador especialistas
# Detener al terminar:
docker compose down
```

El script guarda versiones, estado de los dos contenedores, las tres Agent Cards, descubrimiento/tools/resource MCP, los estados A2A, el artefacto final, comprobación de reutilización del impacto, logs y direcciones de red. Verifica que el resultado diga `mock` o `gemini`, según el modo solicitado. No graba video ni publica nada.

Abre y captura las fichas en el navegador:

- [Coordinador](http://127.0.0.1:9200/.well-known/agent-card.json)
- [Impacto](http://127.0.0.1:9201/.well-known/agent-card.json)
- [Respuesta](http://127.0.0.1:9202/.well-known/agent-card.json)

Captura también las terminales con `A2A_STATE`, `A2A_DISPATCH`, `MCP_DISCOVERY` y `TOOL_RESULT`, y los dos contenedores en Docker Desktop. Para demostrar la red, el log de envío muestra `http://especialistas:...` y `08-red.txt` contiene las IP de los contenedores. Los JSON y logs facilitan preparar capturas, pero no las sustituyen en el informe.

**No captures** el `.env`, `docker inspect` completo ni `docker compose config` expandido: pueden mostrar secretos. Para validar sintaxis sin mostrarlos usa `docker compose config --quiet`.

El enunciado pide equipo de tres, repositorio del grupo, informe PDF y video de hasta 20 minutos con todos los integrantes. El código ya está subido al repositorio privado. Quedan pendientes la validación real con Gemini y el informe final; el estudiante grabará el video. Ver `docs/guia-informe.md`.

## Archivos principales

- `sma/prompts.py`: instrucciones independientes.
- `sma/agents.py`: lógica propia y coordinación por capacidades.
- `sma/llm.py`: integración Gemini y bucle manual validando argumentos.
- `sma/mock_llm.py`: fixture de prueba, aislada del modo Gemini.
- `sma/app.py`: tres ejecutores A2A y Agent Cards.
- `sma/transport.py`: descubrimiento y cliente de estados/artefactos.
- `sma/catalogo.py`, `sma/mcp_client.py`: servidor y cliente MCP.
- `sma/priority.py`: matriz determinista.
- `sma/verify_result.py`: verificación de la colaboración demostrada.
- `tests/`: matriz, MCP real, bucle, adaptador Gemini sin red y A2A real por HTTP.

## Límites del prototipo

Datos ficticios; tareas en memoria, se pierden al reiniciar. El prototipo no implementa autenticación A2A ni alta disponibilidad y se ejecuta en una red de demostración local. No es un sistema productivo de la aseguradora. La cancelación detiene el ejecutor local; no garantiza cancelar una llamada remota ya aceptada. La revisión de propuestas y la confirmación de causa raíz siguen a cargo de personas.

## Comparación con JADE aplicada al caso

| JADE | Implementación actual |
|---|---|
| Agente con Behaviour | Ejecutor A2A, instrucciones y bucle LLM |
| DF / páginas amarillas | Directorio de URLs y Agent Cards |
| Selección codificada de servicios | Gemini selecciona capacidades anunciadas |
| ACLMessage / FIPA | Message, Task, estados y Artifact de A2A |
| Acceso a funciones del dominio | Tools y resource del servidor MCP |
| Plataformas/contenedores JADE | Dos contenedores Docker comunicados por HTTP |
