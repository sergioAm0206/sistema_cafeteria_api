
from pwdlib import PasswordHash
from pymysql.err import IntegrityError

from database.conexion import Conexion


# Configuración para generar hashes de contraseñas con Argon2id.
password_hash = PasswordHash.recommended()


# Convierte el campo activo a booleano.
def normalizar_usuario(usuario):

    if usuario is None:
        return None

    usuario["activo"] = bool(usuario["activo"])

    return usuario


# Registra un nuevo usuario en la base de datos.
def registrar_usuario(
    nombre,
    apellido,
    correo,
    password,
    telefono=None
):

    conexion = Conexion().conectar()

    try:

        # Genera el hash de la contraseña con Argon2id.
        hash_password = password_hash.hash(password)

        with conexion.cursor() as cursor:

            # Inserta al usuario con el rol Cliente.
            cursor.execute(
                """
                INSERT INTO usuarios (
                    nombre,
                    apellido,
                    correo,
                    password_hash,
                    telefono,
                    rol,
                    activo
                )
                VALUES (%s, %s, %s, %s, %s, 'Cliente', TRUE)
                """,
                (
                    nombre,
                    apellido,
                    correo,
                    hash_password,
                    telefono
                )
            )

            # Obtiene el ID del usuario registrado.
            id_usuario = cursor.lastrowid

            # Confirma el registro en MySQL.
            conexion.commit()

            # Consulta los datos del usuario registrado.
            cursor.execute(
                """
                SELECT
                    id_usuario,
                    nombre,
                    apellido,
                    correo,
                    telefono,
                    rol,
                    activo,
                    fecha_registro,
                    fecha_actualizacion
                FROM usuarios
                WHERE id_usuario = %s
                """,
                (id_usuario,)
            )

            usuario = cursor.fetchone()

            return normalizar_usuario(usuario)

    except IntegrityError as error:

        conexion.rollback()

        # Comprueba si el correo ya está registrado.
        if error.args[0] == 1062:
            raise ValueError(
                "El correo electrónico ya está registrado."
            )

        raise

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Consulta todos los usuarios registrados.
def obtener_usuarios():

    conexion = Conexion().conectar()

    try:

        with conexion.cursor() as cursor:

            cursor.execute(
                """
                SELECT
                    id_usuario,
                    nombre,
                    apellido,
                    correo,
                    telefono,
                    rol,
                    activo,
                    fecha_registro,
                    fecha_actualizacion
                FROM usuarios
                ORDER BY id_usuario ASC
                """
            )

            usuarios = cursor.fetchall()

            # Convierte activo a booleano en cada usuario.
            return [
                normalizar_usuario(usuario)
                for usuario in usuarios
            ]

    finally:
        conexion.close()


# Promueve un cliente al rol de Administrador.
def promover_usuario(id_usuario):

    conexion = Conexion().conectar()

    try:

        with conexion.cursor() as cursor:

            # Busca al usuario que se desea promover.
            cursor.execute(
                """
                SELECT
                    id_usuario,
                    nombre,
                    apellido,
                    correo,
                    rol,
                    activo
                FROM usuarios
                WHERE id_usuario = %s
                FOR UPDATE
                """,
                (id_usuario,)
            )

            usuario = cursor.fetchone()

            # Comprueba que el usuario exista y esté activo.
            if not usuario or not usuario["activo"]:
                raise ValueError(
                    "El usuario no existe o está inactivo."
                )

            # Comprueba que actualmente sea Cliente.
            if usuario["rol"] != "Cliente":
                raise ValueError(
                    "El usuario ya tiene el rol de Administrador."
                )

            # Actualiza el rol en MySQL.
            cursor.execute(
                """
                UPDATE usuarios
                SET rol = 'Administrador'
                WHERE id_usuario = %s
                """,
                (id_usuario,)
            )

            conexion.commit()

            # Consulta los datos actualizados.
            cursor.execute(
                """
                SELECT
                    id_usuario,
                    nombre,
                    apellido,
                    correo,
                    rol,
                    activo
                FROM usuarios
                WHERE id_usuario = %s
                """,
                (id_usuario,)
            )

            usuario_actualizado = cursor.fetchone()

            return normalizar_usuario(usuario_actualizado)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()
