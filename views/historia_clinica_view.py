import flet as ft
from repositories.pacientes_repository import PacientesRepository
from utils.generador_pdf import crear_pdf_receta, enviar_a_impresora 
from utils.lector_catalogo import CATALOGO_MEDICAMENTOS 

def obtener_historia_clinica_view(page: ft.Page, dni_seleccionado, seccion_actual, on_navigate, on_back):
    datos_paciente = PacientesRepository.obtener_por_dni(dni_seleccionado)
    if datos_paciente:
        nombre_completo = f"{datos_paciente.get('nombres', '')} {datos_paciente.get('apellidos', '')}"
        telefono = datos_paciente.get('telefono', '')
    else:
        nombre_completo, telefono = "Paciente no encontrado", ""

    def mostrar_mensaje(texto, color=ft.Colors.GREEN_700):
        try:
            snack = ft.SnackBar(content=ft.Text(texto, color=ft.Colors.WHITE, weight="bold"), bgcolor=color)
            page.overlay.append(snack)
            snack.open = True
            page.update()
        except: pass

    def crear_boton_pestaña(texto, icono, seccion_obj):
        es_activo = (seccion_actual == seccion_obj)
        color_fondo = ft.Colors.BLUE_700 if es_activo else ft.Colors.TRANSPARENT
        color_texto = ft.Colors.WHITE if es_activo else ft.Colors.BLUE_700
        return ft.TextButton(
            content=ft.Row([ft.Icon(icono, color=color_texto), ft.Text(texto, color=color_texto, weight="bold")]),
            style=ft.ButtonStyle(bgcolor=color_fondo, shape=ft.RoundedRectangleBorder(radius=8)),
            on_click=lambda e: on_navigate(f"/paciente/{dni_seleccionado}/{seccion_obj}")
        )

    menu_pestañas = ft.Row([
        crear_boton_pestaña("Datos Generales", ft.Icons.PERSON, "datos"),
        crear_boton_pestaña("Signos Vitales", ft.Icons.FAVORITE, "signos"),
        crear_boton_pestaña("Consultas Médicas", ft.Icons.MEDICAL_SERVICES, "consultas"),
    ], alignment=ft.MainAxisAlignment.START)

    # --- CONTENIDO DINÁMICO ---
    if seccion_actual == "datos":
        contenido_pantalla = ft.Column([
            ft.Text("Información del Paciente", size=20, weight="bold", color=ft.Colors.BLUE_900),
            ft.Divider(),
            ft.Text(f"Nombre: {nombre_completo}", size=16),
            ft.Text(f"DNI: {dni_seleccionado}", size=16),
            ft.Text(f"Teléfono: {telefono if telefono else 'No registrado'}", size=16),
        ], scroll=ft.ScrollMode.AUTO, expand=True)
    
    elif seccion_actual == "signos":
        input_peso = ft.TextField(label="Peso (kg)", width=150, keyboard_type="number")
        input_talla = ft.TextField(label="Talla (m)", width=150, keyboard_type="number")
        lista_historial_signos = ft.ListView(expand=True, spacing=5)

        def cargar_historial_signos():
            lista_historial_signos.controls.clear()
            for reg in PacientesRepository.obtener_historial_signos(dni_seleccionado):
                p, t, imc = reg.get('peso', 0), reg.get('talla', 0), reg.get('imc', 0)
                f_obj = reg.get('fecha_registro')
                
                if f_obj:
                    meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
                    f_str = f"{f_obj.day} de {meses[f_obj.month - 1]} de {f_obj.year}"
                else:
                    f_str = "Sin fecha"

                lista_historial_signos.controls.append(
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.MONITOR_HEART, color=ft.Colors.RED_400),
                        title=ft.Text(f"{f_str}", weight="bold"),
                        subtitle=ft.Text(f"Peso: {p}kg | Talla: {t}m | IMC: {imc:.2f}")
                    )
                )
            page.update()

        def calcular_y_guardar_signos(e):
            try:
                if not input_peso.value or not input_talla.value: return
                p, t = float(input_peso.value), float(input_talla.value)
                if t > 0:
                    PacientesRepository.guardar_signos_vitales(dni_seleccionado, p, t, p/(t*t))
                    input_peso.value, input_talla.value = "", ""
                    cargar_historial_signos()
                    mostrar_mensaje("Triage guardado correctamente")
            except ValueError:
                pass

        cargar_historial_signos() 
        contenido_pantalla = ft.Column([
            ft.Text("Registrar Nuevo Triage", size=20, weight="bold", color=ft.Colors.BLUE_900),
            ft.Row([input_peso, input_talla, ft.ElevatedButton(content=ft.Text("Guardar", color="white"), bgcolor=ft.Colors.BLUE_700, on_click=calcular_y_guardar_signos)], alignment=ft.MainAxisAlignment.START),
            ft.Divider(),
            ft.Text("Historial de Triage", size=18, weight="bold", color=ft.Colors.BLUE_900),
            ft.Container(content=lista_historial_signos, expand=True)
        ], expand=True)

    else:
        # --- NUEVA FUNCIÓN: LECTURA DE TRIAJE EN VIVO PARA EL MÉDICO ---
        historial_signos = PacientesRepository.obtener_historial_signos(dni_seleccionado)
        banner_triaje = ft.Container()
        
        if historial_signos:
            ultimo_signo = historial_signos[0]
            p, t, imc = ultimo_signo.get('peso', 0), ultimo_signo.get('talla', 0), ultimo_signo.get('imc', 0)
            
            # SOLUCIÓN: Quitamos el 'border' conflictivo. El 'bgcolor' es suficiente.
            banner_triaje = ft.Container(
                bgcolor=ft.Colors.TEAL_50,
                padding=15,
                border_radius=8,
                content=ft.Row([
                    ft.Icon(ft.Icons.INFO_OUTLINE, color=ft.Colors.TEAL_700),
                    ft.Text(f"Datos de Triaje Reciente: Peso {p}kg | Talla {t}m | IMC {imc:.2f}", weight="bold", color=ft.Colors.TEAL_900)
                ])
            )

        input_motivo = ft.TextField(label="Motivo de la Consulta", multiline=True, min_lines=2, max_lines=4)
        input_diagnostico = ft.TextField(label="Diagnóstico", multiline=True, min_lines=2, max_lines=4)
        input_instrucciones = ft.TextField(label="Instrucciones Médicas Generales", multiline=True, min_lines=2)
        
        sugerencias_med = ft.ListView(spacing=2, height=150)
        contenedor_sugerencias = ft.Container(
            content=sugerencias_med, bgcolor=ft.Colors.BLUE_GREY_50, border_radius=5, visible=False, padding=5
        )

        def buscar_medicamento(e):
            query = in_med.value.lower()
            sugerencias_med.controls.clear()
            if len(query) >= 3: 
                resultados = [m for m in CATALOGO_MEDICAMENTOS if query in m.lower()][:15]
                if resultados:
                    contenedor_sugerencias.visible = True
                    for r in resultados:
                        sugerencias_med.controls.append(
                            ft.ListTile(leading=ft.Icon(ft.Icons.MEDICATION, color=ft.Colors.BLUE_300), title=ft.Text(r, size=13), on_click=lambda e, med=r: seleccionar_sugerencia(med))
                        )
                else:
                    contenedor_sugerencias.visible = False
            else:
                contenedor_sugerencias.visible = False
            page.update()

        def seleccionar_sugerencia(med):
            in_med.value = med
            contenedor_sugerencias.visible = False
            in_dosis.focus() 
            page.update()

        in_med = ft.TextField(label="Buscar Medicamento Oficial", expand=True, on_change=buscar_medicamento)
        in_dosis = ft.TextField(label="Tomar", width=150)
        in_frec = ft.TextField(label="Frecuencia", width=150)
        
        medicamentos_temporales = []
        vista_meds_agregados = ft.Column(spacing=5)
        lista_historial_consultas = ft.ListView(expand=True, spacing=15)

        def actualizar_vista_meds_temporales():
            vista_meds_agregados.controls.clear()
            for i, m in enumerate(medicamentos_temporales):
                vista_meds_agregados.controls.append(
                    ft.Container(
                        bgcolor=ft.Colors.BLUE_50, padding=10, border_radius=5,
                        content=ft.Row([
                            ft.Icon(ft.Icons.CHECK_CIRCLE, color=ft.Colors.BLUE_700),
                            ft.Text(f"{m['nombre']} | {m['dosis']} | {m['frecuencia']}", expand=True, weight="bold"),
                            ft.IconButton(icon=ft.Icons.DELETE, icon_color=ft.Colors.RED_700, on_click=lambda e, idx=i: eliminar_med_temporal(idx))
                        ])
                    )
                )
            page.update()

        def eliminar_med_temporal(idx):
            medicamentos_temporales.pop(idx)
            actualizar_vista_meds_temporales()

        def agregar_medicamento(e):
            if not in_med.value: return
            medicamentos_temporales.append({"nombre": in_med.value, "dosis": in_dosis.value, "frecuencia": in_frec.value})
            in_med.value, in_dosis.value, in_frec.value = "", "", ""
            contenedor_sugerencias.visible = False
            actualizar_vista_meds_temporales()

        def imprimir_receta(e, fecha, motivo, diagnostico, meds, instrucciones):
            try:
                ruta = crear_pdf_receta(nombre_completo, dni_seleccionado, fecha, motivo, diagnostico, meds, instrucciones)
                exito, nombre_impresora = enviar_a_impresora(ruta)
                
                if exito:
                    mostrar_mensaje(f"Enviando a impresora predeterminada...", ft.Colors.GREEN_700)
                else:
                    mostrar_mensaje("PDF generado, pero falló la impresión automática.", ft.Colors.ORANGE_700)
            except Exception as ex:
                mostrar_mensaje("Error crítico al procesar la receta.", ft.Colors.RED_700)

        def cargar_historial_consultas():
            lista_historial_consultas.controls.clear()
            for reg in PacientesRepository.obtener_historial_consultas(dni_seleccionado):
                m, d = reg.get('motivo', ''), reg.get('diagnostico', '')
                meds = reg.get('medicamentos', [])
                inst = reg.get('instrucciones', '')
                f_obj = reg.get('fecha_registro')
                
                if f_obj:
                    meses = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
                    fecha_limpia = f"{f_obj.day} de {meses[f_obj.month - 1]} de {f_obj.year}"
                else:
                    fecha_limpia = "Sin fecha"
                
                filas_meds = ft.Column(spacing=10)
                filas_meds.controls.append(ft.Row([
                    ft.Text("MEDICAMENTOS", size=11, weight="bold", color=ft.Colors.BLUE_GREY_400, expand=2),
                    ft.Text("TOMAR", size=11, weight="bold", color=ft.Colors.BLUE_GREY_400, expand=1),
                    ft.Text("FRECUENCIA", size=11, weight="bold", color=ft.Colors.BLUE_GREY_400, expand=1),
                ]))
                filas_meds.controls.append(ft.Divider(height=1, color=ft.Colors.GREY_200))
                
                for med in meds:
                    filas_meds.controls.append(ft.Row([
                        ft.Row([
                            ft.Icon(ft.Icons.CHECK, color=ft.Colors.GREEN_500, size=18), 
                            ft.Text(med.get('nombre',''), weight="bold")
                        ], expand=2, vertical_alignment=ft.CrossAxisAlignment.START),
                        ft.Text(med.get('dosis',''), expand=1),
                        ft.Text(med.get('frecuencia',''), expand=1),
                    ], vertical_alignment=ft.CrossAxisAlignment.START))
                    
                    filas_meds.controls.append(ft.Divider(height=1, color=ft.Colors.GREY_100))

                boton_impresion = ft.ElevatedButton(
                    content=ft.Row([ft.Icon(ft.Icons.PRINT, color="white", size=16), ft.Text("Imprimir Receta", color="white", weight="bold")]),
                    bgcolor=ft.Colors.BLUE_700,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=6), padding=10),
                    on_click=lambda e, f=fecha_limpia, mo=m, di=d, me=meds, ins=inst: imprimir_receta(e, f, mo, di, me, ins)
                )

                tarjeta_consulta = ft.Card(
                    elevation=2,
                    content=ft.Container(
                        padding=0, 
                        content=ft.Column([
                            ft.Container(
                                bgcolor=ft.Colors.BLUE_GREY_50, padding=10, border_radius=10,
                                content=ft.Row([
                                    ft.Row([
                                        ft.Text("Receta Médica", weight="bold", color=ft.Colors.BLUE_GREY_900),
                                        ft.Text(f" {fecha_limpia} por Dr. Jesús García Mendoza", size=12, color=ft.Colors.BLUE_GREY_500),
                                    ]),
                                    boton_impresion 
                                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
                            ),
                            ft.Container(
                                padding=15,
                                content=ft.Column([
                                    ft.Text("DIAGNÓSTICO", size=11, weight="bold", color=ft.Colors.GREY_500),
                                    ft.Text(d, size=14),
                                    ft.Divider(height=20, color=ft.Colors.GREY_200),
                                    filas_meds,
                                    ft.Container(height=10),
                                    ft.Text("INSTRUCCIONES MÉDICAS", size=11, weight="bold", color=ft.Colors.GREY_500),
                                    ft.Text(inst, size=14)
                                ])
                            )
                        ], spacing=0)
                    )
                )
                lista_historial_consultas.controls.append(tarjeta_consulta)
            page.update()

        def guardar_consulta(e):
            if not input_motivo.value or not input_diagnostico.value: return
            PacientesRepository.guardar_consulta(
                dni_seleccionado, input_motivo.value, input_diagnostico.value, 
                medicamentos_temporales, input_instrucciones.value
            )
            input_motivo.value, input_diagnostico.value, input_instrucciones.value = "", "", ""
            medicamentos_temporales.clear()
            actualizar_vista_meds_temporales()
            cargar_historial_consultas()
            mostrar_mensaje("¡Consulta guardada con éxito!")

        cargar_historial_consultas()
        
        formulario_nueva_consulta = ft.Column([
            banner_triaje, # <-- EL BANNER EN VIVO INYECTADO AQUÍ
            ft.Container(height=10),
            ft.Text("NUEVA CONSULTA MÉDICA", size=16, weight="bold", color=ft.Colors.BLUE_700),
            input_motivo, input_diagnostico,
            ft.Divider(height=20),
            ft.Text("RECETA E INDICACIONES", size=16, weight="bold", color=ft.Colors.BLUE_700),
            
            ft.Column([
                ft.Row([in_med, in_dosis, in_frec, ft.IconButton(icon=ft.Icons.ADD_CIRCLE, icon_color=ft.Colors.GREEN_700, icon_size=35, on_click=agregar_medicamento)]),
                contenedor_sugerencias
            ], spacing=0),
            
            vista_meds_agregados,
            input_instrucciones,
            ft.Container(height=10),
            ft.ElevatedButton(content=ft.Text("Guardar Historial Clínico", color="white", weight="bold"), bgcolor=ft.Colors.BLUE_700, height=45, width=300, on_click=guardar_consulta),
            ft.Divider(height=40)
        ])

        contenido_pantalla = ft.Column([
            formulario_nueva_consulta,
            ft.Text("Historial Clínico", size=18, weight="bold", color=ft.Colors.BLUE_900),
            ft.Container(content=lista_historial_consultas, expand=True)
        ], expand=True, scroll=ft.ScrollMode.AUTO)

    return ft.View(
        route=f"/paciente/{dni_seleccionado}/{seccion_actual}",
        controls=[
            ft.AppBar(
                title=ft.Text(f"Historia Clínica - {nombre_completo}", color="white"), 
                bgcolor=ft.Colors.BLUE_700,
                leading=ft.IconButton(icon=ft.Icons.ARROW_BACK, icon_color="white", on_click=lambda _: on_back())
            ),
            ft.Container(content=menu_pestañas, padding=10),
            ft.Divider(height=1),
            ft.Container(content=contenido_pantalla, padding=20, expand=True)
        ]
    )