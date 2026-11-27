
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

from database.conexion import Conexion


# Clase encargada de preparar los datos para Machine Learning.
class ServicioMachineLearning:

    def __init__(self):
        self.conexion = Conexion()

    # Consultar las ventas realizadas y entregadas.
    def obtener_datos_ventas(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        DATE(p.fecha_creacion) AS fecha,
                        dp.id_producto,
                        dp.nombre_producto,
                        SUM(dp.cantidad) AS unidades_vendidas

                    FROM pedidos p

                    INNER JOIN detalle_pedidos dp
                        ON p.id_pedido = dp.id_pedido

                    WHERE p.estado = 'entregado'

                    GROUP BY
                        DATE(p.fecha_creacion),
                        dp.id_producto,
                        dp.nombre_producto

                    ORDER BY
                        fecha ASC,
                        dp.id_producto ASC
                """)

                resultados = cursor.fetchall()

                return pd.DataFrame(resultados)

        finally:
            conexion.close()

    # Preparar los datos y completar los dias sin ventas.
    def preparar_datos(self, datos):

        # Comprobar si existen registros.
        if datos.empty:
            return pd.DataFrame(columns=[
                "fecha",
                "id_producto",
                "nombre_producto",
                "unidades_vendidas"
            ])

        # Trabajar con una copia de los datos originales.
        datos = datos.copy()

        # Convertir las fechas al formato de pandas.
        datos["fecha"] = pd.to_datetime(datos["fecha"])

        # Obtener los productos registrados.
        productos = datos[
            ["id_producto", "nombre_producto"]
        ].drop_duplicates()

        # Crear un calendario con todos los dias del historial.
        fechas = pd.date_range(
            start=datos["fecha"].min(),
            end=datos["fecha"].max(),
            freq="D"
        )

        calendario = pd.DataFrame({
            "fecha": fechas
        })

        # Crear todas las combinaciones de productos y fechas.
        datos_completos = productos.merge(
            calendario,
            how="cross"
        )

        # Incorporar las unidades vendidas.
        datos_completos = datos_completos.merge(
            datos[[
                "fecha",
                "id_producto",
                "unidades_vendidas"
            ]],
            on=["fecha", "id_producto"],
            how="left"
        )

        # Los dias sin ventas se representan con cero.
        datos_completos["unidades_vendidas"] = (
            datos_completos["unidades_vendidas"].fillna(0)
        )

        # Ordenar los registros por fecha y producto.
        datos_completos = datos_completos.sort_values(
            by=["fecha", "id_producto"]
        ).reset_index(drop=True)

        return datos_completos

    # Comprobar si existen suficientes datos para entrenar.
    def verificar_datos(self, datos):

        # Comprobar si existen registros.
        if datos.empty:
            return {
                "suficientes_datos": False,
                "dias_historial": 0,
                "mensaje": "No existen ventas registradas."
            }

        # Obtener la cantidad de dias disponibles.
        dias_historial = datos["fecha"].nunique()

        # Establecer el minimo de dias necesarios.
        minimo_dias = 56

        # Comprobar si existe suficiente historial.
        if dias_historial < minimo_dias:
            return {
                "suficientes_datos": False,
                "dias_historial": dias_historial,
                "dias_faltantes": minimo_dias - dias_historial,
                "mensaje": (
                    "Todavia no existe suficiente historial "
                    "para entrenar el modelo."
                )
            }

        return {
            "suficientes_datos": True,
            "dias_historial": dias_historial,
            "mensaje": "Existe suficiente historial para entrenar."
        }

    # Crear las caracteristicas que utilizara el modelo.
    def crear_caracteristicas(self, datos):

        # Comprobar si existen registros.
        if datos.empty:
            return datos.copy()

        # Trabajar con una copia de los datos.
        datos = datos.copy()

        # Convertir las fechas al formato de pandas.
        datos["fecha"] = pd.to_datetime(datos["fecha"])

        # Ordenar los registros por producto y fecha.
        datos = datos.sort_values(
            by=["id_producto", "fecha"]
        ).reset_index(drop=True)

        # Obtener informacion del calendario.
        datos["dia_semana"] = datos["fecha"].dt.dayofweek
        datos["dia_mes"] = datos["fecha"].dt.day
        datos["mes"] = datos["fecha"].dt.month

        datos["semana_anio"] = (
            datos["fecha"].dt.isocalendar().week.astype(int)
        )

        # Obtener las ventas del dia anterior.
        datos["ventas_ayer"] = (
            datos.groupby("id_producto")["unidades_vendidas"]
            .shift(1)
        )

        # Obtener las ventas de hace siete dias.
        datos["ventas_7_dias"] = (
            datos.groupby("id_producto")["unidades_vendidas"]
            .shift(7)
        )

        return datos

    # Preparar los datos para entrenar y evaluar el modelo.
    def preparar_entrenamiento(self, datos):

        # Comprobar si existen registros.
        if datos.empty:
            return {
                "X_entrenamiento": pd.DataFrame(),
                "X_prueba": pd.DataFrame(),
                "y_entrenamiento": pd.Series(dtype=float),
                "y_prueba": pd.Series(dtype=float),
                "mensaje": "No existen datos para entrenar."
            }

        # Comprobar si existe suficiente historial.
        verificacion = self.verificar_datos(datos)

        if not verificacion["suficientes_datos"]:
            return {
                "X_entrenamiento": pd.DataFrame(),
                "X_prueba": pd.DataFrame(),
                "y_entrenamiento": pd.Series(dtype=float),
                "y_prueba": pd.Series(dtype=float),
                "mensaje": verificacion["mensaje"]
            }

        # Definir las caracteristicas del modelo.
        caracteristicas = [
            "id_producto",
            "dia_semana",
            "dia_mes",
            "mes",
            "semana_anio",
            "ventas_ayer",
            "ventas_7_dias"
        ]

        # Eliminar registros que tengan valores incompletos.
        datos = datos.dropna(
            subset=caracteristicas + ["unidades_vendidas"]
        ).copy()

        # Comprobar si existen suficientes registros.
        if len(datos) < 2:
            return {
                "X_entrenamiento": pd.DataFrame(),
                "X_prueba": pd.DataFrame(),
                "y_entrenamiento": pd.Series(dtype=float),
                "y_prueba": pd.Series(dtype=float),
                "mensaje": (
                    "No existen suficientes registros completos "
                    "para separar entrenamiento y prueba."
                )
            }

        # Ordenar los registros cronologicamente.
        datos = datos.sort_values(
            by="fecha"
        ).reset_index(drop=True)

        # Separar las caracteristicas y el valor a predecir.
        X = datos[caracteristicas]
        y = datos["unidades_vendidas"]

        # Calcular el punto de separacion.
        punto_separacion = int(len(datos) * 0.8)

        # Evitar conjuntos vacios.
        if punto_separacion == 0 or punto_separacion == len(datos):
            return {
                "X_entrenamiento": pd.DataFrame(),
                "X_prueba": pd.DataFrame(),
                "y_entrenamiento": pd.Series(dtype=float),
                "y_prueba": pd.Series(dtype=float),
                "mensaje": (
                    "No existen suficientes registros para "
                    "separar entrenamiento y prueba."
                )
            }

        # Separar el 80% para entrenamiento y el 20% para prueba.
        X_entrenamiento = X.iloc[:punto_separacion]
        X_prueba = X.iloc[punto_separacion:]

        y_entrenamiento = y.iloc[:punto_separacion]
        y_prueba = y.iloc[punto_separacion:]

        return {
            "X_entrenamiento": X_entrenamiento,
            "X_prueba": X_prueba,
            "y_entrenamiento": y_entrenamiento,
            "y_prueba": y_prueba,
            "mensaje": "Datos preparados correctamente."
        }

    # Entrenar el modelo de prediccion de ventas.
    def entrenar_modelo(self, datos):

        # Preparar los conjuntos de entrenamiento y prueba.
        conjuntos = self.preparar_entrenamiento(datos)

        # Comprobar si existen datos suficientes.
        if conjuntos["X_entrenamiento"].empty:
            return {
                "modelo": None,
                "mensaje": conjuntos["mensaje"]
            }

        # Crear el modelo Random Forest.
        modelo = RandomForestRegressor(
            n_estimators=100,
            random_state=42
        )

        # Entrenar el modelo.
        modelo.fit(
            conjuntos["X_entrenamiento"],
            conjuntos["y_entrenamiento"]
        )

        return {
            "modelo": modelo,
            "X_prueba": conjuntos["X_prueba"],
            "y_prueba": conjuntos["y_prueba"],
            "mensaje": "Modelo entrenado correctamente."
        }

    # Evaluar el rendimiento del modelo.
    def evaluar_modelo(self, resultado):

        # Obtener el modelo entrenado.
        modelo = resultado.get("modelo")

        # Comprobar si existe un modelo.
        if modelo is None:
            return {
                "evaluacion_exitosa": False,
                "mensaje": "No existe un modelo entrenado para evaluar."
            }

        # Obtener los datos de prueba.
        X_prueba = resultado["X_prueba"]
        y_prueba = resultado["y_prueba"]

        # Comprobar si existen datos de prueba.
        if X_prueba.empty or y_prueba.empty:
            return {
                "evaluacion_exitosa": False,
                "mensaje": "No existen datos de prueba para evaluar."
            }

        # Generar las predicciones.
        predicciones = modelo.predict(X_prueba)

        # Calcular el error absoluto medio.
        mae = mean_absolute_error(
            y_prueba,
            predicciones
        )

        # Calcular la raiz del error cuadratico medio.
        rmse = root_mean_squared_error(
            y_prueba,
            predicciones
        )

        return {
            "evaluacion_exitosa": True,
            "mae": mae,
            "rmse": rmse,
            "mensaje": "Evaluacion del modelo completada correctamente."
        }

    # Predecir las ventas del siguiente dia.
    def predecir_ventas(self, resultado, datos, id_producto):

        # Obtener el modelo entrenado.
        modelo = resultado.get("modelo")

        # Comprobar si existe un modelo.
        if modelo is None:
            return {
                "prediccion_exitosa": False,
                "mensaje": "No existe un modelo entrenado."
            }

        # Comprobar si existen datos historicos.
        if datos.empty:
            return {
                "prediccion_exitosa": False,
                "mensaje": "No existen datos historicos para predecir."
            }

        # Trabajar con una copia de los datos.
        datos = datos.copy()

        # Convertir las fechas al formato de pandas.
        datos["fecha"] = pd.to_datetime(datos["fecha"])

        # Obtener el historial del producto.
        historial = datos[
            datos["id_producto"] == id_producto
        ].sort_values("fecha")

        # Comprobar si existe el producto.
        if historial.empty:
            return {
                "prediccion_exitosa": False,
                "mensaje": "El producto no tiene historial de ventas."
            }

        # Obtener la ultima fecha registrada del producto.
        ultimo_registro = historial.iloc[-1]
        ultima_fecha = ultimo_registro["fecha"]

        # La prediccion corresponde al siguiente dia.
        fecha_prediccion = ultima_fecha + pd.Timedelta(days=1)

        # Obtener las ventas de hace siete dias.
        fecha_siete_dias = (
            fecha_prediccion - pd.Timedelta(days=7)
        )

        registro_siete_dias = historial[
            historial["fecha"] == fecha_siete_dias
        ]

        # Comprobar si existen los datos de hace siete dias.
        if registro_siete_dias.empty:
            return {
                "prediccion_exitosa": False,
                "mensaje": (
                    "No existen suficientes datos historicos "
                    "para calcular las caracteristicas."
                )
            }

        # Obtener las ventas anteriores.
        ventas_ayer = ultimo_registro["unidades_vendidas"]

        ventas_7_dias = (
            registro_siete_dias.iloc[0]["unidades_vendidas"]
        )

        # Construir las caracteristicas de la fecha futura.
        caracteristicas = pd.DataFrame([{
            "id_producto": id_producto,
            "dia_semana": fecha_prediccion.dayofweek,
            "dia_mes": fecha_prediccion.day,
            "mes": fecha_prediccion.month,
            "semana_anio": int(
                fecha_prediccion.isocalendar().week
            ),
            "ventas_ayer": ventas_ayer,
            "ventas_7_dias": ventas_7_dias
        }])

        # Generar la prediccion.
        prediccion = modelo.predict(caracteristicas)[0]

        # Evitar cantidades negativas y redondear el resultado.
        unidades_predichas = max(0, round(float(prediccion)))

        return {
            "prediccion_exitosa": True,
            "id_producto": int(id_producto),
            "fecha_prediccion": fecha_prediccion.strftime("%Y-%m-%d"),
            "unidades_predichas": unidades_predichas,
            "mensaje": "Prediccion de ventas generada correctamente."
        }
