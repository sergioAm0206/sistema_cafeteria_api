
from database.conexion import Conexion


# Clase encargada de gestionar los productos en MySQL.
class ServicioProducto:

    def __init__(self):
        self.conexion = Conexion()

    # Consultar todos los productos.
    def consultar_productos(self):
        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT *
                    FROM productos
                    ORDER BY id_producto ASC
                """)

                return cursor.fetchall()

        finally:
            conexion.close()

    # Consultar un producto por su identificador.
    def consultar_producto(self, id_producto):
        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT *
                    FROM productos
                    WHERE id_producto = %s
                """, (id_producto,))

                return cursor.fetchone()

        finally:
            conexion.close()

    # Consultar las categorías existentes.
    def consultar_categorias(self):
        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT nombre
                    FROM categorias
                    WHERE activa = TRUE
                    ORDER BY nombre ASC
                """)

                resultados = cursor.fetchall()

                return [fila["nombre"] for fila in resultados]

        finally:
            conexion.close()

    # Registrar una nueva categoría si todavía no existe.
    def registrar_categoria(self, cursor, categoria):
        cursor.execute("""
            INSERT INTO categorias (nombre)
            VALUES (%s)
            ON DUPLICATE KEY UPDATE activa = TRUE
        """, (categoria,))

    # Registrar un nuevo producto.
    def registrar_producto(self, datos):
        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                categoria = datos["categoria"].strip()

                # Registrar la categoría si es nueva.
                self.registrar_categoria(cursor, categoria)

                cursor.execute("""
                    INSERT INTO productos
                    (nombre, descripcion, categoria, precio, imagen_url, disponible)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (
                    datos["nombre"],
                    datos.get("descripcion"),
                    categoria,
                    datos["precio"],
                    datos.get("imagen_url"),
                    datos.get("disponible", True)
                ))

                id_producto = cursor.lastrowid

            conexion.commit()

            return self.consultar_producto(id_producto)

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    # Actualizar un producto existente.
    def actualizar_producto(self, id_producto, datos):
        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                campos = []
                valores = []

                for campo, valor in datos.items():

                    if campo == "categoria":
                        valor = valor.strip()

                        # Registrar la categoría si es nueva.
                        self.registrar_categoria(cursor, valor)

                    campos.append(f"{campo} = %s")
                    valores.append(valor)

                if not campos:
                    return self.consultar_producto(id_producto)

                valores.append(id_producto)

                cursor.execute(
                    f"""
                    UPDATE productos
                    SET {", ".join(campos)}
                    WHERE id_producto = %s
                    """,
                    tuple(valores)
                )

            conexion.commit()

            return self.consultar_producto(id_producto)

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()

    # Eliminar un producto.
    def eliminar_producto(self, id_producto):
        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    DELETE FROM productos
                    WHERE id_producto = %s
                """, (id_producto,))

                eliminado = cursor.rowcount > 0

            conexion.commit()

            return eliminado

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()
