
import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv

# Cargar variables de entorno locales.
load_dotenv()

# Ubicación del certificado CA.
RUTA_CERTIFICADO = Path(__file__).resolve().parent.parent / "certificados" / "ca.pem"


class Conexion:

    def conectar(self):
        return pymysql.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            ssl={
                "ca": str(RUTA_CERTIFICADO),
                "check_hostname": True
            },
            cursorclass=pymysql.cursors.DictCursor
        )
