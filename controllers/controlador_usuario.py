
from fastapi import APIRouter, HTTPException, status, Depends

from models.usuario import DatosRegistro, UsuarioRespuesta
from services.servicio_usuario import (
    registrar_usuario,
    obtener_usuarios,
    promover_usuario
)
from services.servicio_autorizacion import verificar_administrador


# Define las rutas relacionadas con los usuarios.
router = APIRouter(
    prefix="/usuarios",
    tags=["Usuarios"]
)


# Endpoint para registrar un nuevo cliente.
@router.post(
    "",
    response_model=UsuarioRespuesta,
    status_code=status.HTTP_201_CREATED
)
def crear_usuario(datos: DatosRegistro):

    try:

        # Registra al usuario en la base de datos.
        usuario = registrar_usuario(
            datos.nombre,
            datos.apellido,
            datos.correo,
            datos.password,
            datos.telefono
        )

        return usuario

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


# Endpoint para consultar todos los usuarios.
# Solamente pueden acceder los administradores.
@router.get("")
def listar_usuarios(
    datos_token: dict = Depends(verificar_administrador)
):

    try:

        # Obtiene los usuarios registrados.
        usuarios = obtener_usuarios()

        return usuarios

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar los usuarios"
        )


# Endpoint para promover un cliente a Administrador.
# Solamente puede utilizarlo el administrador principal (ID 1).
@router.put("/{id_usuario}/promover")
def promover_cliente(
    id_usuario: int,
    datos_token: dict = Depends(verificar_administrador)
):

    # Comprueba que quien solicita la promoción
    # sea el administrador principal.
    if datos_token.get("id_usuario") != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solamente el administrador principal puede promover usuarios."
        )

    try:

        # Promueve al cliente en la base de datos.
        usuario = promover_usuario(id_usuario)

        return {
            "mensaje": "Usuario promovido a Administrador correctamente.",
            "usuario": usuario
        }

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al promover al usuario."
        )
