from fastapi import APIRouter, HTTPException

from models.usuario import DatosLogin, RespuestaLogin
from services.servicio_autenticacion import autenticar_usuario


# Define las rutas relacionadas con la autenticación.
router = APIRouter(
    prefix="/auth",
    tags=["Autenticación"]
)


# Endpoint que recibe las credenciales y valida el acceso.
@router.post("/login", response_model=RespuestaLogin)
def iniciar_sesion(datos: DatosLogin):

    # Intenta autenticar al usuario.
    resultado = autenticar_usuario(
        datos.correo,
        datos.password
    )

    # Si las credenciales son incorrectas o la cuenta está inactiva.
    if resultado is None:
        raise HTTPException(
            status_code=401,
            detail="Correo o contraseña inválidos"
        )

    # Devuelve los datos del usuario y su token JWT.
    return resultado