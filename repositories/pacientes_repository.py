from database.firebase_config import db
import datetime

class PacientesRepository:
    
    @staticmethod
    def _generar_terminos_busqueda(nombres, apellidos):
        terminos = set()
        texto_completo = f"{nombres} {apellidos}".lower()
        palabras = texto_completo.split()
        
        for palabra in palabras:
            for i in range(1, len(palabra) + 1):
                terminos.add(palabra[:i])
                
        terminos.add(str(apellidos).lower())
        return list(terminos)

    @staticmethod
    def registrar_paciente(dni, nombres, apellidos, telefono):
        terminos = PacientesRepository._generar_terminos_busqueda(nombres, apellidos)
        
        nuevo_paciente = {
            "dni": dni, 
            "nombres": nombres, 
            "apellidos": apellidos, 
            "telefono": telefono,
            "apellidos_lower": str(apellidos).lower(), 
            "terminos_busqueda": terminos, 
            "fecha_registro": datetime.datetime.now(datetime.timezone.utc)
        }
        db.collection("pacientes").document(dni).set(nuevo_paciente)

    @staticmethod
    def obtener_todos():
        pacientes_ref = db.collection("pacientes").stream()
        return [doc.to_dict() for doc in pacientes_ref]

    @staticmethod
    def obtener_por_dni(dni):
        doc = db.collection("pacientes").document(dni).get()
        return doc.to_dict() if doc.exists else None

    @staticmethod
    def buscar_paciente_mixto(query_text):
        query_text = str(query_text).strip()
        
        if query_text.isdigit():
            doc = db.collection("pacientes").document(query_text).get()
            return [doc.to_dict()] if doc.exists else []
        else:
            query_lower = query_text.lower() 
            
            pacientes_ref = db.collection("pacientes")\
                .where("terminos_busqueda", "array_contains", query_lower)\
                .limit(20).stream() 
                
            resultados_nuevos = [doc.to_dict() for doc in pacientes_ref]
            
            ref_antigua = db.collection("pacientes")\
                .where("apellidos_lower", ">=", query_lower)\
                .where("apellidos_lower", "<=", query_lower + "\uf8ff")\
                .limit(20).stream()
                
            resultados_antiguos = [doc.to_dict() for doc in ref_antigua]
            
            todos_los_resultados = {doc['dni']: doc for doc in (resultados_nuevos + resultados_antiguos)}
                
            return list(todos_los_resultados.values())

    @staticmethod
    def guardar_signos_vitales(dni, peso, talla, imc):
        nuevo_registro = {
            "peso": peso, "talla": talla, "imc": imc,
            "fecha_registro": datetime.datetime.now(datetime.timezone.utc)
        }
        db.collection("pacientes").document(dni).collection("signos_vitales").add(nuevo_registro)

    @staticmethod
    def obtener_historial_signos(dni):
        signos_ref = db.collection("pacientes").document(dni).collection("signos_vitales").stream()
        registros = [doc.to_dict() for doc in signos_ref]
        registros.sort(key=lambda x: x.get('fecha_registro', datetime.datetime.min), reverse=True)
        return registros

    @staticmethod
    def guardar_consulta(dni, motivo, diagnostico, medicamentos, instrucciones):
        nuevo_registro = {
            "motivo": motivo, 
            "diagnostico": diagnostico, 
            "medicamentos": medicamentos,
            "instrucciones": instrucciones,
            "fecha_registro": datetime.datetime.now(datetime.timezone.utc)
        }
        db.collection("pacientes").document(dni).collection("consultas_medicas").add(nuevo_registro)

    @staticmethod
    def obtener_historial_consultas(dni):
        consultas_ref = db.collection("pacientes").document(dni).collection("consultas_medicas").stream()
        registros = [doc.to_dict() for doc in consultas_ref]
        registros.sort(key=lambda x: x.get('fecha_registro', datetime.datetime.min), reverse=True)
        return registros

    # --- MÓDULO DE CAJA Y ADMISIONES ---
    @staticmethod
    def registrar_admision(dni, nombre_paciente, especialidad, monto, metodo_pago, autoriza_cortesia=""):
        nueva_admision = {
            "dni": dni,
            "nombre_paciente": nombre_paciente,
            "especialidad": especialidad,
            "monto": float(monto),
            "metodo_pago": metodo_pago,
            "autoriza_cortesia": autoriza_cortesia,
            "estado": "Pendiente de Triaje", 
            "fecha_registro": datetime.datetime.now(datetime.timezone.utc)
        }
        db.collection("admisiones_diarias").add(nueva_admision)

    @staticmethod
    def obtener_cola_triaje():
        cola_ref = db.collection("admisiones_diarias").where("estado", "==", "Pendiente de Triaje").stream()
        
        registros = []
        for doc in cola_ref:
            datos = doc.to_dict()
            datos['id_admision'] = doc.id 
            registros.append(datos)
            
        try:
            registros.sort(key=lambda x: x.get('fecha_registro', datetime.datetime.max))
        except:
            pass
            
        return registros

    @staticmethod
    def actualizar_estado_admision(id_admision, nuevo_estado):
        db.collection("admisiones_diarias").document(id_admision).update({"estado": nuevo_estado})

    @staticmethod
    def obtener_cola_consultorio():
        # Traemos solo a los pacientes que la enfermera ya evaluó
        cola_ref = db.collection("admisiones_diarias").where("estado", "==", "Listo para Consultorio").stream()
        
        registros = []
        for doc in cola_ref:
            datos = doc.to_dict()
            datos['id_admision'] = doc.id 
            registros.append(datos)
            
        try:
            # Ordenamos por hora de llegada original
            registros.sort(key=lambda x: x.get('fecha_registro', datetime.datetime.max))
        except:
            pass
            
        return registros