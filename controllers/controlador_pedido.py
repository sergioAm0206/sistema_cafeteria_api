
from fastapi import APIRouter, HTTPException, Depends
from fastapi import status

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from jose import jwt, JWTError

from database.conexion import Conexion
from services.servicio_pedido import ServicioPedido
from services.servicio_autenticacion import CLAVE_SECRETA, ALGORITMO

from models.pedido import (
    Pedido,
    CrearPedido,
    ActualizarEstadoPedido
)


# Crea el router para las rutas de pedidos.
router = APIRouter(
    prefix="/pedidos",
    tags=["Pedidos"]
)


# Configura la autenticacion mediante Bearer Token.
esquema_bearer = HTTPBearer(auto_error=False)


# Verifica que el usuario tenga un token valido
# y que siga activo en la base de datos.
def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_bearer)
):

    if credenciales is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere un token de autenticacion."
        )

    token = credenciales.credentials

    # Decodificar y verificar el token JWT.
    try:
        datos_token = jwt.decode(
            token,
            CLAVE_SECRETA,
            algorithms=[ALGORITMO]
        )

        id_usuario = datos_token.get("id_usuario")

        if id_usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token invalido."
            )

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalido o expirado."
        )

    # Consultar el usuario directamente en MySQL.
    conexion = Conexion().conectar()

    try:
        with conexion.cursor() as cursor:

            cursor.execute("""
                SELECT id_usuario, rol, activo
                FROM usuarios
                WHERE id_usuario = %s
                LIMIT 1
            """, (id_usuario,))

            usuario = cursor.fetchone()

    finally:
        conexion.close()

    if not usuario or not usuario["activo"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario no existe o esta desactivado."
        )

    return {
        "id_usuario": usuario["id_usuario"],
        "rol": usuario["rol"]
    }


# Verificar que el usuario sea administrador.
def verificar_administrador(
    usuario: dict = Depends(obtener_usuario_actual)
):

    if usuario["rol"] != "Administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos de administrador."
        )

    return usuario


# Verificar que el usuario sea cliente.
def verificar_cliente(
    usuario: dict = Depends(obtener_usuario_actual)
):

    if usuario["rol"] != "Cliente":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta operacion solamente esta permitida para clientes."
        )

    return usuario


# Instancia del servicio de pedidos.
servicio_pedido = ServicioPedido()


# --------------------------------------------------
# REGISTRAR UN PEDIDO
# --------------------------------------------------

@router.post(
    "",
    response_model=Pedido,
    status_code=status.HTTP_201_CREATED
)
def registrar_pedido(
    datos: CrearPedido,
    usuario: dict = Depends(verificar_cliente)
):

    try:
        pedido = servicio_pedido.crear_pedido(
            usuario["id_usuario"],
            datos.model_dump()
        )

        return pedido

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


# --------------------------------------------------
# CONSULTAR TODOS LOS PEDIDOS
# SOLAMENTE ADMINISTRADORES
# --------------------------------------------------

@router.get(
    "",
    response_model=list[Pedido]
)
def consultar_pedidos(
    usuario: dict = Depends(verificar_administrador)
):

    return servicio_pedido.consultar_pedidos()


# --------------------------------------------------
# CONSULTAR PEDIDOS PENDIENTES
# SOLAMENTE ADMINISTRADORES
# RESPETA EL ORDEN FIFO
# --------------------------------------------------

@router.get(
    "/pendientes",
    response_model=list[Pedido]
)
def consultar_pedidos_pendientes(
    usuario: dict = Depends(verificar_administrador)
):

    return servicio_pedido.consultar_pedidos_pendientes()


# --------------------------------------------------
# CONSULTAR LOS PEDIDOS DEL CLIENTE
# --------------------------------------------------

@router.get(
    "/mis-pedidos",
    response_model=list[Pedido]
)
def consultar_mis_pedidos(
    usuario: dict = Depends(verificar_cliente)
):

    return servicio_pedido.consultar_pedidos_cliente(
        usuario["id_usuario"]
    )


# --------------------------------------------------
# CONSULTAR UN PEDIDO POR SU ID
# --------------------------------------------------

@router.get(
    "/{id_pedido}",
    response_model=Pedido
)
def consultar_pedido(
    id_pedido: int,
    usuario: dict = Depends(obtener_usuario_actual)
):

    if id_pedido <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El ID del pedido debe ser mayor que cero."
        )

    pedido = servicio_pedido.consultar_pedido(id_pedido)

    if pedido is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El pedido no existe."
        )

    # Los clientes solamente pueden consultar sus pedidos.
    if usuario["rol"] == "Cliente":

        if pedido["id_cliente"] != usuario["id_usuario"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para consultar este pedido."
            )

        if not pedido["visible_en_historial"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El pedido no esta disponible en tu historial."
            )

    elif usuario["rol"] != "Administrador":

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para consultar pedidos."
        )

    return pedido


# --------------------------------------------------
# ACTUALIZAR EL ESTADO DE UN PEDIDO
# SOLAMENTE ADMINISTRADORES
# --------------------------------------------------

@router.patch(
    "/{id_pedido}/estado",
    response_model=Pedido
)
def actualizar_estado_pedido(
    id_pedido: int,
    datos: ActualizarEstadoPedido,
    usuario: dict = Depends(verificar_administrador)
):

    if id_pedido <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El ID del pedido debe ser mayor que cero."
        )

    try:
        pedido = servicio_pedido.actualizar_estado(
            id_pedido,
            usuario["id_usuario"],
            datos.estado
        )

        if pedido is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El pedido no existe."
            )

        return pedido

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )


# --------------------------------------------------
# CANCELAR UN PEDIDO
# SOLAMENTE EL CLIENTE PROPIETARIO
# --------------------------------------------------

@router.patch(
    "/{id_pedido}/cancelar",
    response_model=Pedido
)
def cancelar_pedido(
    id_pedido: int,
    usuario: dict = Depends(verificar_cliente)
):

    if id_pedido <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El ID del pedido debe ser mayor que cero."
        )

    try:
        pedido = servicio_pedido.cancelar_pedido(
            id_pedido,
            usuario["id_usuario"]
        )

        if pedido is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El pedido no existe o no te pertenece."
            )

        return pedido

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )
