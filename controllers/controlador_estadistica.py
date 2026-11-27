
from fastapi import APIRouter, Depends
from typing import List

from services.servicio_estadistica import ServicioEstadistica
from services.servicio_autorizacion import verificar_administrador_principal

from models.estadistica import (
    ResumenEstadisticas,
    ProductoMasVendido,
    VentaDiaria,
    VentaPorCategoria,
    HorarioDemanda
)


# Rutas para consultar las estadisticas de ventas.
router = APIRouter(
    prefix="/estadisticas",
    tags=["Estadisticas"],
    dependencies=[Depends(verificar_administrador_principal)]
)


# Consultar el resumen general de las ventas.
@router.get(
    "/resumen",
    response_model=ResumenEstadisticas
)
def obtener_resumen():

    servicio = ServicioEstadistica()

    return servicio.consultar_resumen()


# Consultar los productos mas vendidos.
@router.get(
    "/productos-mas-vendidos",
    response_model=List[ProductoMasVendido]
)
def obtener_productos_mas_vendidos():

    servicio = ServicioEstadistica()

    return servicio.consultar_productos_mas_vendidos()


# Consultar las ventas agrupadas por dia.
@router.get(
    "/ventas-diarias",
    response_model=List[VentaDiaria]
)
def obtener_ventas_diarias():

    servicio = ServicioEstadistica()

    return servicio.consultar_ventas_diarias()


# Consultar las ventas agrupadas por categoria.
@router.get(
    "/ventas-por-categoria",
    response_model=List[VentaPorCategoria]
)
def obtener_ventas_por_categoria():

    servicio = ServicioEstadistica()

    return servicio.consultar_ventas_por_categoria()


# Consultar los horarios con mayor demanda.
@router.get(
    "/horarios-demanda",
    response_model=List[HorarioDemanda]
)
def obtener_horarios_demanda():

    servicio = ServicioEstadistica()

    return servicio.consultar_horarios_demanda()
