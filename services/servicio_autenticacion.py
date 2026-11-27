
import os
import bcrypt

from datetime import datetime, timedelta, timezone
from jose import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

from database.conexion import Conexion


# Carga las configuraciones del archivo .env.
load_dotenv()

# Configuración para generar los tokens JWT.
CLAVE_SECRETA = os.getenv("CLAVE_SECRETA")
ALGORITMO = os.getenv("ALGORITMO", "HS256")
TIEMPO_EXPIRACION = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)

# Configuración de Argon2id.
password_hash = PasswordHash.recommended()


# Verifica la contraseña y actualiza automáticamente los hashes antiguos de bcrypt a Argon2id.
def verificar_password(password, hash_guardado):

    # Comprueba si el hash pertenece a bcrypt.
    if hash_guardado.startswith(("$2a$", "$2b$", "$2y$")):

        try:
            return bcrypt.checkpw(
                password.encode("utf-8"),
                hash_guardado.encode("utf-8")
            )

        except (ValueError, TypeError):
            return False

    # Verifica las contraseñas almacenadas con Argon2id.
    try:
        return password_hash.verify(
            password,
            hash_guardado
        )

    except (ValueError, TypeError):
        return False


# Genera un token JWT para el usuario autenticado.
def crear_token(usuario):

    if not CLAVE_SECRETA:
        raise ValueError("No está configurada la clave secreta JWT.")

    fecha_expiracion = (
        datetime.now(timezone.utc)
        + timedelta(minutes=TIEMPO_EXPIRACION)
    )

    datos_token = {
        "sub": str(usuario["id_usuario"]),
        "id_usuario": usuario["id_usuario"],
        "correo": usuario["correo"],
        "rol": usuario["rol"],
        "exp": fecha_expiracion
    }

    token = jwt.encode(
        datos_token,
        CLAVE_SECRETA,
        algorithm=ALGORITMO
    )

    return token


# Busca al usuario y comprueba sus credenciales.
def autenticar_usuario(correo, password):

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
                    password_hash,
                    telefono,
                    rol,
                    activo,
                    fecha_registro,
                    fecha_actualizacion
                FROM usuarios
                WHERE correo = %s
                LIMIT 1
                """,
                (correo,)
            )

            usuario = cursor.fetchone()

            # Comprueba que el usuario exista y esté activo.
            if not usuario or not usuario["activo"]:
                return None

            # Comprueba que la contraseña sea correcta.
            if not verificar_password(
                password,
                usuario["password_hash"]
            ):
                return None

            # Si la contraseña utiliza bcrypt, la convierte a Argon2id.
            if usuario["password_hash"].startswith(
                ("$2a$", "$2b$", "$2y$")
            ):

                nuevo_hash = password_hash.hash(password)

                cursor.execute(
                    """
                    UPDATE usuarios
                    SET password_hash = %s
                    WHERE id_usuario = %s
                    """,
                    (
                        nuevo_hash,
                        usuario["id_usuario"]
                    )
                )

                conexion.commit()

                usuario["password_hash"] = nuevo_hash

            # Genera el token JWT.
            token = crear_token(usuario)

            # Eliminamos el hash para no devolverlo a la aplicación.
            usuario.pop("password_hash")

            return {
                "mensaje": "Inicio de sesión exitoso",
                "access_token": token,
                "token_type": "bearer",
                "usuario": usuario
            }

    finally:
        conexion.close()
