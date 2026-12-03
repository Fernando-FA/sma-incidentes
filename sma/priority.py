"""Matriz didáctica local; no constituye un SLA de una aseguradora real."""
PRIORITY_SCHEMA = {
    "name": "calcular_prioridad",
    "description": "Calcula prioridad y objetivo de atención con impacto y urgencia de 1 (alto) a 3 (bajo).",
    "parameters": {
        "type": "object",
        "properties": {
            "impacto": {"type": "integer", "minimum": 1, "maximum": 3},
            "urgencia": {"type": "integer", "minimum": 1, "maximum": 3},
            "justificacion": {"type": "string", "minLength": 1},
        },
        "required": ["impacto", "urgencia", "justificacion"],
        "additionalProperties": False,
    },
}

def calcular_prioridad(impacto: int, urgencia: int, justificacion: str):
    if type(impacto) is not int or type(urgencia) is not int or impacto not in (1, 2, 3) or urgencia not in (1, 2, 3):
        raise ValueError("Impacto y urgencia deben ser enteros entre 1 y 3")
    matrix = (("P1", "P2", "P3"), ("P2", "P3", "P4"), ("P3", "P4", "P4"))
    priority = matrix[impacto - 1][urgencia - 1]
    return {"prioridad": priority, "objetivo_atencion_min": {"P1": 15, "P2": 30, "P3": 240, "P4": 480}[priority],
            "impacto": impacto, "urgencia": urgencia, "justificacion": justificacion,
            "politica": "Matriz ficticia para la demostración académica"}
