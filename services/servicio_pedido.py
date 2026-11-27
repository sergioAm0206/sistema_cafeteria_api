
from decimal import Decimal, ROUND_HALF_UP

from database.conexion import Conexion


# Clase encargada de gestionar los pedidos en MySQL.
class ServicioPedido:

    def __init__(self):
        self.conexion = Conexion()

    # Consultar un pedido y sus detalles utilizando un cursor existente.
    def _consultar_pedido_cursor(self, cursor, id_pedido):

        cursor.execute("""
            SELECT *
            FROM pedidos
            WHERE id_pedido = %s
        """, (id_pedido,))

        pedido = cursor.fetchone()

        if not pedido:
            return None

        cursor.execute("""
            SELECT *
            FROM detalle_pedidos
            WHERE id_pedido = %s
            ORDER BY id_detalle ASC
        """, (id_pedido,))

        pedido["detalles"] = cursor.fetchall()

        return pedido

    # Registrar las notificaciones para los administradores activos.
    def _notificar_administradores(self, cursor, id_pedido):

        cursor.execute("""
            SELECT id_usuario
            FROM usuarios
            WHERE rol = 'Administrador'
            AND activo = TRUE
        """)

        administradores = cursor.fetchall()

        for administrador in administradores:

            cursor.execute("""
                INSERT INTO notificaciones
                (id_usuario, id_pedido, tipo, titulo, mensaje)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                administrador["id_usuario"],
                id_pedido,
                "nuevo_pedido",
                "Nuevo pedido",
                f"Se ha registrado el pedido #{id_pedido}."
            ))

    # Registrar un nuevo pedido.
    def crear_pedido(self, id_cliente, datos):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                total = Decimal("0.00")
                detalles = []

                # Comprobar que el pedido tenga productos.
                if not datos.get("detalles"):
                    raise ValueError(
                        "El pedido debe contener al menos un producto."
                    )

                # Consultar los productos solicitados.
                for detalle in datos["detalles"]:

                    id_producto = detalle["id_producto"]
                    cantidad = detalle["cantidad"]

                    # Validar identificador y cantidad.
                    if not isinstance(id_producto, int) or id_producto <= 0:
                        raise ValueError(
                            "El ID del producto debe ser mayor que cero."
                        )

                    if (
                        not isinstance(cantidad, int)
                        or isinstance(cantidad, bool)
                        or cantidad <= 0
                    ):
                        raise ValueError(
                            "La cantidad debe ser un entero mayor que cero."
                        )

                    cursor.execute("""
                        SELECT id_producto, nombre, precio, disponible
                        FROM productos
                        WHERE id_producto = %s
                        FOR UPDATE
                    """, (id_producto,))

                    producto = cursor.fetchone()

                    # Verificar que el producto exista.
                    if not producto:
                        raise ValueError(
                            f"El producto {id_producto} no existe."
                        )

                    # Verificar disponibilidad.
                    if not producto["disponible"]:
                        raise ValueError(
                            f"El producto {producto['nombre']} "
                            "no está disponible."
                        )

                    # Utilizar Decimal para los cálculos.
                    precio = Decimal(str(producto["precio"]))

                    subtotal = (
                        precio * cantidad
                    ).quantize(
                        Decimal("0.01"),
                        rounding=ROUND_HALF_UP
                    )

                    total += subtotal

                    detalles.append({
                        "id_producto": producto["id_producto"],
                        "nombre_producto": producto["nombre"],
                        "cantidad": cantidad,
                        "precio_unitario": precio,
                        "subtotal": subtotal
                    })

                total = total.quantize(
                    Decimal("0.01"),
                    rounding=ROUND_HALF_UP
                )

                # Registrar el pedido.
                cursor.execute("""
                    INSERT INTO pedidos
                    (id_cliente, estado, total,
                     visible_en_historial, observaciones)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    id_cliente,
                    "pendiente",
                    total,
                    True,
                    datos.get("observaciones")
                ))

                id_pedido = cursor.lastrowid

                # Registrar los productos del pedido.
                for detalle in detalles:

                    cursor.execute("""
                        INSERT INTO detalle_pedidos
                        (id_pedido, id_producto, nombre_producto,
                         cantidad, precio_unitario, subtotal)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (
                        id_pedido,
                        detalle["id_producto"],
                        detalle["nombre_producto"],
                        detalle["cantidad"],
                        detalle["precio_unitario"],
                        detalle["subtotal"]
                    ))

                # Notificar a los administradores activos.
                self._notificar_administradores(
                    cursor,
                    id_pedido
                )

            # Confirmar el registro del pedido y sus detalles.
            conexion.commit()

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

        return self.consultar_pedido(id_pedido)

    # Consultar un pedido por su identificador.
    def consultar_pedido(self, id_pedido):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                return self._consultar_pedido_cursor(
                    cursor,
                    id_pedido
                )

        finally:
            conexion.close()

    # Consultar todos los pedidos.
    def consultar_pedidos(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT *
                    FROM pedidos
                    ORDER BY fecha_creacion ASC, id_pedido ASC
                """)

                pedidos = cursor.fetchall()

                # Consultar los detalles de cada pedido.
                for pedido in pedidos:

                    cursor.execute("""
                        SELECT *
                        FROM detalle_pedidos
                        WHERE id_pedido = %s
                        ORDER BY id_detalle ASC
                    """, (pedido["id_pedido"],))

                    pedido["detalles"] = cursor.fetchall()

                return pedidos

        finally:
            conexion.close()

    # Consultar los pedidos pendientes respetando FIFO.
    def consultar_pedidos_pendientes(self):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT *
                    FROM pedidos
                    WHERE estado = 'pendiente'
                    ORDER BY fecha_creacion ASC, id_pedido ASC
                """)

                pedidos = cursor.fetchall()

                # Consultar los detalles de cada pedido.
                for pedido in pedidos:

                    cursor.execute("""
                        SELECT *
                        FROM detalle_pedidos
                        WHERE id_pedido = %s
                        ORDER BY id_detalle ASC
                    """, (pedido["id_pedido"],))

                    pedido["detalles"] = cursor.fetchall()

                return pedidos

        finally:
            conexion.close()

    # Consultar los pedidos de un cliente.
    def consultar_pedidos_cliente(self, id_cliente):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT *
                    FROM pedidos
                    WHERE id_cliente = %s
                    AND visible_en_historial = TRUE
                    ORDER BY fecha_creacion DESC, id_pedido DESC
                """, (id_cliente,))

                pedidos = cursor.fetchall()

                # Consultar los detalles de cada pedido.
                for pedido in pedidos:

                    cursor.execute("""
                        SELECT *
                        FROM detalle_pedidos
                        WHERE id_pedido = %s
                        ORDER BY id_detalle ASC
                    """, (pedido["id_pedido"],))

                    pedido["detalles"] = cursor.fetchall()

                return pedidos

        finally:
            conexion.close()

    # Actualizar el estado de un pedido.
    def actualizar_estado(self, id_pedido, id_administrador, nuevo_estado):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                # Si se va a iniciar la preparación,
                # bloquear los pedidos pendientes en orden FIFO.
                if nuevo_estado == "en_preparacion":

                    cursor.execute("""
                        SELECT id_pedido
                        FROM pedidos
                        WHERE estado = 'pendiente'
                        ORDER BY fecha_creacion ASC, id_pedido ASC
                        FOR UPDATE
                    """)

                    pedidos_pendientes = cursor.fetchall()

                    # Identificar el pedido pendiente más antiguo.
                    primer_pedido = (
                        pedidos_pendientes[0]
                        if pedidos_pendientes
                        else None
                    )

                # Consultar y bloquear el pedido seleccionado.
                cursor.execute("""
                    SELECT estado
                    FROM pedidos
                    WHERE id_pedido = %s
                    FOR UPDATE
                """, (id_pedido,))

                pedido = cursor.fetchone()

                if not pedido:
                    conexion.commit()
                    return None

                estado_actual = pedido["estado"]

                # Definir los cambios de estado permitidos.
                transiciones = {
                    "pendiente": ["en_preparacion"],
                    "en_preparacion": ["listo"],
                    "listo": ["entregado"],
                    "entregado": [],
                    "cancelado": []
                }

                # Verificar que el cambio sea válido.
                if nuevo_estado not in transiciones.get(estado_actual, []):
                    raise ValueError(
                        f"No se puede cambiar de {estado_actual} "
                        f"a {nuevo_estado}."
                    )

                # Garantizar que se atienda primero el pedido más antiguo.
                if nuevo_estado == "en_preparacion":

                    if (
                        not primer_pedido
                        or primer_pedido["id_pedido"] != id_pedido
                    ):
                        raise ValueError(
                            "Debes comenzar preparando el pedido "
                            "pendiente más antiguo."
                        )

                    # Asignar el administrador e iniciar la preparación.
                    cursor.execute("""
                        UPDATE pedidos
                        SET estado = %s,
                            id_administrador = %s,
                            fecha_inicio_preparacion = NOW()
                        WHERE id_pedido = %s
                    """, (
                        nuevo_estado,
                        id_administrador,
                        id_pedido
                    ))

                # Marcar el pedido como listo.
                elif nuevo_estado == "listo":

                    cursor.execute("""
                        UPDATE pedidos
                        SET estado = %s,
                            fecha_listo = NOW()
                        WHERE id_pedido = %s
                    """, (nuevo_estado, id_pedido))

                    # Consultar al cliente propietario.
                    cursor.execute("""
                        SELECT id_cliente
                        FROM pedidos
                        WHERE id_pedido = %s
                    """, (id_pedido,))

                    cliente = cursor.fetchone()

                    # Notificar al cliente.
                    cursor.execute("""
                        INSERT INTO notificaciones
                        (id_usuario, id_pedido, tipo, titulo, mensaje)
                        VALUES (%s, %s, %s, %s, %s)
                    """, (
                        cliente["id_cliente"],
                        id_pedido,
                        "pedido_listo",
                        "Pedido listo",
                        f"Tu pedido #{id_pedido} está listo para entregar."
                    ))

                # Marcar el pedido como entregado.
                elif nuevo_estado == "entregado":

                    cursor.execute("""
                        UPDATE pedidos
                        SET estado = %s,
                            fecha_entrega = NOW()
                        WHERE id_pedido = %s
                    """, (nuevo_estado, id_pedido))

            # Confirmar los cambios.
            conexion.commit()

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

        return self.consultar_pedido(id_pedido)

    # Cancelar un pedido.
    def cancelar_pedido(self, id_pedido, id_cliente):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                # Verificar que el pedido pertenezca al cliente.
                cursor.execute("""
                    SELECT estado
                    FROM pedidos
                    WHERE id_pedido = %s
                    AND id_cliente = %s
                    FOR UPDATE
                """, (id_pedido, id_cliente))

                pedido = cursor.fetchone()

                if not pedido:
                    return None

                # Verificar que el pedido pueda cancelarse.
                if pedido["estado"] != "pendiente":
                    raise ValueError(
                        "Solo se pueden cancelar pedidos pendientes."
                    )

                # Cancelar el pedido.
                cursor.execute("""
                    UPDATE pedidos
                    SET estado = %s
                    WHERE id_pedido = %s
                    AND id_cliente = %s
                """, ("cancelado", id_pedido, id_cliente))

            conexion.commit()

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

        return self.consultar_pedido(id_pedido)
