# -*- coding: utf-8 -*-
# =============================================================================
# Sistema Integral de Gestión de Clientes, Servicios y Reservas - Software FJ
# Curso: Programación (213023) - UNAD - Fase 4: Componente práctico
# Archivo: interfaz_software_fj.py (ventana gráfica hecha con Tkinter)
# Descripción: permite registrar clientes, crear servicios, reservar, cobrar,
# cancelar, ver facturas, consultar reportes y revisar el log en tiempo real.
# Todos los errores se muestran en pantalla y se guardan en software_fj.log.
# Ejecución: python interfaz_software_fj.py
# =============================================================================

import tkinter as tk  # Biblioteca estándar de Python para ventanas
from tkinter import ttk, messagebox  # Controles con estilo moderno y cuadros de mensaje
from datetime import datetime, timedelta  # Fechas para el formulario de reservas
import software_fj as fj  # Núcleo del sistema (clases, excepciones y simulación)


class AplicacionSoftwareFJ(tk.Tk):  # Ventana principal; hereda de la ventana de Tkinter
    """Interfaz gráfica del sistema Software FJ."""  # Documentación de la clase

    def __init__(self):  # Constructor de la ventana
        super().__init__()  # Crea la ventana de Tkinter
        self.sistema = fj.SistemaSoftwareFJ()  # Sistema vacío con sus listas en memoria
        self.title("Software FJ - Gestión de Clientes, Servicios y Reservas")  # Título de la ventana
        self.geometry("1150x700")  # Tamaño inicial
        self.minsize(980, 620)  # Tamaño mínimo
        self._crear_estilos()  # Define fuentes y colores
        self._crear_encabezado()  # Título y botones generales
        self.pestanas = ttk.Notebook(self)  # Contenedor de pestañas
        self.pestanas.pack(fill="both", expand=True, padx=10, pady=(0, 6))  # Ocupa el centro de la ventana
        self._crear_pestana_clientes()  # Pestaña de clientes
        self._crear_pestana_servicios()  # Pestaña de servicios
        self._crear_pestana_reservas()  # Pestaña de reservas
        self._crear_pestana_reportes()  # Pestaña de reportes
        self._crear_pestana_registro()  # Pestaña del log
        self.var_estado = tk.StringVar(value="Listo.")  # Texto de la barra de estado
        ttk.Label(self, textvariable=self.var_estado, style="Estado.TLabel", anchor="w").pack(fill="x")  # Barra
        fj.OYENTES_LOG.append(self._recibir_log)  # Se suscribe al log para ver los eventos en vivo
        self.protocol("WM_DELETE_WINDOW", self._cerrar)  # Acción al cerrar la ventana
        self._refrescar_todo()  # Dibuja las tablas vacías
        fj.registrar_log("INFO", "Interfaz gráfica iniciada.")  # Registra el inicio

    # =========================================================================
    # Construcción de la interfaz
    # =========================================================================
    def _crear_estilos(self):  # Configura la apariencia
        estilo = ttk.Style(self)  # Objeto de estilos
        if "clam" in estilo.theme_names():  # Si el tema "clam" existe
            estilo.theme_use("clam")  # Lo usa porque se ve igual en Windows y Linux
        estilo.configure("Titulo.TLabel", font=("Segoe UI", 16, "bold"))  # Estilo del título
        estilo.configure("Estado.TLabel", padding=(10, 4), background="#e8e8e8")  # Estilo de la barra de estado
        estilo.configure("Treeview", rowheight=24)  # Altura de las filas de las tablas
        estilo.configure("Accion.TButton", font=("Segoe UI", 9, "bold"))  # Estilo de los botones principales

    def _crear_encabezado(self):  # Título y botones generales
        marco = ttk.Frame(self, padding=(10, 10, 10, 6))  # Marco superior
        marco.pack(fill="x")  # Ocupa todo el ancho
        ttk.Label(marco, text="Software FJ", style="Titulo.TLabel").pack(side="left")  # Título
        ttk.Button(marco, text="Reiniciar sistema", command=self._reiniciar).pack(side="right", padx=4)  # Botón
        ttk.Button(marco, text="Cargar simulación (27 operaciones)", style="Accion.TButton",  # Botón de simulación
                   command=self._cargar_simulacion).pack(side="right", padx=4)  # Lo ubica a la derecha

    def _formulario(self, padre, titulo):  # Crea un marco con título para formularios
        marco = ttk.LabelFrame(padre, text=titulo, padding=10)  # Marco con borde y título
        marco.columnconfigure(1, weight=1)  # La columna de los campos se estira
        return marco  # Devuelve el marco

    def _campo(self, padre, fila, etiqueta, valor="", variable_etiqueta=None):  # Crea etiqueta + caja de texto
        if variable_etiqueta is not None:  # Si la etiqueta cambia según el tipo de servicio
            ttk.Label(padre, textvariable=variable_etiqueta).grid(row=fila, column=0, sticky="w", pady=3)  # Dinámica
        else:  # Si la etiqueta es fija
            ttk.Label(padre, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=3)  # Etiqueta fija
        entrada = ttk.Entry(padre, width=30)  # Caja de texto
        entrada.grid(row=fila, column=1, sticky="ew", pady=3, padx=(8, 0))  # La ubica a la derecha
        if valor:  # Si hay un valor inicial
            entrada.insert(0, valor)  # Lo escribe en la caja
        return entrada  # Devuelve la caja para leerla después

    def _tabla(self, padre, columnas):  # Crea una tabla (Treeview) con barra de desplazamiento
        marco = ttk.Frame(padre)  # Marco que contiene la tabla y la barra
        tabla = ttk.Treeview(marco, columns=[c[0] for c in columnas], show="headings", selectmode="browse")  # Tabla
        for clave, titulo, ancho in columnas:  # Recorre las columnas pedidas
            tabla.heading(clave, text=titulo)  # Título de la columna
            tabla.column(clave, width=ancho, anchor="w")  # Ancho y alineación
        barra = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)  # Barra vertical
        tabla.configure(yscrollcommand=barra.set)  # Conecta la tabla con la barra
        tabla.pack(side="left", fill="both", expand=True)  # Ubica la tabla
        barra.pack(side="right", fill="y")  # Ubica la barra
        return marco, tabla  # Devuelve el marco (para ubicarlo) y la tabla (para llenarla)

    # --- Pestaña Clientes ---
    def _crear_pestana_clientes(self):  # Formulario y tabla de clientes
        pestana = ttk.Frame(self.pestanas, padding=10)  # Contenido de la pestaña
        self.pestanas.add(pestana, text="Clientes")  # Agrega la pestaña
        formulario = self._formulario(pestana, "Registrar cliente")  # Marco del formulario
        formulario.pack(side="left", fill="y", padx=(0, 10))  # Lo ubica a la izquierda
        self.ent_nombre = self._campo(formulario, 0, "Nombre completo:")  # Campo nombre
        self.ent_documento = self._campo(formulario, 1, "Documento:")  # Campo documento
        self.ent_correo = self._campo(formulario, 2, "Correo:")  # Campo correo
        self.ent_telefono = self._campo(formulario, 3, "Celular:")  # Campo teléfono
        ttk.Button(formulario, text="Registrar cliente", style="Accion.TButton",  # Botón de registro
                   command=self._registrar_cliente).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))  # Lo ubica bajo los campos
        ttk.Label(formulario, text="Documento: 6 a 10 dígitos.\nCelular: 10 dígitos, empieza por 3.",  # Ayuda
                  foreground="#555555").grid(row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))  # La ubica
        marco, self.tabla_clientes = self._tabla(pestana, [  # Tabla de clientes
            ("id", "ID", 60), ("nombre", "Nombre", 170), ("documento", "Documento", 100),  # Columnas 1 a 3
            ("correo", "Correo", 190), ("telefono", "Celular", 100), ("pagadas", "Pagadas", 70),  # Columnas 4 a 6
            ("frecuente", "Frecuente", 80)])  # Columna 7
        marco.pack(side="left", fill="both", expand=True)  # Ubica la tabla

    # --- Pestaña Servicios ---
    def _crear_pestana_servicios(self):  # Formulario y tabla de servicios
        pestana = ttk.Frame(self.pestanas, padding=10)  # Contenido de la pestaña
        self.pestanas.add(pestana, text="Servicios")  # Agrega la pestaña
        formulario = self._formulario(pestana, "Crear servicio")  # Marco del formulario
        formulario.pack(side="left", fill="y", padx=(0, 10))  # Lo ubica a la izquierda
        ttk.Label(formulario, text="Tipo de servicio:").grid(row=0, column=0, sticky="w", pady=3)  # Etiqueta
        self.cmb_tipo = ttk.Combobox(formulario, state="readonly", values=list(fj.TIPOS_SERVICIO))  # Lista de tipos
        self.cmb_tipo.grid(row=0, column=1, sticky="ew", pady=3, padx=(8, 0))  # La ubica
        self.cmb_tipo.current(0)  # Selecciona el primer tipo
        self.cmb_tipo.bind("<<ComboboxSelected>>", self._cambiar_tipo_servicio)  # Cambia la etiqueta del dato propio
        self.ent_nombre_servicio = self._campo(formulario, 1, "Nombre:")  # Campo nombre
        self.ent_tarifa = self._campo(formulario, 2, "Tarifa por hora ($):")  # Campo tarifa
        self.var_dato_servicio = tk.StringVar()  # Etiqueta que cambia según el tipo
        self.ent_dato_servicio = self._campo(formulario, 3, "", variable_etiqueta=self.var_dato_servicio)  # Campo
        ttk.Button(formulario, text="Crear servicio", style="Accion.TButton",  # Botón para crear
                   command=self._crear_servicio).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0))  # Lo ubica bajo los campos
        ttk.Button(formulario, text="Activar / desactivar el seleccionado",  # Botón de disponibilidad
                   command=self._alternar_servicio).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(6, 0))  # Lo ubica debajo
        self._cambiar_tipo_servicio()  # Pone la etiqueta correcta del dato propio
        marco, self.tabla_servicios = self._tabla(pestana, [  # Tabla de servicios
            ("id", "ID", 60), ("tipo", "Tipo", 130), ("nombre", "Nombre", 170),  # Columnas 1 a 3
            ("tarifa", "Tarifa/hora", 100), ("detalle", "Detalle", 220), ("estado", "Estado", 80)])  # Columnas 4 a 6
        marco.pack(side="left", fill="both", expand=True)  # Ubica la tabla

    # --- Pestaña Reservas ---
    def _crear_pestana_reservas(self):  # Formulario, tabla y acciones de reservas
        pestana = ttk.Frame(self.pestanas, padding=10)  # Contenido de la pestaña
        self.pestanas.add(pestana, text="Reservas")  # Agrega la pestaña
        izquierda = ttk.Frame(pestana)  # Columna izquierda
        izquierda.pack(side="left", fill="y", padx=(0, 10))  # La ubica
        formulario = self._formulario(izquierda, "Nueva reserva")  # Marco del formulario
        formulario.pack(fill="x")  # Lo ubica arriba
        ttk.Label(formulario, text="Cliente:").grid(row=0, column=0, sticky="w", pady=3)  # Etiqueta
        self.cmb_cliente = ttk.Combobox(formulario, state="readonly", width=32)  # Lista de clientes
        self.cmb_cliente.grid(row=0, column=1, sticky="ew", pady=3, padx=(8, 0))  # La ubica
        ttk.Label(formulario, text="Servicio:").grid(row=1, column=0, sticky="w", pady=3)  # Etiqueta
        self.cmb_servicio = ttk.Combobox(formulario, state="readonly", width=32)  # Lista de servicios
        self.cmb_servicio.grid(row=1, column=1, sticky="ew", pady=3, padx=(8, 0))  # La ubica
        self.cmb_servicio.bind("<<ComboboxSelected>>", self._cambiar_servicio_reserva)  # Cambia el dato propio
        manana = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")  # Fecha de mañana por defecto
        self.ent_fecha = self._campo(formulario, 2, "Fecha (AAAA-MM-DD):", manana)  # Campo fecha
        self.ent_hora = self._campo(formulario, 3, "Hora (HH:MM):", "09:00")  # Campo hora
        self.ent_duracion = self._campo(formulario, 4, "Duración (horas):", "2")  # Campo duración
        self.var_dato_reserva = tk.StringVar(value="Dato del servicio:")  # Etiqueta que cambia según el servicio
        self.ent_dato_reserva = self._campo(formulario, 5, "", variable_etiqueta=self.var_dato_reserva)  # Campo
        botones = ttk.Frame(formulario)  # Fila de botones
        botones.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(10, 0))  # La ubica
        ttk.Button(botones, text="Cotizar", command=self._cotizar).pack(side="left", expand=True, fill="x")  # Botón
        ttk.Button(botones, text="Crear reserva", style="Accion.TButton",  # Botón para reservar
                   command=self._crear_reserva).pack(side="left", expand=True, fill="x", padx=(6, 0))  # Lo ubica
        acciones = self._formulario(izquierda, "Reserva seleccionada")  # Marco de acciones
        acciones.pack(fill="x", pady=(10, 0))  # Lo ubica debajo
        self.ent_descuento = self._campo(acciones, 0, "Descuento % (opcional):")  # Campo de descuento al cobrar
        for fila, (texto, comando) in enumerate([("Confirmar", self._confirmar),  # Botones de acciones
                                                  ("Cobrar y facturar", self._cobrar),  # Cobro
                                                  ("Cancelar reserva", self._cancelar),  # Cancelación
                                                  ("Ver factura", self._ver_factura)], start=1):  # Factura
            ttk.Button(acciones, text=texto, command=comando).grid(  # Crea cada botón
                row=fila, column=0, columnspan=2, sticky="ew", pady=2)  # Lo ubica en su fila
        ttk.Label(acciones, text="Cancelar con menos de 24 h genera\nuna multa del 20 % del valor.",  # Ayuda
                  foreground="#555555").grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))  # La ubica
        marco, self.tabla_reservas = self._tabla(pestana, [  # Tabla de reservas
            ("id", "ID", 55), ("cliente", "Cliente", 140), ("servicio", "Servicio", 140),  # Columnas 1 a 3
            ("inicio", "Inicio", 120), ("horas", "Horas", 50), ("estado", "Estado", 95),  # Columnas 4 a 6
            ("total", "Total", 110), ("multa", "Multa", 90)])  # Columnas 7 y 8
        marco.pack(side="left", fill="both", expand=True)  # Ubica la tabla

    # --- Pestaña Reportes ---
    def _crear_pestana_reportes(self):  # Reporte de ingresos y estados
        pestana = ttk.Frame(self.pestanas, padding=10)  # Contenido de la pestaña
        self.pestanas.add(pestana, text="Reportes")  # Agrega la pestaña
        ttk.Button(pestana, text="Actualizar reporte", command=self._refrescar_reporte).pack(anchor="w")  # Botón
        self.txt_reporte = tk.Text(pestana, height=20, font=("Consolas", 11), state="disabled")  # Área de texto
        self.txt_reporte.pack(fill="both", expand=True, pady=(8, 0))  # La ubica

    # --- Pestaña Registro ---
    def _crear_pestana_registro(self):  # Log de eventos en tiempo real
        pestana = ttk.Frame(self.pestanas, padding=10)  # Contenido de la pestaña
        self.pestanas.add(pestana, text="Registro (log)")  # Agrega la pestaña
        botones = ttk.Frame(pestana)  # Fila de botones
        botones.pack(fill="x")  # La ubica arriba
        ttk.Button(botones, text="Ver archivo de log completo", command=self._cargar_archivo_log).pack(side="left")  # Botón para leer el archivo
        ttk.Button(botones, text="Limpiar vista", command=self._limpiar_registro).pack(side="left", padx=6)  # Botón
        marco = ttk.Frame(pestana)  # Marco del texto y la barra
        marco.pack(fill="both", expand=True, pady=(8, 0))  # Lo ubica
        self.txt_registro = tk.Text(marco, font=("Consolas", 9), state="disabled", wrap="word")  # Área de texto
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.txt_registro.yview)  # Barra vertical
        self.txt_registro.configure(yscrollcommand=barra.set)  # Conecta el texto con la barra
        self.txt_registro.pack(side="left", fill="both", expand=True)  # Ubica el texto
        barra.pack(side="right", fill="y")  # Ubica la barra

    # =========================================================================
    # Utilidades
    # =========================================================================
    def _ejecutar(self, accion, exito=None):  # Ejecuta una acción mostrando cualquier error en pantalla
        try:  # Intenta hacer la acción
            resultado = accion()  # Ejecuta la función recibida
        except fj.ErrorSoftwareFJ as error:  # Error del negocio (ya registrado en el log por el núcleo)
            messagebox.showerror("Operación rechazada", fj.texto_error(error))  # Lo muestra con su causa
            self.var_estado.set(f"Error: {error}")  # Lo deja en la barra de estado
            return None  # Indica que no se pudo
        except Exception as error:  # Error inesperado: no debe cerrar la ventana
            fj.registrar_log("CRITICAL", f"Error inesperado en la interfaz: {error!r}")  # Lo registra
            messagebox.showerror("Error inesperado", f"Ocurrió un error inesperado:\n{error!r}")  # Lo muestra
            return None  # Indica que no se pudo
        else:  # Si salió bien
            if exito:  # Si hay un mensaje de éxito
                self.var_estado.set(exito(resultado) if callable(exito) else exito)  # Lo muestra en la barra
            return resultado  # Devuelve el resultado
        finally:  # Siempre, haya error o no
            self._refrescar_todo()  # Actualiza tablas y listas

    @staticmethod  # No necesita la ventana para funcionar
    def _texto_obligatorio(entrada, campo):  # Lee una caja de texto y exige que tenga algo
        texto = entrada.get().strip()  # Texto sin espacios a los lados
        if not texto:  # Si está vacía
            raise fj.ParametroFaltanteError(f"El campo '{campo}' es obligatorio.")  # Error de dato faltante
        return texto  # Devuelve el texto

    @staticmethod  # No necesita la ventana para funcionar
    def _a_numero(texto, campo, tipo=float):  # Convierte texto a número con un error claro
        try:  # Intenta convertir
            return tipo(texto.replace(",", ".") if tipo is float else texto)  # Acepta coma decimal en los float
        except ValueError as error:  # Si el texto no es un número
            raise fj.DatosInvalidosError(f"El campo '{campo}' debe ser un número; se escribió '{texto}'.") from error  # Error encadenado al ValueError

    def _seleccion(self, tabla, que):  # Devuelve el ID de la fila seleccionada en una tabla
        seleccion = tabla.selection()  # Filas seleccionadas
        if not seleccion:  # Si no hay ninguna
            raise fj.ParametroFaltanteError(f"Seleccione primero {que} en la tabla.")  # Error de dato faltante
        return seleccion[0]  # El ID de la fila es el ID de la entidad

    @staticmethod  # No necesita la ventana para funcionar
    def _limpiar(*entradas):  # Borra varias cajas de texto
        for entrada in entradas:  # Recorre las cajas
            entrada.delete(0, "end")  # Borra el contenido

    def _escribir(self, widget, texto, reemplazar=False):  # Escribe en un área de texto de solo lectura
        widget.configure(state="normal")  # La habilita para escribir
        if reemplazar:  # Si se debe reemplazar el contenido
            widget.delete("1.0", "end")  # Borra todo
        widget.insert("end", texto)  # Escribe el texto al final
        widget.see("end")  # Desplaza hasta el final
        widget.configure(state="disabled")  # La vuelve a bloquear

    def _recibir_log(self, linea):  # Recibe cada evento del núcleo (patrón observador)
        self._escribir(self.txt_registro, linea + "\n")  # Lo agrega a la pestaña de registro

    # =========================================================================
    # Acciones de clientes y servicios
    # =========================================================================
    def _registrar_cliente(self):  # Botón "Registrar cliente"
        def accion():  # Acción que se ejecuta con control de errores
            cliente = self.sistema.registrar_cliente(  # Registra con los datos del formulario
                self.ent_nombre.get(), self.ent_documento.get(),  # Nombre y documento
                self.ent_correo.get(), self.ent_telefono.get())  # Correo y teléfono
            self._limpiar(self.ent_nombre, self.ent_documento, self.ent_correo, self.ent_telefono)  # Limpia
            return cliente  # Devuelve el cliente
        self._ejecutar(accion, lambda c: f"Cliente registrado: {c}")  # Ejecuta y muestra el resultado

    def _cambiar_tipo_servicio(self, _evento=None):  # Cambia la etiqueta del dato propio del servicio
        clase = fj.TIPOS_SERVICIO[self.cmb_tipo.get()]  # Clase del tipo elegido
        self.var_dato_servicio.set(clase.CAMPO_CREACION[1] + ":")  # Etiqueta según la clase (polimorfismo)

    def _crear_servicio(self):  # Botón "Crear servicio"
        def accion():  # Acción con control de errores
            clase = fj.TIPOS_SERVICIO[self.cmb_tipo.get()]  # Clase elegida
            nombre = self._texto_obligatorio(self.ent_nombre_servicio, "Nombre")  # Nombre obligatorio
            tarifa = self._a_numero(self._texto_obligatorio(self.ent_tarifa, "Tarifa"), "Tarifa")  # Tarifa numérica
            parametro, etiqueta, tipo = clase.CAMPO_CREACION  # Dato propio que pide la clase
            texto = self._texto_obligatorio(self.ent_dato_servicio, etiqueta)  # Valor escrito
            valor = self._a_numero(texto, etiqueta, int) if tipo is int else texto  # Lo convierte si es número
            servicio = self.sistema.agregar_servicio(clase, nombre, tarifa, **{parametro: valor})  # Lo crea
            self._limpiar(self.ent_nombre_servicio, self.ent_tarifa, self.ent_dato_servicio)  # Limpia
            return servicio  # Devuelve el servicio
        self._ejecutar(accion, lambda s: f"Servicio creado: {s}")  # Ejecuta y muestra el resultado

    def _alternar_servicio(self):  # Botón "Activar / desactivar"
        def accion():  # Acción con control de errores
            servicio = self.sistema.buscar_servicio(self._seleccion(self.tabla_servicios, "un servicio"))  # Busca
            servicio.cambiar_disponibilidad(not servicio.disponible)  # Invierte el estado
            return servicio  # Devuelve el servicio
        self._ejecutar(accion, lambda s: f"Servicio {s.id}: {'activo' if s.disponible else 'inactivo'}.")  # Ejecuta y muestra el nuevo estado

    # =========================================================================
    # Acciones de reservas
    # =========================================================================
    def _cambiar_servicio_reserva(self, _evento=None):  # Cambia la etiqueta según el servicio elegido
        try:  # Puede no haber servicio elegido
            servicio = self._servicio_elegido()  # Servicio de la lista
        except fj.ErrorSoftwareFJ:  # Si no hay ninguno
            self.var_dato_reserva.set("Dato del servicio:")  # Etiqueta genérica
            return  # No hace nada más
        self.var_dato_reserva.set(servicio.CAMPO_RESERVA[1] + ":")  # Etiqueta propia del servicio

    def _cliente_elegido(self):  # Cliente seleccionado en la lista desplegable
        valor = self.cmb_cliente.get()  # Texto elegido, por ejemplo "1032456789 - Ana María Gómez"
        if not valor:  # Si no hay ninguno
            raise fj.ParametroFaltanteError("Seleccione un cliente.")  # Error de dato faltante
        return self.sistema.buscar_cliente(valor.split(" - ")[0])  # Lo busca por documento

    def _servicio_elegido(self):  # Servicio seleccionado en la lista desplegable
        valor = self.cmb_servicio.get()  # Texto elegido, por ejemplo "S-001 - Sala Innovación (Sala)"
        if not valor:  # Si no hay ninguno
            raise fj.ParametroFaltanteError("Seleccione un servicio.")  # Error de dato faltante
        return self.sistema.buscar_servicio(valor.split(" - ")[0])  # Lo busca por ID

    def _datos_reserva(self):  # Lee y convierte el formulario de reserva
        servicio = self._servicio_elegido()  # Servicio elegido
        fecha = self._texto_obligatorio(self.ent_fecha, "Fecha")  # Fecha escrita
        hora = self._texto_obligatorio(self.ent_hora, "Hora")  # Hora escrita
        try:  # Intenta interpretar la fecha y la hora
            inicio = datetime.strptime(f"{fecha} {hora}", "%Y-%m-%d %H:%M")  # Convierte a datetime
        except ValueError as error:  # Si el formato no es correcto
            raise fj.DatosInvalidosError("Fecha u hora inválida. Use AAAA-MM-DD y HH:MM.") from error  # Encadena
        duracion = self._a_numero(self._texto_obligatorio(self.ent_duracion, "Duración"), "Duración")  # Horas
        duracion = int(duracion) if duracion == int(duracion) else duracion  # 3.0 se guarda como 3
        parametro, etiqueta, tipo = servicio.CAMPO_RESERVA  # Dato propio que pide el servicio
        texto = self.ent_dato_reserva.get().strip().lower()  # Valor escrito (puede ir vacío)
        extra = {}  # Datos propios de la reserva
        if texto:  # Si se escribió algo
            extra[parametro] = self._a_numero(texto, etiqueta, int) if tipo is int else texto  # Lo convierte
        return servicio, inicio, duracion, extra  # Devuelve los datos listos

    def _cotizar(self):  # Botón "Cotizar": precio con IVA sin crear la reserva
        def accion():  # Acción con control de errores
            servicio, inicio, duracion, extra = self._datos_reserva()  # Lee el formulario
            fin = inicio + timedelta(hours=duracion)  # Hora de finalización
            precio = servicio.cotizar((inicio, fin), **extra)  # Usa la versión de cotizar() para intervalos
            messagebox.showinfo("Cotización", f"{servicio.nombre}\n{inicio:%Y-%m-%d %H:%M} a {fin:%H:%M}\n"  # Muestra
                                              f"Precio con IVA: ${precio:,.2f}")  # El precio
            return precio  # Devuelve el precio
        self._ejecutar(accion, lambda p: f"Cotización: ${p:,.2f} con IVA.")  # Ejecuta

    def _crear_reserva(self):  # Botón "Crear reserva"
        def accion():  # Acción con control de errores
            cliente = self._cliente_elegido()  # Cliente elegido
            servicio, inicio, duracion, extra = self._datos_reserva()  # Datos del formulario
            return self.sistema.crear_reserva(cliente, servicio, inicio, duracion, **extra)  # Crea la reserva
        self._ejecutar(accion, lambda r: f"Reserva creada: {r}")  # Ejecuta y muestra el resultado

    def _reserva_seleccionada(self):  # ID de la reserva elegida en la tabla
        return self._seleccion(self.tabla_reservas, "una reserva")  # Usa la utilidad común

    def _confirmar(self):  # Botón "Confirmar"
        self._ejecutar(lambda: self.sistema.confirmar_reserva(self._reserva_seleccionada()),  # Confirma
                       "Reserva confirmada.")  # Mensaje de éxito

    def _cobrar(self):  # Botón "Cobrar y facturar"
        def accion():  # Acción con control de errores
            identificador = self._reserva_seleccionada()  # Reserva elegida
            texto = self.ent_descuento.get().strip()  # Descuento escrito (opcional)
            descuento = self._a_numero(texto, "Descuento") / 100 if texto else None  # Pasa de % a decimal
            self.sistema.procesar_reserva(identificador, descuento=descuento)  # Cobra la reserva
            self._limpiar(self.ent_descuento)  # Limpia el descuento
            reserva = self.sistema.buscar_reserva(identificador)  # Reserva cobrada
            self._mostrar_factura(reserva)  # Abre la factura
            return reserva  # Devuelve la reserva
        self._ejecutar(accion, lambda r: f"Reserva {r.id} cobrada: ${r.total:,.2f}")  # Ejecuta

    def _cancelar(self):  # Botón "Cancelar reserva"
        def accion():  # Acción con control de errores
            identificador = self._reserva_seleccionada()  # Reserva elegida
            if not messagebox.askyesno("Cancelar reserva", f"¿Cancelar la reserva {identificador}?\n"  # Pregunta
                                                           "Si faltan menos de 24 h se cobra una multa del 20 %."):  # Si la respuesta es No...
                return None  # El usuario decidió no cancelar
            multa = self.sistema.cancelar_reserva(identificador)  # Cancela
            messagebox.showinfo("Reserva cancelada", f"Reserva {identificador} cancelada.\n"  # Informa
                                                     f"Multa: ${multa:,.2f}")  # El valor de la multa
            return multa  # Devuelve la multa
        self._ejecutar(accion, lambda m: "Cancelación abortada." if m is None else f"Multa: ${m:,.2f}")  # Ejecuta

    def _ver_factura(self):  # Botón "Ver factura"
        self._ejecutar(lambda: self._mostrar_factura(  # Muestra la factura de la reserva elegida
            self.sistema.buscar_reserva(self._reserva_seleccionada())))  # Busca la reserva

    def _mostrar_factura(self, reserva):  # Abre una ventana con la factura
        texto = reserva.generar_factura()  # Puede lanzar OperacionNoPermitidaError si no está cobrada
        ventana = tk.Toplevel(self)  # Ventana secundaria
        ventana.title(f"Factura - {reserva.id}")  # Título
        caja = tk.Text(ventana, width=50, height=15, font=("Consolas", 10))  # Área de texto
        caja.pack(padx=10, pady=10)  # La ubica
        caja.insert("end", texto)  # Escribe la factura
        caja.configure(state="disabled")  # Solo lectura
        ttk.Button(ventana, text="Cerrar", command=ventana.destroy).pack(pady=(0, 10))  # Botón para cerrar
        return texto  # Devuelve el texto

    # =========================================================================
    # Acciones generales
    # =========================================================================
    def _cargar_simulacion(self):  # Botón "Cargar simulación"
        if self.sistema.clientes or self.sistema.servicios:  # Si ya hay datos
            if not messagebox.askyesno("Cargar simulación", "Se borrarán los datos actuales. ¿Continuar?"):  # Pregunta antes de borrar
                return  # El usuario no quiso borrar
        self._nuevo_sistema()  # Empieza con un sistema vacío
        self._escribir(self.txt_registro, "\n===== Resultado de la simulación =====\n")  # Encabezado
        self._ejecutar(lambda: fj.ejecutar_simulacion(  # Ejecuta las 27 operaciones
            self.sistema, salida=lambda t: self._escribir(self.txt_registro, t + "\n")),  # Muestra cada resultado
            "Simulación cargada: revise las pestañas y el registro.")  # Mensaje de éxito
        self.pestanas.select(2)  # Muestra la pestaña de reservas

    def _reiniciar(self):  # Botón "Reiniciar sistema"
        if messagebox.askyesno("Reiniciar", "¿Borrar todos los clientes, servicios y reservas?"):  # Pregunta
            self._nuevo_sistema()  # Crea un sistema vacío
            self._refrescar_todo()  # Actualiza la pantalla
            self.var_estado.set("Sistema reiniciado.")  # Mensaje

    def _nuevo_sistema(self):  # Reemplaza el sistema por uno vacío
        fj.EntidadSistema.reiniciar_contadores()  # Los IDs vuelven a empezar en 001
        self.sistema = fj.SistemaSoftwareFJ()  # Nuevo sistema sin datos
        fj.registrar_log("INFO", "Sistema reiniciado desde la interfaz.")  # Registra el evento

    def _cargar_archivo_log(self):  # Botón "Ver archivo de log completo"
        try:  # Intenta leer el archivo
            with open(fj.ARCHIVO_LOG, encoding="utf-8") as archivo:  # Abre el log (se cierra solo)
                contenido = archivo.read()  # Lee todo el contenido
        except FileNotFoundError:  # Si todavía no existe
            contenido = "Todavía no hay eventos registrados.\n"  # Mensaje alternativo
        except OSError as error:  # Otro problema de lectura
            contenido = f"No se pudo leer el log: {error}\n"  # Mensaje del error
        self._escribir(self.txt_registro, contenido, reemplazar=True)  # Muestra el contenido

    def _limpiar_registro(self):  # Botón "Limpiar vista"
        self._escribir(self.txt_registro, "", reemplazar=True)  # Borra la vista (el archivo no se toca)

    def _cerrar(self):  # Al cerrar la ventana
        if self._recibir_log in fj.OYENTES_LOG:  # Si sigue suscrita al log
            fj.OYENTES_LOG.remove(self._recibir_log)  # Se retira
        fj.registrar_log("INFO", "Interfaz gráfica cerrada.")  # Registra el cierre
        self.destroy()  # Cierra la ventana

    # =========================================================================
    # Actualización de tablas y listas
    # =========================================================================
    @staticmethod  # No necesita la ventana para funcionar
    def _llenar(tabla, filas):  # Reemplaza el contenido de una tabla conservando la selección
        seleccion = tabla.selection()  # Fila seleccionada antes de actualizar
        tabla.delete(*tabla.get_children())  # Borra todas las filas
        for identificador, valores in filas:  # Recorre las filas nuevas
            tabla.insert("", "end", iid=identificador, values=valores)  # Inserta cada fila
        if seleccion and tabla.exists(seleccion[0]):  # Si la fila seleccionada sigue existiendo
            tabla.selection_set(seleccion[0])  # La vuelve a seleccionar

    def _refrescar_todo(self):  # Actualiza toda la pantalla
        s = self.sistema  # Atajo para el sistema
        self._llenar(self.tabla_clientes, [(c.id, (c.id, c.nombre, c.documento, c.correo, c.telefono,  # Clientes
                                                   c.reservas_pagadas, "Sí" if c.es_frecuente else "No"))  # Pagadas y si es frecuente
                                           for c in s.clientes])  # Una fila por cliente
        self._llenar(self.tabla_servicios, [(v.id, (v.id, v.TIPO, v.nombre, f"${v.tarifa_hora:,.0f}",  # Servicios
                                                    v.detalle(), "Activo" if v.disponible else "Inactivo"))  # Detalle y estado
                                            for v in s.servicios])  # Una fila por servicio
        self._llenar(self.tabla_reservas, [(r.id, (r.id, r.cliente.nombre, r.servicio.nombre,  # Reservas
                                                   r.inicio.strftime(fj.FORMATO_FECHA), r.duracion, r.estado,  # Inicio, horas y estado
                                                   f"${r.total:,.2f}" if r.total is not None else "-",  # Total
                                                   f"${r.multa:,.2f}" if r.multa else "-"))  # Multa
                                           for r in s.reservas])  # Una fila por reserva
        self.cmb_cliente.configure(values=[f"{c.documento} - {c.nombre}" for c in s.clientes])  # Lista de clientes
        self.cmb_servicio.configure(values=[f"{v.id} - {v.nombre} ({v.TIPO})" for v in s.servicios])  # Servicios
        if self.cmb_cliente.get() not in self.cmb_cliente.cget("values"):  # Si el cliente elegido ya no existe
            self.cmb_cliente.set("")  # Limpia la selección
        if self.cmb_servicio.get() not in self.cmb_servicio.cget("values"):  # Si el servicio elegido ya no existe
            self.cmb_servicio.set("")  # Limpia la selección
        self._cambiar_servicio_reserva()  # Actualiza la etiqueta del dato propio
        self._refrescar_reporte()  # Actualiza el reporte

    def _refrescar_reporte(self):  # Botón "Actualizar reporte" (y actualización automática)
        self._escribir(self.txt_reporte, self.sistema.texto_reporte(), reemplazar=True)  # Muestra el reporte


def main():  # Punto de entrada de la interfaz
    aplicacion = AplicacionSoftwareFJ()  # Crea la ventana
    aplicacion.mainloop()  # Queda esperando las acciones del usuario


if __name__ == "__main__":  # Solo si el archivo se ejecuta directamente
    main()  # Abre la ventana
