
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from database.conexion import Conexion


# Identificador de los registros simulados.
MARCA_SIMULACION = "SIMULACION_ML_56D"

# Clientes disponibles.
IDS_CLIENTES = [3, 8]

# Productos disponibles.
IDS_PRODUCTOS = [
    2, 3, 4, 6, 7, 8, 9,
    10, 11, 12, 13, 14, 15
]

# Configuración.
DIAS_HISTORIAL = 56
PEDIDOS_POR_DIA = 2

# Aleatoriedad reproducible.
aleatorio = random.Random(42)


def generar_historial():

    conexion = Conexion().conectar()

    try:

        with conexion.cursor() as cursor:

            # 1. Evitar duplicar la simulación.
            cursor.execute("""
                SELECT COUNT(*) AS cantidad
                FROM pedidos
                WHERE observaciones LIKE %s
            """, (MARCA_SIMULACION + "%",))

            existentes = cursor.fetchone()["cantidad"]

            if existentes > 0:
                raise Exception(
                    "Ya existen pedidos de esta simulación. "
                    "No se insertarán registros duplicados."
                )

            # 2. Verificar los clientes.
            cursor.execute("""
                SELECT id_usuario, rol, activo
                FROM usuarios
                WHERE id_usuario IN (%s, %s)
            """, (3, 8))

            clientes = cursor.fetchall()

            clientes_validos = {
                cliente["id_usuario"]
                for cliente in clientes
                if cliente["rol"] == "Cliente"
                and cliente["activo"] == 1
            }

            if not set(IDS_CLIENTES).issubset(clientes_validos):
                raise Exception(
                    "Los clientes 3 y 8 deben existir, "
                    "estar activos y tener rol Cliente."
                )

            # 3. Consultar los productos y sus precios.
            placeholders = ", ".join(
                ["%s"] * len(IDS_PRODUCTOS)
            )

            cursor.execute(f"""
                SELECT
                    id_producto,
                    nombre,
                    precio,
                    disponible
                FROM productos
                WHERE id_producto IN ({placeholders})
            """, IDS_PRODUCTOS)

            productos = cursor.fetchall()

            productos_validos = [
                producto
                for producto in productos
                if producto["disponible"] == 1
                and producto["precio"] is not None
                and Decimal(str(producto["precio"])) > 0
            ]

            if len(productos_validos) != len(IDS_PRODUCTOS):
                raise Exception(
                    "No se encontraron los 13 productos "
                    "disponibles con precios válidos."
                )

            # 4. Calcular los 56 días consecutivos.
            fecha_final = date.today()

            fecha_inicial = (
                fecha_final -
                timedelta(days=DIAS_HISTORIAL - 1)
            )

            # Iniciar la transacción.
            conexion.begin()

            numero_pedido = 0

            # 5. Generar dos pedidos por cada día.
            for numero_dia in range(DIAS_HISTORIAL):

                dia = fecha_inicial + timedelta(
                    days=numero_dia
                )

                for turno in range(PEDIDOS_POR_DIA):

                    numero_pedido += 1

                    # Alternar los clientes.
                    id_cliente = IDS_CLIENTES[
                        (numero_pedido - 1) % 2
                    ]

                    # Horarios de los pedidos.
                    hora = (
                        time(9, 0)
                        if turno == 0
                        else time(15, 0)
                    )

                    fecha_creacion = datetime.combine(
                        dia,
                        hora
                    )

                    fecha_inicio = (
                        fecha_creacion +
                        timedelta(minutes=3)
                    )

                    fecha_listo = (
                        fecha_creacion +
                        timedelta(minutes=15)
                    )

                    fecha_entrega = (
                        fecha_creacion +
                        timedelta(minutes=20)
                    )

                    # 6. Seleccionar productos.
                    cantidad_lineas = aleatorio.randint(2, 4)

                    # Garantizar que todos los productos
                    # aparezcan durante la simulación.
                    indice = (
                        numero_pedido - 1
                    ) % len(productos_validos)

                    producto_principal = productos_validos[indice]

                    otros_productos = [
                        producto
                        for producto in productos_validos
                        if producto["id_producto"]
                        != producto_principal["id_producto"]
                    ]

                    seleccionados = [
                        producto_principal
                    ] + aleatorio.sample(
                        otros_productos,
                        cantidad_lineas - 1
                    )

                    # 7. Calcular los detalles.
                    detalles = []
                    total_pedido = Decimal("0.00")

                    for producto in seleccionados:

                        cantidad = aleatorio.randint(1, 3)

                        precio = Decimal(
                            str(producto["precio"])
                        )

                        subtotal = precio * cantidad

                        total_pedido += subtotal

                        detalles.append({
                            "id_producto": producto["id_producto"],
                            "nombre_producto": producto["nombre"],
                            "cantidad": cantidad,
                            "precio_unitario": precio,
                            "subtotal": subtotal
                        })

                    # 8. Insertar el pedido.
                    observaciones = (
                        f"{MARCA_SIMULACION} | "
                        f"Dia {numero_dia + 1:02d} | "
                        f"Pedido {numero_pedido:03d}"
                    )

                    cursor.execute("""
                        INSERT INTO pedidos (
                            id_cliente,
                            id_administrador,
                            estado,
                            total,
                            visible_en_historial,
                            fecha_creacion,
                            fecha_inicio_preparacion,
                            fecha_listo,
                            fecha_entrega,
                            observaciones
                        )
                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s
                        )
                    """, (
                        id_cliente,
                        None,
                        "entregado",
                        total_pedido,
                        0,
                        fecha_creacion,
                        fecha_inicio,
                        fecha_listo,
                        fecha_entrega,
                        observaciones
                    ))

                    id_pedido = cursor.lastrowid

                    # 9. Insertar los detalles.
                    for detalle in detalles:

                        cursor.execute("""
                            INSERT INTO detalle_pedidos (
                                id_pedido,
                                id_producto,
                                nombre_producto,
                                cantidad,
                                precio_unitario,
                                subtotal
                            )
                            VALUES (%s, %s, %s, %s, %s, %s)
                        """, (
                            id_pedido,
                            detalle["id_producto"],
                            detalle["nombre_producto"],
                            detalle["cantidad"],
                            detalle["precio_unitario"],
                            detalle["subtotal"]
                        ))

            # 10. Comprobar los pedidos insertados.
            cursor.execute("""
                SELECT
                    COUNT(*) AS total_pedidos,
                    COUNT(DISTINCT DATE(fecha_creacion)) AS dias,
                    SUM(total) AS ventas
                FROM pedidos
                WHERE observaciones LIKE %s
                  AND estado = 'entregado'
            """, (MARCA_SIMULACION + "%",))

            resultado = cursor.fetchone()

            # 11. Comprobar los detalles.
            cursor.execute("""
                SELECT
                    COUNT(*) AS total_detalles,
                    COUNT(DISTINCT dp.id_producto) AS productos,
                    SUM(dp.cantidad) AS unidades
                FROM detalle_pedidos dp
                INNER JOIN pedidos p
                    ON dp.id_pedido = p.id_pedido
                WHERE p.observaciones LIKE %s
            """, (MARCA_SIMULACION + "%",))

            resultado_detalles = cursor.fetchone()

            # 12. Validar antes de confirmar.
            if (
                resultado["total_pedidos"] != 112
                or resultado["dias"] != 56
                or resultado_detalles["total_detalles"] == 0
                or resultado_detalles["productos"] != 13
            ):
                raise Exception(
                    "La validación de la simulación falló."
                )

            # 13. Guardar los registros.
            conexion.commit()

            print("\nSIMULACIÓN COMPLETADA")
            print("------------------------------")
            print(f"Fecha inicial: {fecha_inicial}")
            print(f"Fecha final: {fecha_final}")
            print(f"Días registrados: {resultado['dias']}")
            print(f"Pedidos: {resultado['total_pedidos']}")
            print(
                f"Detalles: "
                f"{resultado_detalles['total_detalles']}"
            )
            print(
                f"Productos utilizados: "
                f"{resultado_detalles['productos']}"
            )
            print(
                f"Unidades vendidas: "
                f"{resultado_detalles['unidades']}"
            )
            print(f"Ventas simuladas: ${resultado['ventas']}")
            print("\nDatos guardados correctamente en MySQL.")

    except Exception as error:

        conexion.rollback()

        print("\nERROR EN LA SIMULACIÓN")
        print(error)
        print("Se revirtieron los cambios.")

        raise

    finally:

        conexion.close()


if __name__ == "__main__":
    generar_historial()
