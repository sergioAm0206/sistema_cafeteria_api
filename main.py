
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from controllers.controlador_autenticacion import router as router_autenticacion
from controllers.controlador_usuario import router as router_usuario
from controllers.controlador_producto import router as router_producto
from controllers.controlador_pedido import router as router_pedido
from controllers.controlador_notificacion import router as router_notificacion
from controllers.controlador_estadistica import router as router_estadistica
from controllers.controlador_machine_learning import router as router_machine_learning

# Crea la aplicacion FastAPI y establece su titulo.
app = FastAPI(title="API Sistema de Pedidos para Cafeterias")


# Configura CORS para permitir solicitudes desde diferentes origenes.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Registra las rutas de autenticacion.
app.include_router(router_autenticacion)

# Registra las rutas de usuarios.
app.include_router(router_usuario)

# Registra las rutas de productos.
app.include_router(router_producto)

# Registra las rutas de pedidos.
app.include_router(router_pedido)

# Registra las rutas de notificaciones.
app.include_router(router_notificacion)

# Registra las rutas de estadisticas.
app.include_router(router_estadistica)

# Registra las rutas de Machine Learning.
app.include_router(router_machine_learning)


# Ruta principal para comprobar que la API esta funcionando.
@app.get("/")
def inicio():
    return {
        "mensaje": "API del Sistema de Pedidos para Cafeterias funcionando correctamente"
    }
