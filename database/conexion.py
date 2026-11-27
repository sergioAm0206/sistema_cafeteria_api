
import os
import pymysql
from dotenv import load_dotenv

# Carga las variables de entorno del archivo .env.
load_dotenv()


# Clase encargada de gestionar la conexión con la base de datos.
class Conexion:

    def conectar(self):
        # Establece la conexión utilizando los datos de configuración.
        return pymysql.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            ssl={
                "ca": os.getenv("DB_SSL_CA"),
                "check_hostname": True
            },
            # Permite acceder a los resultados mediante el nombre de cada columna.
            cursorclass=pymysql.cursors.DictCursor
        )
