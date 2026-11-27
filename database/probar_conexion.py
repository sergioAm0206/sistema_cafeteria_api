from database.conexion import Conexion


# Crea una instancia de la clase Conexion.
conexion = Conexion()

try:
    # Intenta establecer la conexión con Aiven.
    conn = conexion.conectar()

    print("Conexión a la base de datos exitosa.")

    # Comprueba el nombre de la base de datos seleccionada.
    with conn.cursor() as cursor:
        cursor.execute("SELECT DATABASE() AS base_datos")
        resultado = cursor.fetchone()

        print("Base de datos:", resultado["base_datos"])

    # Cierra la conexión.
    conn.close()

except Exception as e:
    print("Error al conectar con la base de datos:", e)