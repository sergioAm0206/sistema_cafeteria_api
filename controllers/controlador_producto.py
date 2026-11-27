
from fastapi import APIRouter, Depends, HTTPException, status

from models.producto import Producto, CrearProducto, ActualizarProducto
from services.servicio_producto import ServicioProducto
from services.servicio_autorizacion import verificar_token, verificar_administrador


# Configuración del controlador.
router = APIRouter(
    prefix="/productos",
    tags=["Productos"]
)

servicio = ServicioProducto()


# Consultar todos los productos, disponible para clientes y administradores.
@router.get("", response_model=list[Producto])
def consultar_productos(
    usuario: dict = Depends(verificar_token)
):
    return servicio.consultar_productos()


# Consultar las categorías existentes.
@router.get("/categorias", response_model=list[str])
def consultar_categorias(
    usuario: dict = Depends(verificar_token)
):
    return servicio.consultar_categorias()


# Consultar un producto por su ID.
@router.get("/{id_producto}", response_model=Producto)
def consultar_producto(
    id_producto: int,
    usuario: dict = Depends(verificar_token)
):

    producto = servicio.consultar_producto(id_producto)

    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado"
        )

    return producto


# Registrar un producto y solamente los administradores pueden hacerlo.
@router.post(
    "",
    response_model=Producto,
    status_code=status.HTTP_201_CREATED
)
def registrar_producto(
    datos: CrearProducto,
    usuario: dict = Depends(verificar_administrador)
):
    return servicio.registrar_producto(datos.model_dump())


# Modificar un producto y solamente los administradores pueden hacerlo.
@router.put("/{id_producto}", response_model=Producto)
def actualizar_producto(
    id_producto: int,
    datos: ActualizarProducto,
    usuario: dict = Depends(verificar_administrador)
):

    producto = servicio.actualizar_producto(
        id_producto,
        datos.model_dump(exclude_unset=True)
    )

    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado"
        )

    return producto


# Eliminar un producto y solamente los administradores pueden hacerlo.
@router.delete("/{id_producto}")
def eliminar_producto(
    id_producto: int,
    usuario: dict = Depends(verificar_administrador)
):

    eliminado = servicio.eliminar_producto(id_producto)

    if not eliminado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado"
        )

    return {
        "mensaje": "Producto eliminado correctamente"
    }
