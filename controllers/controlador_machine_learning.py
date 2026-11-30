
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

    # Crear las características del modelo.
    caracteristicas = servicio.crear_caracteristicas(preparados)

    # Entrenar el modelo.
    resultado = servicio.entrenar_modelo(caracteristicas)

    # Comprobar si se pudo entrenar el modelo.
    if resultado["modelo"] is None:
        return {
            "predicciones_exitosas": False,
            "dias_historial": verificacion["dias_historial"],
            "predicciones": [],
            "mensaje": resultado["mensaje"]
        }

    # Obtener los productos registrados.
    productos = preparados[
        ["id_producto", "nombre_producto"]
    ].drop_duplicates()

    # Crear una lista para almacenar las predicciones.
    predicciones = []

    # Generar una predicción para cada producto.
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

    # Comprobar que todas las predicciones se generaron correctamente.
    predicciones_validas = [
        p for p in predicciones
        if p.get("prediccion_exitosa")
    ]

    if not predicciones_validas:
        return {
            "predicciones_exitosas": False,
            "dias_historial": verificacion["dias_historial"],
            "predicciones": predicciones,
            "mensaje": "No se pudieron generar predicciones para los productos."
        }

    if len(predicciones_validas) != len(predicciones):
        return {
            "predicciones_exitosas": False,
            "dias_historial": verificacion["dias_historial"],
            "predicciones": predicciones,
            "mensaje": "No se pudieron generar todas las predicciones. Revisa los productos con errores."
        }

    # Evaluar el rendimiento del modelo.
    evaluacion = servicio.evaluar_modelo(resultado)

    # Comprobar que la evaluación se haya completado.
    if not evaluacion.get("evaluacion_exitosa"):
        return {
            "predicciones_exitosas": False,
            "dias_historial": verificacion["dias_historial"],
            "evaluacion": evaluacion,
            "predicciones": predicciones,
            "mensaje": evaluacion.get(
                "mensaje",
                "No se pudo evaluar el modelo."
            )
        }

    # Guardar las predicciones exitosas en MySQL.
    predicciones_guardadas = servicio.guardar_predicciones(
        predicciones_validas,
        evaluacion
    )

    # Comprobar que se hayan guardado todas las predicciones.
    if predicciones_guardadas != len(predicciones_validas):
        return {
            "predicciones_exitosas": False,
            "dias_historial": verificacion["dias_historial"],
            "evaluacion": evaluacion,
            "predicciones_guardadas": predicciones_guardadas,
            "predicciones": predicciones,
            "mensaje": "No se guardaron todas las predicciones esperadas."
        }

    # Devolver los resultados.
    return {
        "predicciones_exitosas": True,
        "dias_historial": verificacion["dias_historial"],
        "evaluacion": evaluacion,
        "predicciones_guardadas": predicciones_guardadas,
        "predicciones": predicciones,
        "mensaje": "Proceso de predicción completado y guardado correctamente."
    }
