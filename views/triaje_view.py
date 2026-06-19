import flet as ft
from repositories.pacientes_repository import PacientesRepository

def obtener_triaje_view(page: ft.Page, on_navigate):
    usuario = getattr(page, "usuario_actual", None)
    nombre_usuario = usuario["nombre"] if usuario else "Enfermería"

    def cerrar_sesion(e):
        page.usuario_actual = None
        on_navigate("/login")

    barra_superior = ft.AppBar(
        leading=ft.Icon(ft.Icons.MONITOR_HEART, color="white"),
        title=ft.Text(f"Módulo de Triaje | {nombre_usuario}", color="white", size=18, weight="bold"),
        center_title=False,
        bgcolor=ft.Colors.TEAL_800,
        actions=[
            ft.TextButton(
                content=ft.Row([ft.Icon(ft.Icons.LOGOUT, color="white", size=18), ft.Text("Cerrar Sesión", color="white")]),
                on_click=cerrar_sesion,
                style=ft.ButtonStyle(padding=15)
            )
        ]
    )

    def mostrar_mensaje(texto, color=ft.Colors.GREEN_700):
        try:
            snack = ft.SnackBar(content=ft.Text(texto, color=ft.Colors.WHITE, weight="bold"), bgcolor=color)
            page.overlay.append(snack)
            snack.open = True
            page.update()
        except: pass

    # --- CONTENEDOR DE LA COLA ---
    lista_cola = ft.ListView(expand=True, spacing=10)

    # --- FORMULARIO DE SIGNOS VITALES ---
    input_peso = ft.TextField(label="Peso (kg)", width=120, keyboard_type="number")
    input_talla = ft.TextField(label="Talla (m)", width=120, keyboard_type="number")
    
    ticket_actual_id = ""
    paciente_actual_dni = ""

    def guardar_triage_y_derivar(e):
        try:
            if not input_peso.value or not input_talla.value:
                mostrar_mensaje("Debe ingresar peso y talla.", ft.Colors.RED_700)
                return
                
            p, t = float(input_peso.value), float(input_talla.value)
            imc = p / (t * t) if t > 0 else 0

            # 1. Guardamos los signos vitales en el historial
            PacientesRepository.guardar_signos_vitales(paciente_actual_dni, p, t, imc)
            
            # 2. Movemos al paciente a la cola del Doctor
            PacientesRepository.actualizar_estado_admision(ticket_actual_id, "Listo para Consultorio")
            
            page.pop_dialog()
            mostrar_mensaje("✅ Triaje completado. Paciente enviado a consultorio.", ft.Colors.GREEN_700)
            cargar_cola_espera() # Refrescamos la pantalla
            
        except ValueError:
            mostrar_mensaje("Por favor ingrese valores numéricos válidos", ft.Colors.RED_700)
        except Exception as ex:
            mostrar_mensaje(f"Error: {ex}", ft.Colors.RED_700)

    dialogo_triaje = ft.AlertDialog(
        title=ft.Text("Toma de Signos Vitales", weight="bold", color=ft.Colors.TEAL_800),
        content=ft.Column([
            ft.Text("Ingrese los datos del paciente para derivarlo a consultorio:"),
            ft.Row([input_peso, input_talla]),
        ], tight=True),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()),
            ft.ElevatedButton("Guardar y Derivar a Doctor", icon=ft.Icons.CHECK, bgcolor=ft.Colors.TEAL_700, color="white", on_click=guardar_triage_y_derivar),
        ]
    )

    def abrir_triaje(id_admision, dni_paciente):
        nonlocal ticket_actual_id, paciente_actual_dni
        ticket_actual_id = id_admision
        paciente_actual_dni = dni_paciente
        input_peso.value = ""
        input_talla.value = ""
        page.show_dialog(dialogo_triaje)

    def cargar_cola_espera():
        lista_cola.controls.clear()
        pacientes_esperando = PacientesRepository.obtener_cola_triaje()

        if not pacientes_esperando:
            # SOLUCIÓN: Centramos usando Row y Column puros
            lista_cola.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Column([
                            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=60, color=ft.Colors.GREY_400),
                            ft.Text("No hay pacientes en sala de espera.", size=16, weight="bold", color=ft.Colors.GREY_500)
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                    ], alignment=ft.MainAxisAlignment.CENTER),
                    padding=50
                )
            )
        else:
            for turno, ticket in enumerate(pacientes_esperando, 1):
                tarjeta = ft.Card(
                    elevation=2,
                    content=ft.Container(
                        padding=15,
                        content=ft.Row([
                            # SOLUCIÓN: Usamos CircleAvatar que se centra a sí mismo
                            ft.CircleAvatar(
                                content=ft.Text(f"#{turno}", size=20, weight="bold", color="white"),
                                bgcolor=ft.Colors.TEAL_600,
                                radius=25
                            ),
                            ft.Column([
                                ft.Text(ticket.get("nombre_paciente", "Desconocido"), size=16, weight="bold"),
                                ft.Text(f"DNI: {ticket.get('dni')} | Derivado a: {ticket.get('especialidad')}", color=ft.Colors.GREY_600, size=12)
                            ], expand=True),
                            ft.ElevatedButton(
                                "Llamar a Triaje", 
                                icon=ft.Icons.HEARING, 
                                bgcolor=ft.Colors.TEAL_600, 
                                color="white",
                                on_click=lambda e, id_adm=ticket['id_admision'], dni=ticket['dni']: abrir_triaje(id_adm, dni)
                            )
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                    )
                )
                lista_cola.controls.append(tarjeta)
        page.update()

    # Cargamos la lista al iniciar la pantalla
    cargar_cola_espera()

    return ft.View(
        route="/triaje",
        appbar=barra_superior,
        controls=[
            ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.PEOPLE_ALT, color=ft.Colors.TEAL_800, size=30),
                        ft.Text("Sala de Espera (Pendientes de Triaje)", size=22, weight="bold", color=ft.Colors.TEAL_900),
                        ft.Container(expand=True),
                        ft.IconButton(icon=ft.Icons.REFRESH, tooltip="Actualizar Cola", on_click=lambda _: cargar_cola_espera())
                    ]),
                    ft.Divider(height=20),
                    lista_cola
                ], spacing=10),
                padding=20, expand=True, bgcolor=ft.Colors.BLUE_GREY_50
            )
        ]
    )