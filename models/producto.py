
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class Producto(BaseModel):
    id_producto: int
    nombre: str
    descripcion: Optional[str] = None
    categoria: str
    precio: float
    imagen_url: Optional[str] = None
    disponible: bool
    fecha_creacion: datetime
    fecha_actualizacion: datetime


class CrearProducto(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    categoria: str
    precio: float
    imagen_url: Optional[str] = None
    disponible: bool = True


class ActualizarProducto(BaseModel):
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    categoria: Optional[str] = None
    precio: Optional[float] = None
    imagen_url: Optional[str] = None
    disponible: Optional[bool] = None
