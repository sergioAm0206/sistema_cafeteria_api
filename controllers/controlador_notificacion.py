
from fastapi import APIRouter, HTTPException, status, Depends

from models.notificacion import Notificacion
from services.servicio_notificacion import servicio_notificacion
from services.servicio_autorizacion import verificar_token


# Define las rutas relacionadas con las notificaciones.
router = APIRouter(
    prefix="/notificaciones",
    tags=["Notificaciones"]
)


# Endpoint para consultar todas las notificaciones del usuario.
@router.get("", response_model=list[Notificacion])
def listar_notificaciones(
    datos_token: dict = Depends(verificar_token)
):

    try:

        # Obtiene las notificaciones del usuario autenticado.
        notificaciones = servicio_notificacion.consultar_notificaciones(
            datos_token["id_usuario"]
        )

        return notificaciones

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar las notificaciones."
        )


# Endpoint para consultar las notificaciones no leídas.
@router.get("/no-leidas", response_model=list[Notificacion])
def listar_notificaciones_no_leidas(
    datos_token: dict = Depends(verificar_token)
):

    try:

        # Obtiene las notificaciones no leídas del usuario.
        notificaciones = servicio_notificacion.consultar_no_leidas(
            datos_token["id_usuario"]
        )

        return notificaciones

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al consultar las notificaciones no leídas."
        )


# Endpoint para marcar una notificación como leída.
@router.put("/{id_notificacion}/leer")
def marcar_notificacion_leida(
    id_notificacion: int,
    datos_token: dict = Depends(verificar_token)
):

    try:

        # Marca como leída únicamente una notificación propia.
        resultado = servicio_notificacion.marcar_como_leida(
            id_notificacion,
            datos_token["id_usuario"]
        )

        if not resultado:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notificación no encontrada."
            )

        return {
            "mensaje": "Notificación marcada como leída correctamente."
        }

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar la notificación."
        )
