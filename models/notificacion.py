
from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime


# Tipos de notificaciones disponibles.
TipoNotificacion = Literal[
    "nuevo_pedido",
    "pedido_listo",
    "pedido_actualizado"
]


# Información de una notificación.
class Notificacion(BaseModel):

    id_notificacion: int
    id_usuario: int
    id_pedido: Optional[int] = None

    tipo: TipoNotificacion
    titulo: str
    mensaje: str

    leida: bool
    enviada: bool

    fecha_creacion: datetime
    fecha_envio: Optional[datetime] = None
