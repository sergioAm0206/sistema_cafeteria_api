
from database.conexion import Conexion


# Clase encargada de gestionar las notificaciones en MySQL.
class ServicioNotificacion:

    def __init__(self):
        self.conexion = Conexion()

    # Consultar todas las notificaciones de un usuario.
    def consultar_notificaciones(self, id_usuario):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT *
                    FROM notificaciones
                    WHERE id_usuario = %s
                    ORDER BY fecha_creacion DESC, id_notificacion DESC
                """, (id_usuario,))

                notificaciones = cursor.fetchall()

                return notificaciones

        finally:
            conexion.close()

    # Consultar las notificaciones no leídas de un usuario.
    def consultar_no_leidas(self, id_usuario):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT *
                    FROM notificaciones
                    WHERE id_usuario = %s
                    AND leida = FALSE
                    ORDER BY fecha_creacion DESC, id_notificacion DESC
                """, (id_usuario,))

                notificaciones = cursor.fetchall()

                return notificaciones

        finally:
            conexion.close()

    # Marcar una notificación como leída.
    def marcar_como_leida(self, id_notificacion, id_usuario):

        conexion = self.conexion.conectar()

        try:
            with conexion.cursor() as cursor:

                # Comprobar que la notificación existe
                # y pertenece al usuario autenticado.
                cursor.execute("""
                    SELECT id_notificacion
                    FROM notificaciones
                    WHERE id_notificacion = %s
                    AND id_usuario = %s
                """, (id_notificacion, id_usuario))

                notificacion = cursor.fetchone()

                # Si la notificación no existe o no pertenece al usuario.
                if notificacion is None:
                    conexion.rollback()
                    return False

                # Actualizar el estado de la notificación.
                cursor.execute("""
                    UPDATE notificaciones
                    SET leida = TRUE
                    WHERE id_notificacion = %s
                    AND id_usuario = %s
                """, (id_notificacion, id_usuario))

            # Guardar los cambios en MySQL.
            conexion.commit()

            return True

        except Exception:
            conexion.rollback()
            raise

        finally:
            conexion.close()


# Crear una instancia del servicio.
servicio_notificacion = ServicioNotificacion()
