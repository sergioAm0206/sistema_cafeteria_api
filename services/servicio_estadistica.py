
from database.conexion import Conexion


# Clase encargada de consultar y calcular las estadisticas de ventas.
class ServicioEstadistica:

    def __init__(self):
        self.conexion = Conexion()

    # Consultar el resumen general de las ventas.
    def consultar_resumen(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        COUNT(*) AS total_pedidos_entregados,

                        COALESCE(SUM(p.total), 0)
                            AS ingresos_totales,

                        COALESCE(SUM(dp.unidades), 0)
                            AS unidades_vendidas

                    FROM pedidos p

                    LEFT JOIN (
                        SELECT
                            id_pedido,
                            SUM(cantidad) AS unidades
                        FROM detalle_pedidos
                        GROUP BY id_pedido
                    ) dp ON p.id_pedido = dp.id_pedido

                    WHERE p.estado = 'entregado'
                """)

                return cursor.fetchone()

        finally:
            conexion.close()

    # Consultar los productos mas vendidos.
    def consultar_productos_mas_vendidos(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        dp.id_producto,
                        dp.nombre_producto,
                        SUM(dp.cantidad) AS cantidad_vendida,
                        SUM(dp.subtotal) AS ingresos_generados

                    FROM detalle_pedidos dp

                    INNER JOIN pedidos p
                        ON dp.id_pedido = p.id_pedido

                    WHERE p.estado = 'entregado'

                    GROUP BY
                        dp.id_producto,
                        dp.nombre_producto

                    ORDER BY
                        cantidad_vendida DESC,
                        ingresos_generados DESC
                """)

                return cursor.fetchall()

        finally:
            conexion.close()

    # Consultar las ventas agrupadas por dia.
    def consultar_ventas_diarias(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        DATE(p.fecha_creacion) AS fecha,

                        COUNT(*) AS total_pedidos,

                        SUM(p.total) AS ingresos,

                        COALESCE(SUM(dp.unidades), 0)
                            AS unidades_vendidas

                    FROM pedidos p

                    LEFT JOIN (
                        SELECT
                            id_pedido,
                            SUM(cantidad) AS unidades
                        FROM detalle_pedidos
                        GROUP BY id_pedido
                    ) dp ON p.id_pedido = dp.id_pedido

                    WHERE p.estado = 'entregado'

                    GROUP BY DATE(p.fecha_creacion)

                    ORDER BY fecha ASC
                """)

                return cursor.fetchall()

        finally:
            conexion.close()

    # Consultar las ventas agrupadas por categoria.
    def consultar_ventas_por_categoria(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        pr.categoria,
                        SUM(dp.cantidad) AS cantidad_vendida,
                        SUM(dp.subtotal) AS ingresos_generados

                    FROM detalle_pedidos dp

                    INNER JOIN pedidos p
                        ON dp.id_pedido = p.id_pedido

                    INNER JOIN productos pr
                        ON dp.id_producto = pr.id_producto

                    WHERE p.estado = 'entregado'

                    GROUP BY pr.categoria

                    ORDER BY cantidad_vendida DESC
                """)

                return cursor.fetchall()

        finally:
            conexion.close()

    # Consultar la demanda agrupada por hora.
    def consultar_horarios_demanda(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT
                        HOUR(p.fecha_creacion) AS hora,
                        COUNT(DISTINCT p.id_pedido) AS cantidad_pedidos,
                        SUM(dp.cantidad) AS unidades_vendidas,
                        SUM(dp.subtotal) AS ingresos_generados

                    FROM pedidos p

                    INNER JOIN detalle_pedidos dp
                        ON p.id_pedido = dp.id_pedido

                    WHERE p.estado = 'entregado'

                    GROUP BY HOUR(p.fecha_creacion)

                    ORDER BY unidades_vendidas DESC
                """)

                return cursor.fetchall()

        finally:
            conexion.close()
