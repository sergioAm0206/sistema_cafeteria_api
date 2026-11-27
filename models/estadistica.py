
from pydantic import BaseModel
from decimal import Decimal
from datetime import date
from typing import List


# Resumen general de las ventas.
class ResumenEstadisticas(BaseModel):
    total_pedidos_entregados: int
    ingresos_totales: Decimal
    unidades_vendidas: int


# Informacion de los productos mas vendidos.
class ProductoMasVendido(BaseModel):
    id_producto: int
    nombre_producto: str
    cantidad_vendida: int
    ingresos_generados: Decimal


# Informacion de las ventas realizadas por dia.
class VentaDiaria(BaseModel):
    fecha: date
    total_pedidos: int
    ingresos: Decimal
    unidades_vendidas: int


# Informacion de las ventas agrupadas por categoria.
class VentaPorCategoria(BaseModel):
    categoria: str
    cantidad_vendida: int
    ingresos_generados: Decimal


# Informacion de la demanda por horario.
class HorarioDemanda(BaseModel):
    hora: int
    cantidad_pedidos: int
    unidades_vendidas: int
    ingresos_generados: Decimal
