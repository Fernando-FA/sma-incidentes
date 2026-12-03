# Guía para completar el informe de la tarea

Repositorio privado creado: [https://github.com/Fernando-FA/sma-incidentes](https://github.com/Fernando-FA/sma-incidentes). Código subido a main. Video: lo grabará el estudiante.

Este archivo guía la entrega; no es el informe final ni afirma que Gemini haya sido probado.

1. **Carátula**: UNMSM, Maestría en Gobierno de TI, curso Innovación Disruptiva y Transformación Digital, docente (confirmar), tres integrantes, fecha, enlaces del repositorio y video cuando sean publicados por el grupo.
2. **Introducción**: interrupciones del portal de emisión, impacto en corredores y necesidad de triaje trazable.
3. **Objetivos**: colaborar con tres agentes, distribuir en dos plataformas, descubrir capacidades, intercambiar tareas y usar conocimiento/herramientas.
4. **Propuesta de solución**: arquitectura y secuencia descritas en README; justificar por qué impacto alimenta respuesta.
5. **Contenido adicional**:
   - Requerimientos, Python/Poetry y versiones fijadas.
   - Diferencia entre un LLM que responde texto y un agente que usa herramientas y observa resultados.
   - Diagramas de arquitectura y flujo A2A; comparar con la solución JADE del curso.
   - Configuración Docker: dos servicios y red bridge; mostrar direcciones HTTP internas.
   - Agent Cards: capturas de las tres URLs, skills y supportedInterfaces.
   - MCP: captura de list_tools, list_resources/read_resource y llamadas a ambas tools.
   - Bucle propio: evidencia de calcular_prioridad y de su resultado aplicado al plan.
   - Tareas A2A: SUBMITTED, WORKING, COMPLETED y artefactos correlacionados por task_id.
   - Caso de prueba, resultados observados y límites. Separar resultados mock de Gemini.
6. **Conclusiones**: escribirlas después de la ejecución real; no atribuir decisiones LLM a la fixture.
7. **Referencias**: enunciado, repositorio del profesor y documentación oficial del SDK Gemini.

## Guion sugerido del video (máximo 20 minutos)

- 0–3: integrantes, problema y arquitectura.
- 3–6: versiones, dos contenedores y Agent Cards.
- 6–9: catálogo MCP y herramientas.
- 9–15: caso real con Gemini, tareas A2A y artefacto de impacto alimentando respuesta.
- 15–18: cálculo de prioridad, lectura del plan y comprobación de resultados.
- 18–20: comparación JADE, límites y conclusiones.

Todos los integrantes deben aparecer. Preparar las terminales sin mostrar claves. Completar los enlaces y exportar el informe a PDF antes de la entrega del coordinador del grupo. El código está subido al repositorio privado; el estudiante grabará el video.
