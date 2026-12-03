# Verificación realizada — 2 de diciembre de 2026 (America/Lima)

## Proyecto

Ubicación confirmada: curso Innovación Disruptiva y Transformación Digital, Ciclo II, Clases/Clase 12/sma-incidentes. Se leyó el enunciado disponible en Descargas sin el sufijo "(1)" y los tutoriales p02, p04, p05, p06 y p07 de la copia del repositorio del curso. Se revisó el esqueleto parcial anterior.

Implementación: tres agentes, selección por Agent Cards en modo Gemini, dos contenedores HTTP, SDK A2A 1.3.0 con protobuf, MCP 2.3.0 con dos tools y un resource, bucle manual y matriz de prioridad. Gemini sustituye Anthropic según la aclaración del usuario.

## Pruebas locales

Resultado observado: **22 passed in 6.29s**, Python 3.14, entorno Poetry del proyecto.

Cobertura: nueve combinaciones de prioridad, entradas inválidas, búsqueda normalizada, MCP real por stdio, lectura del recurso, validación de herramientas y observaciones del bucle, límite de pasos, falta de clave, construcción del adaptador Gemini con transporte sustituido, tres Agent Cards, flujo A2A real por HTTP y rechazo de respuesta sin impacto.

Poetry: `poetry check --lock` -> `All set!`. Versiones exactas resueltas en poetry.lock, incluido google-genai 3.7.0.

## Docker

Docker Desktop 4.100.1, Engine 29.9.3, Compose v5.7.1. Imagen construida con Python 3.12-slim.

Dos contenedores saludables y activos en **modo mock**:

- sma-incidentes-coordinador-1: puerto 9200; IP observada 172.22.0.3.
- sma-incidentes-especialistas-1: puertos 9201 y 9202; IP observada 172.22.0.2.

Red bridge: sma-incidentes_sma. Las IP son efímeras; el descubrimiento usa DNS de Compose.

Caso distribuido: completado. Los tres agentes emitieron SUBMITTED, WORKING y COMPLETED; se descubrieron y usaron ambas herramientas MCP; se leyó el catálogo; respuesta recibió el mismo artefacto y task_id de impacto; calcular_prioridad devolvió P1 y el plan utilizó ese resultado.

Evidencia completa: `evidencias/mock-20261202-224958/`. `05-validacion.txt` informa OK, mock, P1, 3 agentes y artefacto_impacto_reutilizado=true. Incluye las tres fichas JSON, logs, resultado.json y configuración/red. La carpeta anterior contiene una captura parcial por la salida de progreso de docker cp en PowerShell 5.1; el script fue corregido y luego terminó correctamente.

## Credenciales y publicación

No se creó ni leyó un .env real. .env.example tiene GEMINI_API_KEY vacío.
Repositorio privado creado por solicitud posterior del usuario: https://github.com/Fernando-FA/sma-incidentes. Rama local: main; remoto: origin. Código subido a main con autorización explícita del usuario. git check-ignore confirmó .env, .env.local y .env.production excluidos; .env.example permanece incluido.
.dockerignore excluye las credenciales. Se verificó que /app/.env no existe en el contenedor y que el modo mock tiene la API key vacía.

## Pendiente de Gemini

Copiar .env.example a .env en esta misma carpeta y colocar la clave localmente.
Ejecutar solo compose.yaml (sin compose.mock.yaml), recrear contenedores y lanzar el cliente o scripts/evidencias.ps1 -Modo gemini.

Pendiente: autenticación real, disponibilidad/cuota del modelo gemini-2.5-flash-lite, selección real por capacidades, llamadas de herramienta propuestas por Gemini y revisión de la calidad del plan. Las pruebas mock no prueban esas decisiones.

El informe PDF, capturas de navegador, datos de integrantes y video son entregas posteriores. Los archivos del proyecto ya se subieron al repositorio privado. El estudiante grabará el video; no se ha subido ningún video.
