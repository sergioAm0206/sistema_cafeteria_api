
from fastapi import APIRouter, Depends

from services.servicio_machine_learning import ServicioMachineLearning
from services.servicio_autorizacion import verificar_administrador_principal


# Rutas para consultar las predicciones de ventas.
router = APIRouter(
    prefix="/machine-learning",
    tags=["Machine Learning"],
    dependencies=[Depends(verificar_administrador_principal)]
)


# Consultar las predicciones de ventas de los productos.
@router.get("/predicciones")
def obtener_predicciones():

    # Crear el servicio de Machine Learning.
    servicio = ServicioMachineLearning()

    # Obtener las ventas registradas.
    datos = servicio.obtener_datos_ventas()

    # Preparar los datos para el modelo.
    preparados = servicio.preparar_datos(datos)

    # Comprobar si existe suficiente historial.
    verificacion = servicio.verificar_datos(preparados)

    if not verificacion["suficientes_datos"]:
        return {
            "predicciones_exitosas": False,
            "dias_historial": verificacion["dias_historial"],
            "dias_faltantes": verificacion.get("dias_faltantes", 0),
            "predicciones": [],
            "mensaje": verificacion["mensaje"]
        }

    # Crear las caracteristicas del modelo.
    caracteristicas = servicio.crear_caracteristicas(preparados)

    # Entrenar el modelo.
    resultado = servicio.entrenar_modelo(caracteristicas)

    # Comprobar si se pudo entrenar el modelo.
    if resultado["modelo"] is None:
        return {
            "predicciones_exitosas": False,
            "predicciones": [],
            "mensaje": resultado["mensaje"]
        }

    # Obtener los productos registrados.
    productos = preparados[
        ["id_producto", "nombre_producto"]
    ].drop_duplicates()

    # Crear una lista para almacenar las predicciones.
    predicciones = []

    # Generar una prediccion para cada producto.
    for _, producto in productos.iterrows():

        prediccion = servicio.predecir_ventas(
            resultado,
            preparados,
            int(producto["id_producto"])
        )

        # Incorporar el nombre del producto.
        if prediccion["prediccion_exitosa"]:
            prediccion["nombre_producto"] = producto["nombre_producto"]

        predicciones.append(prediccion)

    # Evaluar el rendimiento del modelo.
    evaluacion = servicio.evaluar_modelo(resultado)

    return {
        "predicciones_exitosas": True,
        "dias_historial": verificacion["dias_historial"],
        "evaluacion": evaluacion,
        "predicciones": predicciones,
        "mensaje": "Proceso de prediccion completado."
    }
