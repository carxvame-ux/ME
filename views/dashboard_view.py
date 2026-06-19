import flet as ft
from repositories.pacientes_repository import PacientesRepository
import datetime

def obtener_dashboard_view(page: ft.Page, on_navigate):
    usuario = getattr(page, "usuario_actual", None)
    nombre_usuario = usuario["nombre"] if usuario else "Usuario Desconocido"
    rol_usuario = str(usuario.get("rol", "")).lower() if usuario else "sin rol"

    def cerrar_sesion(e):
        page.usuario_actual = None
        on_navigate("/login")

    barra_superior = ft.AppBar(
        leading=ft.Icon(ft.Icons.LOCAL_HOSPITAL, color="white"),
        title=ft.Text(f"Panel Principal | {nombre_usuario} ({rol_usuario.capitalize()})", color="white", size=18, weight="bold"),
        center_title=False,
        bgcolor=ft.Colors.BLUE_900,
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

    # --- VARIABLES Y REFERENCIAS GLOBALES ---
    paciente_seleccionado_dni = ""
    paciente_seleccionado_nombre = ""

    # ==========================================
    # 1. MÓDULO DEL MÉDICO (COLA DE CONSULTORIO)
    # ==========================================
    contenedor_cola_doctor = ft.Column(visible=False, spacing=10) # Oculto por defecto
    lista_cola_doctor = ft.ListView(height=250, spacing=10) # Altura fija para no comerse la pantalla
    
    def cargar_cola_doctor():
        lista_cola_doctor.controls.clear()
        pacientes_esperando = PacientesRepository.obtener_cola_consultorio()
        
        if not pacientes_esperando:
            lista_cola_doctor.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Column([
                            ft.Icon(ft.Icons.CHAIR_ALT, size=40, color=ft.Colors.GREY_400),
                            ft.Text("La sala de espera de su consultorio está vacía.", color=ft.Colors.GREY_500, weight="bold")
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER)
                    ], alignment=ft.MainAxisAlignment.CENTER),
                    padding=20
                )
            )
        else:
            for turno, ticket in enumerate(pacientes_esperando, 1):
                tarjeta = ft.Card(
                    elevation=3,
                    # SOLUCIÓN: Eliminamos el 'color' del Card y lo pasamos al Container como 'bgcolor'
                    content=ft.Container(
                        padding=10,
                        bgcolor=ft.Colors.BLUE_50, # <-- El color va aquí (A prueba de balas)
                        content=ft.Row([
                            ft.CircleAvatar(content=ft.Text(f"#{turno}", weight="bold", color="white"), bgcolor=ft.Colors.BLUE_800),
                            ft.Column([
                                ft.Text(ticket.get("nombre_paciente", "Desconocido"), size=16, weight="bold"),
                                ft.Text(f"DNI: {ticket.get('dni')} | Derivado de: Triaje", color=ft.Colors.GREY_600, size=12)
                            ], expand=True),
                            ft.ElevatedButton(
                                "Atender (Ver Historia)", 
                                icon=ft.Icons.ARROW_FORWARD, 
                                bgcolor=ft.Colors.BLUE_800, 
                                color="white",
                                on_click=lambda e, d=ticket['dni'], id_adm=ticket['id_admision']: atender_paciente(d, id_adm)
                            )
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                    )
                )
                lista_cola_doctor.controls.append(tarjeta)
        page.update()
        
    def atender_paciente(dni, id_admision):
        # Al hacer clic, lo marcamos como "En Atención" para sacarlo de la cola y entramos a su HC
        PacientesRepository.actualizar_estado_admision(id_admision, "En Atención")
        on_navigate(f"/paciente/{dni}/datos")

    # Si es el Doctor o el Admin, encendemos la vista de la cola
    if rol_usuario in ["administrador", "medico"]:
        contenedor_cola_doctor.visible = True
        contenedor_cola_doctor.controls = [
            ft.Row([
                ft.Icon(ft.Icons.MEETING_ROOM, color=ft.Colors.BLUE_900, size=28),
                ft.Text("Pacientes Esperando en Puerta", size=20, weight="bold", color=ft.Colors.BLUE_900),
                ft.Container(expand=True),
                ft.IconButton(icon=ft.Icons.REFRESH, tooltip="Actualizar Puerta", on_click=lambda _: cargar_cola_doctor())
            ]),
            lista_cola_doctor,
            ft.Divider(height=30, color=ft.Colors.BLUE_GREY_200)
        ]
        cargar_cola_doctor()


    # ==========================================
    # 2. MÓDULO DE CAJA (RECEPCIÓN)
    # ==========================================
    drop_especialidad = ft.Dropdown(label="Especialidad / Servicio", options=[ft.dropdown.Option("Medicina General"), ft.dropdown.Option("Gastroenterología"), ft.dropdown.Option("Pediatría"), ft.dropdown.Option("Procedimiento Médico")], width=300)
    input_monto = ft.TextField(label="Monto a Cobrar (S/)", value="50.00", width=140, keyboard_type="number")
    input_autoriza = ft.TextField(label="Firma del Doctor (Solo Cortesía)", width=300, disabled=True)

    def cambiar_metodo_pago(e):
        if drop_metodo.value == "Cortesía":
            input_monto.value = "0.00"
            input_monto.disabled = True
            input_autoriza.disabled = False
        else:
            input_monto.value = "50.00" 
            input_monto.disabled = False
            input_autoriza.value = ""
            input_autoriza.disabled = True
        page.update()

    drop_metodo = ft.Dropdown(label="Método de Pago", options=[ft.dropdown.Option("Efectivo"), ft.dropdown.Option("Yape"), ft.dropdown.Option("Plin"), ft.dropdown.Option("Transferencia"), ft.dropdown.Option("Cortesía")], width=150)
    drop_metodo.on_select = cambiar_metodo_pago

    def procesar_admision(e):
        if not drop_especialidad.value or not drop_metodo.value or not input_monto.value:
            mostrar_mensaje("Complete la especialidad, método y monto.", ft.Colors.RED_700)
            return
        monto_final = input_monto.value
        if drop_metodo.value == "Cortesía":
            if not str(input_autoriza.value).strip():
                mostrar_mensaje("⚠️ Falta la firma de cortesía.", ft.Colors.RED_700)
                return
            monto_final = "0.00"
        try:
            PacientesRepository.registrar_admision(paciente_seleccionado_dni, paciente_seleccionado_nombre, drop_especialidad.value, monto_final, drop_metodo.value, input_autoriza.value)
            page.pop_dialog()
            mostrar_mensaje(f"✅ ¡{paciente_seleccionado_nombre} enviado a Triaje!", ft.Colors.GREEN_700)
        except Exception as ex:
            mostrar_mensaje(f"Error: {ex}", ft.Colors.RED_700)

    dialogo_admision = ft.AlertDialog(
        title=ft.Text("Admisión y Caja", weight="bold"),
        content=ft.Column([drop_especialidad, ft.Row([drop_metodo, input_monto]), input_autoriza], tight=True),
        actions=[
            ft.TextButton("Cancelar", on_click=lambda _: page.pop_dialog()),
            ft.ElevatedButton("Cobrar y Enviar a Triaje", bgcolor=ft.Colors.GREEN_600, color="white", on_click=procesar_admision),
        ]
    )

    def abrir_opciones_paciente(dni, nombres, apellidos):
        nonlocal paciente_seleccionado_dni, paciente_seleccionado_nombre
        paciente_seleccionado_dni = dni
        paciente_seleccionado_nombre = f"{nombres} {apellidos}"
        botones_accion = [ft.ElevatedButton("Cobrar Consulta (Admisión)", icon=ft.Icons.POINT_OF_SALE, bgcolor=ft.Colors.GREEN_600, color="white", width=300, on_click=lambda _: [page.pop_dialog(), page.show_dialog(dialogo_admision)])]
        
        if rol_usuario in ["administrador", "medico"]:
            botones_accion.append(ft.ElevatedButton("Ver Historia Clínica (Archivo)", icon=ft.Icons.FOLDER_SHARED, bgcolor=ft.Colors.BLUE_700, color="white", width=300, on_click=lambda _: [page.pop_dialog(), on_navigate(f"/paciente/{dni}/datos")]))

        page.show_dialog(ft.AlertDialog(title=ft.Text(f"Paciente: {paciente_seleccionado_nombre}", size=18, weight="bold"), content=ft.Column(botones_accion, tight=True, spacing=10), actions=[ft.TextButton("Cerrar", on_click=lambda _: page.pop_dialog())]))

    # ==========================================
    # 3. BUSCADOR GENERAL HISTÓRICO
    # ==========================================
    lista_pacientes = ft.ListView(expand=True, spacing=10)
    input_busqueda = ft.TextField(label="Buscar paciente en el archivo general...", prefix_icon=ft.Icons.SEARCH, expand=True)

    def ejecutar_busqueda(e):
        query = str(input_busqueda.value).strip()
        lista_pacientes.controls.clear()
        if not query:
            lista_pacientes.controls.append(ft.Container(content=ft.Text("Escriba un DNI o Apellido para buscar pacientes históricos.", color=ft.Colors.GREY_500, italic=True), padding=20))
            page.update()
            return

        resultados = PacientesRepository.buscar_paciente_mixto(query)
        if resultados:
            for datos in resultados:
                nombres, apellidos, dni = datos.get('nombres', ''), datos.get('apellidos', ''), datos.get('dni', '')
                iniciales = f"{nombres[0]}{apellidos[0]}".upper() if nombres and apellidos else "XX"
                tarjeta = ft.Card(
                    content=ft.Container(
                        content=ft.ListTile(
                            leading=ft.CircleAvatar(content=ft.Text(iniciales, weight="bold", color="white"), bgcolor=ft.Colors.BLUE_700),
                            title=ft.Text(f"{apellidos}, {nombres}", weight="bold"),
                            subtitle=ft.Text(f"DNI: {dni} | Tel: {datos.get('telefono', 'N/A')}"),
                            trailing=ft.Icon(ft.Icons.TOUCH_APP, color=ft.Colors.BLUE_700),
                            on_click=lambda e, d=dni, n=nombres, a=apellidos: abrir_opciones_paciente(d, n, a) 
                        ), padding=5
                    )
                )
                lista_pacientes.controls.append(tarjeta)
        else:
            lista_pacientes.controls.append(ft.Text(f"No se encontró a nadie llamado '{query}'", color=ft.Colors.RED_700))
        page.update()

    input_busqueda.on_submit = ejecutar_busqueda
    ejecutar_busqueda(None)

    # El cuerpo completo scrollable
    cuerpo_principal = ft.Column([
        contenedor_cola_doctor, # Aparece solo si es doc/admin
        ft.Row([
            ft.Icon(ft.Icons.FOLDER_SHARED, color=ft.Colors.BLUE_900),
            ft.Text("Archivo General de Pacientes", size=20, weight="bold", color=ft.Colors.BLUE_900)
        ]),
        ft.Row([input_busqueda, ft.ElevatedButton("Buscar", icon=ft.Icons.SEARCH, bgcolor=ft.Colors.BLUE_700, color="white", height=55, on_click=ejecutar_busqueda)]),
        lista_pacientes
    ], spacing=15, expand=True, scroll=ft.ScrollMode.AUTO)

    return ft.View(
        route="/",
        appbar=barra_superior,
        controls=[ft.Container(content=cuerpo_principal, padding=20, expand=True, bgcolor=ft.Colors.BLUE_GREY_50)]
    )