
from pydantic import BaseModel, Field
from typing import Optional, Literal, List
from datetime import datetime
from decimal import Decimal


# Estados disponibles para un pedido.
EstadoPedido = Literal[
    "pendiente",
    "en_preparacion",
    "listo",
    "entregado",
    "cancelado"
]


# Informacion de cada producto dentro de un pedido.
class DetallePedido(BaseModel):
    id_detalle: int
    id_pedido: int
    id_producto: int
    nombre_producto: str
    cantidad: int
    precio_unitario: Decimal
    subtotal: Decimal


# Informacion completa de un pedido.
class Pedido(BaseModel):
    id_pedido: int
    id_cliente: int
    id_administrador: Optional[int] = None
    estado: EstadoPedido
    total: Decimal
    visible_en_historial: bool
    fecha_creacion: datetime
    fecha_inicio_preparacion: Optional[datetime] = None
    fecha_listo: Optional[datetime] = None
    fecha_entrega: Optional[datetime] = None
    observaciones: Optional[str] = None
    detalles: List[DetallePedido] = Field(default_factory=list)


# Datos que recibimos cuando un cliente crea un pedido.
class CrearDetallePedido(BaseModel):
    id_producto: int
    cantidad: int = Field(gt=0)


class CrearPedido(BaseModel):
    detalles: List[CrearDetallePedido] = Field(min_length=1)
    observaciones: Optional[str] = None


# Datos que recibimos para actualizar el estado de un pedido.
class ActualizarEstadoPedido(BaseModel):
    estado: EstadoPedido
