
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import jwt, JWTError

from services.servicio_autenticacion import CLAVE_SECRETA, ALGORITMO
from database.conexion import Conexion


# Permite recibir el token JWT desde Authorization.
esquema_bearer = HTTPBearer(auto_error=False)


# Verifica el token y consulta el estado y rol actual del usuario.
def verificar_token(
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_bearer)
):

    # Comprueba que se haya enviado un token.
    if credenciales is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No se proporcionó un token de autenticación",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = credenciales.credentials

    try:

        # Decodifica y valida el token JWT.
        datos_token = jwt.decode(
            token,
            CLAVE_SECRETA,
            algorithms=[ALGORITMO]
        )

        # Obtiene el ID del usuario.
        id_usuario = datos_token.get("id_usuario")

        if id_usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )

    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Consulta el estado y el rol actual del usuario en MySQL.
    conexion = Conexion().conectar()

    try:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    id_usuario,
                    rol,
                    activo
                FROM usuarios
                WHERE id_usuario = %s
                LIMIT 1
                """,
                (id_usuario,)
            )

            usuario = cursor.fetchone()

    finally:
        conexion.close()

    # Comprueba que el usuario exista y siga activo.
    if not usuario or not usuario["activo"]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El usuario no existe o está inactivo",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # Actualiza el rol con el valor vigente de MySQL.
    datos_token["rol"] = usuario["rol"]
    datos_token["id_usuario"] = usuario["id_usuario"]

    return datos_token


# Verifica que el usuario tenga actualmente el rol Administrador.
def verificar_administrador(
    datos_token: dict = Depends(verificar_token)
):

    if datos_token.get("rol") != "Administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos de Administrador"
        )

    return datos_token


# Verifica que el usuario sea el administrador principal.
def verificar_administrador_principal(
    datos_token: dict = Depends(verificar_administrador)
):

    if datos_token.get("id_usuario") != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo el administrador principal puede acceder a esta funcionalidad"
        )

    return datos_token
