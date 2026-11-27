
from pydantic import BaseModel
from typing import Optional, Literal
from datetime import datetime


# Datos que recibimos cuando un usuario inicia sesión.
class DatosLogin(BaseModel):
    correo: str
    password: str


# Datos que recibimos cuando un usuario se registra.
class DatosRegistro(BaseModel):
    nombre: str
    apellido: str
    correo: str
    password: str
    telefono: Optional[str] = None


# Información del usuario que podemos devolver a la aplicación móvil.
class UsuarioRespuesta(BaseModel):
    id_usuario: int
    nombre: str
    apellido: str
    correo: str
    telefono: Optional[str] = None
    rol: Literal["Cliente", "Administrador"]
    activo: bool
    fecha_registro: datetime
    fecha_actualizacion: datetime


# Respuesta que enviamos cuando el inicio de sesión es exitoso.
class RespuestaLogin(BaseModel):
    mensaje: str
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioRespuesta
