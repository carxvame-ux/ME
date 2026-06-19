import flet as ft
from views.login_view import obtener_login_view
from views.dashboard_view import obtener_dashboard_view
from views.historia_clinica_view import obtener_historia_clinica_view
from views.triaje_view import obtener_triaje_view # <-- NUEVA IMPORTACIÓN

def main(page: ft.Page):
    # --- CONFIGURACIÓN DE LA VENTANA PRINCIPAL ---
    page.title = "Sistema Médico Empresarial"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window_width = 1200
    page.window_height = 800
    page.padding = 0
    page.bgcolor = ft.Colors.BLUE_GREY_50

    page.usuario_actual = None

    # --- CONTROLADORES DE SESIÓN Y ROLES ---
    def iniciar_sesion_exitosa(datos_usuario):
        page.usuario_actual = datos_usuario
        
        # EL GUARDIA DE SEGURIDAD: Direcciona según el rol
        rol = str(datos_usuario.get("rol", "")).lower()
        if rol == "enfermeria":
            cambiar_ruta("/triaje")
        else:
            cambiar_ruta("/")

    def cerrar_sesion():
        page.usuario_actual = None
        cambiar_ruta("/login")

    def navegar_a(ruta):
        cambiar_ruta(ruta)

    # --- ENRUTADOR CENTRAL DE SEGURIDAD ---
    def cambiar_ruta(ruta):
        page.views.clear()
        
        usuario_actual = getattr(page, "usuario_actual", None)
        
        if not usuario_actual and ruta != "/login":
            ruta = "/login"

        # ASIGNACIÓN DE VISTAS SEGÚN LA RUTA
        if ruta == "/login":
            page.views.append(obtener_login_view(page, iniciar_sesion_exitosa))
            
        elif ruta == "/":
            page.views.append(obtener_dashboard_view(page, on_navigate=navegar_a))
            
        elif ruta == "/triaje": # <-- NUEVA RUTA PROTEGIDA
            page.views.append(obtener_triaje_view(page, on_navigate=navegar_a))
            
        elif str(ruta).startswith("/paciente/"):
            partes = str(ruta).split("/")
            if len(partes) >= 4:
                dni = partes[2]
                seccion = partes[3]
            else:
                dni = partes[2]
                seccion = "datos"
            
            page.views.append(
                obtener_historia_clinica_view(
                    page, 
                    dni_seleccionado=dni, 
                    seccion_actual=seccion, 
                    on_navigate=navegar_a, 
                    on_back=lambda: navegar_a("/") # Regresa al inicio
                )
            )
            
        page.update()

    page.on_route_change = lambda e: cambiar_ruta(e.route)
    cambiar_ruta("/login")

if __name__ == "__main__":
    ft.app(target=main)