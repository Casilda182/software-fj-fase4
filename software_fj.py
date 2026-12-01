# -*- coding: utf-8 -*-
# =============================================================================
# Sistema Integral de Gestión de Clientes, Servicios y Reservas - Software FJ
# Curso: Programación (213023) - UNAD - Fase 4: Componente práctico
# Archivo: software_fj.py (núcleo del sistema y simulación en consola)
# Descripción: aplicación orientada a objetos, sin base de datos, que gestiona
# clientes, servicios y reservas con agenda por fecha y hora, control de choques
# de horario, multas por cancelación, facturas, clientes frecuentes y reportes.
# Usa manejo avanzado de excepciones y registra todos los eventos en un log.
# Ejecución: python software_fj.py  (la ventana gráfica está en interfaz_software_fj.py)
# =============================================================================

from abc import ABC, abstractmethod  # Herramientas para crear clases y métodos abstractos
from datetime import datetime, timedelta  # Fechas, horas y duraciones de las reservas
from functools import singledispatchmethod  # Permite sobrecargar un método según el tipo del argumento
import re  # Expresiones regulares para validar correos y teléfonos

# -----------------------------------------------------------------------------
# Parámetros generales del negocio
# -----------------------------------------------------------------------------
ARCHIVO_LOG = "software_fj.log"  # Archivo donde se guardan los eventos y errores
IVA = 0.19  # Impuesto al valor agregado que se cobra en Colombia (19 %)
PORCENTAJE_MULTA = 0.20  # Multa del 20 % si se cancela con menos de 24 horas de anticipación
HORAS_SIN_MULTA = 24  # Horas mínimas de anticipación para cancelar sin multa
DESCUENTO_FRECUENTE = 0.10  # Descuento automático del 10 % para clientes frecuentes
RESERVAS_PARA_FRECUENTE = 3  # Reservas pagadas que necesita un cliente para ser frecuente
FORMATO_FECHA = "%Y-%m-%d %H:%M"  # Formato con el que se muestran las fechas y horas
OYENTES_LOG = []  # Funciones que reciben cada evento (la ventana gráfica se suscribe aquí)


# =============================================================================
# 1. REGISTRO DE EVENTOS (LOGS)
# =============================================================================

def registrar_log(nivel, mensaje):  # Escribe un evento en el archivo de logs y avisa a los oyentes
    """Guarda un evento o error con fecha, hora y nivel (INFO, WARNING, ERROR, DEBUG, CRITICAL)."""  # Documentación
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Fecha y hora actual en formato legible
    linea = f"[{fecha}] [{nivel}] {mensaje}"  # Línea completa que se va a guardar
    archivo = None  # Variable del archivo, se inicia en None para poder cerrarla en finally
    try:  # Intenta abrir y escribir en el archivo
        archivo = open(ARCHIVO_LOG, "a", encoding="utf-8")  # Abre en modo agregar para no borrar lo anterior
        archivo.write(linea + "\n")  # Escribe la línea y un salto de línea
    except OSError as error:  # Si el archivo no se puede abrir o escribir (permisos, disco lleno)
        print(f"No se pudo escribir en el log: {error}")  # Avisa en pantalla sin detener el programa
    finally:  # Se ejecuta siempre, haya error o no
        if archivo is not None:  # Si el archivo alcanzó a abrirse
            archivo.close()  # Lo cierra para liberar el recurso
    for oyente in list(OYENTES_LOG):  # Recorre las funciones suscritas (por ejemplo, la ventana gráfica)
        try:  # Un oyente con fallas no debe tumbar el sistema
            oyente(linea)  # Le entrega la línea del evento
        except Exception:  # Si el oyente falla por cualquier motivo
            OYENTES_LOG.remove(oyente)  # Se retira para que no vuelva a fallar


def texto_error(error):  # Arma el texto de un error incluyendo su causa original (encadenamiento)
    """Devuelve 'Tipo: mensaje | Causa: ...' para mostrar errores encadenados."""  # Documentación
    texto = f"{type(error).__name__}: {error}"  # Nombre de la excepción y su mensaje
    if error.__cause__ is not None:  # Si la excepción fue lanzada con "raise ... from ..."
        texto += f" | Causa: {type(error.__cause__).__name__}: {error.__cause__}"  # Agrega la causa original
    return texto  # Devuelve el texto completo


# =============================================================================
# 2. EXCEPCIONES PERSONALIZADAS
# =============================================================================

class ErrorSoftwareFJ(Exception):  # Excepción base de todo el sistema; hereda de Exception
    """Excepción general de la aplicación Software FJ."""  # Documentación de la clase


class DatosInvalidosError(ErrorSoftwareFJ):  # Un dato tiene formato o valor incorrecto
    """Se lanza cuando un dato no cumple las validaciones."""  # Documentación de la clase


class ParametroFaltanteError(ErrorSoftwareFJ):  # Falta un dato obligatorio
    """Se lanza cuando no se envía un parámetro obligatorio."""  # Documentación de la clase


class ServicioNoDisponibleError(ErrorSoftwareFJ):  # El servicio está inactivo o no alcanza el inventario
    """Se lanza cuando el servicio solicitado no se puede prestar."""  # Documentación de la clase


class ReservaInvalidaError(ErrorSoftwareFJ):  # La reserva no cumple las reglas del negocio
    """Se lanza cuando una reserva no se puede crear o procesar."""  # Documentación de la clase


class ConflictoHorarioError(ReservaInvalidaError):  # Caso particular de reserva inválida: choque de horario
    """Se lanza cuando el servicio ya está ocupado en el horario pedido."""  # Documentación de la clase


class OperacionNoPermitidaError(ErrorSoftwareFJ):  # La acción no es válida en el estado actual
    """Se lanza cuando se intenta una operación que el estado de la reserva no permite."""  # Documentación


class CalculoInconsistenteError(ErrorSoftwareFJ):  # Un cálculo produce un resultado ilógico
    """Se lanza cuando un cálculo de costos da un valor inconsistente."""  # Documentación de la clase


class EntidadNoEncontradaError(ErrorSoftwareFJ):  # Se busca algo que no existe en las listas
    """Se lanza cuando no existe el cliente, servicio o reserva buscado."""  # Documentación de la clase


# =============================================================================
# 3. CLASE ABSTRACTA GENERAL
# =============================================================================

class EntidadSistema(ABC):  # Clase abstracta: representa cualquier entidad del sistema
    """Toda entidad tiene un identificador propio (C-001, S-001, R-001) y sabe describirse."""  # Documentación

    PREFIJO = "E"  # Prefijo del identificador; cada clase hija define el suyo
    _contadores = {}  # Diccionario compartido con el último número usado por cada prefijo

    def __init__(self):  # Constructor: se llama al final de cada clase hija, cuando los datos ya son válidos
        numero = EntidadSistema._contadores.get(self.PREFIJO, 0) + 1  # Siguiente número para este prefijo
        EntidadSistema._contadores[self.PREFIJO] = numero  # Guarda el número usado
        self._id = f"{self.PREFIJO}-{numero:03d}"  # Arma el identificador, por ejemplo C-001
        self._fecha_creacion = datetime.now()  # Momento en que se creó la entidad

    @classmethod  # Método de clase: actúa sobre la clase, no sobre un objeto
    def reiniciar_contadores(cls):  # Pone en cero los identificadores (útil en pruebas y en la interfaz)
        EntidadSistema._contadores.clear()  # Vacía el diccionario de contadores

    @property  # Propiedad de solo lectura
    def id(self):  # Permite consultar el identificador
        return self._id  # Devuelve el identificador

    @abstractmethod  # Obliga a las clases hijas a implementarlo
    def describir(self):  # Cada entidad debe saber describirse
        """Devuelve una descripción en texto de la entidad."""  # Documentación del método

    def __str__(self):  # Define cómo se ve la entidad al imprimirla
        return self.describir()  # Usa la descripción propia de cada clase hija (polimorfismo)


# =============================================================================
# 4. CLASE CLIENTE (ENCAPSULACIÓN Y VALIDACIONES)
# =============================================================================

class Cliente(EntidadSistema):  # El cliente hereda de la entidad general
    """Cliente de Software FJ con sus datos personales protegidos."""  # Documentación de la clase

    PREFIJO = "C"  # Los clientes se identifican como C-001, C-002...

    def __init__(self, nombre, documento, correo, telefono):  # Constructor con los datos del cliente
        self.nombre = nombre  # Asigna el nombre mediante el setter, que lo valida
        self.documento = documento  # Asigna el documento mediante el setter, que lo valida
        self.correo = correo  # Asigna el correo mediante el setter, que lo valida
        self.telefono = telefono  # Asigna el teléfono mediante el setter, que lo valida
        self.__reservas_pagadas = 0  # Contador privado de reservas procesadas (pagadas)
        super().__init__()  # Solo si todo es válido se asigna el identificador

    # --- Nombre ---
    @property  # Getter del nombre
    def nombre(self):  # Permite leer el nombre
        return self.__nombre  # Atributo privado (doble guion bajo = encapsulado)

    @nombre.setter  # Setter del nombre
    def nombre(self, valor):  # Valida y guarda el nombre
        if valor is None or str(valor).strip() == "":  # Revisa que no esté vacío
            raise ParametroFaltanteError("El nombre del cliente es obligatorio.")  # Error si falta
        if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü ]{3,60}", str(valor).strip()):  # Solo letras y espacios (3 a 60)
            raise DatosInvalidosError(f"Nombre inválido: '{valor}'. Solo se permiten letras.")  # Error de formato
        self.__nombre = " ".join(str(valor).split()).title()  # Quita espacios dobles y pone mayúscula inicial

    # --- Documento ---
    @property  # Getter del documento
    def documento(self):  # Permite leer el documento
        return self.__documento  # Devuelve el documento privado

    @documento.setter  # Setter del documento
    def documento(self, valor):  # Valida y guarda el documento
        if valor is None or str(valor).strip() == "":  # Revisa que no esté vacío
            raise ParametroFaltanteError("El documento del cliente es obligatorio.")  # Error si falta
        if not str(valor).strip().isdigit() or not 6 <= len(str(valor).strip()) <= 10:  # Solo números, 6 a 10 dígitos
            raise DatosInvalidosError(f"Documento inválido: '{valor}'. Debe tener entre 6 y 10 dígitos.")  # Error
        self.__documento = str(valor).strip()  # Guarda el documento como texto

    # --- Correo ---
    @property  # Getter del correo
    def correo(self):  # Permite leer el correo
        return self.__correo  # Devuelve el correo privado

    @correo.setter  # Setter del correo
    def correo(self, valor):  # Valida y guarda el correo
        if valor is None or str(valor).strip() == "":  # Revisa que no esté vacío
            raise ParametroFaltanteError("El correo del cliente es obligatorio.")  # Error si falta
        if not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", str(valor).strip()):  # Formato usuario@dominio.ext
            raise DatosInvalidosError(f"Correo inválido: '{valor}'.")  # Error de formato
        self.__correo = str(valor).strip().lower()  # Guarda el correo en minúsculas

    # --- Teléfono ---
    @property  # Getter del teléfono
    def telefono(self):  # Permite leer el teléfono
        return self.__telefono  # Devuelve el teléfono privado

    @telefono.setter  # Setter del teléfono
    def telefono(self, valor):  # Valida y guarda el teléfono
        if valor is None or str(valor).strip() == "":  # Revisa que no esté vacío
            raise ParametroFaltanteError("El teléfono del cliente es obligatorio.")  # Error si falta
        if not re.fullmatch(r"3\d{9}", str(valor).strip()):  # Celular colombiano: 10 dígitos que empiezan por 3
            raise DatosInvalidosError(f"Teléfono inválido: '{valor}'. Debe ser un celular de 10 dígitos.")  # Error
        self.__telefono = str(valor).strip()  # Guarda el teléfono

    # --- Historial y beneficio de cliente frecuente ---
    @property  # Propiedad de solo lectura
    def reservas_pagadas(self):  # Cuántas reservas ha pagado el cliente
        return self.__reservas_pagadas  # Devuelve el contador privado

    @property  # Propiedad calculada
    def es_frecuente(self):  # Indica si el cliente ya tiene el beneficio de descuento
        return self.__reservas_pagadas >= RESERVAS_PARA_FRECUENTE  # True desde la tercera reserva pagada

    def registrar_pago(self):  # Suma una reserva pagada al historial (solo lo llama Reserva)
        self.__reservas_pagadas += 1  # Aumenta el contador privado

    def describir(self):  # Implementa el método abstracto de la entidad
        etiqueta = " [frecuente]" if self.es_frecuente else ""  # Marca a los clientes frecuentes
        return f"{self.id} {self.nombre} (Doc. {self.documento}, {self.correo}){etiqueta}"  # Texto del cliente


# =============================================================================
# 5. CLASE ABSTRACTA SERVICIO Y SERVICIOS ESPECIALIZADOS (HERENCIA Y POLIMORFISMO)
# =============================================================================

class Servicio(EntidadSistema):  # Clase abstracta para todos los servicios
    """Servicio general que ofrece Software FJ."""  # Documentación de la clase

    PREFIJO = "S"  # Los servicios se identifican como S-001, S-002...
    TIPO = "Servicio"  # Nombre del tipo de servicio; cada hija pone el suyo
    DURACION_MIN = 1  # Duración mínima en horas (las hijas pueden cambiarla)
    DURACION_MAX = 8  # Duración máxima en horas (las hijas pueden cambiarla)
    CAMPO_CREACION = ("dato", "Dato", str)  # Dato propio para crear el servicio: (parámetro, etiqueta, tipo)
    CAMPO_RESERVA = ("dato", "Dato", str)  # Dato propio que pide la reserva: (parámetro, etiqueta, tipo)

    def __init__(self, nombre, tarifa_hora, disponible=True):  # Constructor común de los servicios
        if nombre is None or str(nombre).strip() == "":  # Revisa que el servicio tenga nombre
            raise ParametroFaltanteError("El servicio necesita un nombre.")  # Error si falta
        if isinstance(tarifa_hora, bool) or not isinstance(tarifa_hora, (int, float)):  # La tarifa debe ser número
            raise DatosInvalidosError(f"La tarifa de '{nombre}' debe ser un número.")  # Error de tipo
        if tarifa_hora <= 0:  # La tarifa debe ser positiva
            raise DatosInvalidosError(f"Tarifa inválida para '{nombre}': {tarifa_hora}. Debe ser mayor que cero.")  # Error de valor
        self._nombre = str(nombre).strip()  # Guarda el nombre (atributo protegido)
        self._tarifa_hora = float(tarifa_hora)  # Guarda la tarifa por hora como decimal
        self._disponible = bool(disponible)  # Guarda si el servicio está activo
        # Nota: super().__init__() se llama al final de cada clase hija, cuando sus datos ya son válidos

    @property  # Propiedad de solo lectura
    def nombre(self):  # Permite leer el nombre
        return self._nombre  # Devuelve el nombre

    @property  # Propiedad de solo lectura
    def tarifa_hora(self):  # Permite leer la tarifa
        return self._tarifa_hora  # Devuelve la tarifa por hora

    @property  # Propiedad de solo lectura
    def disponible(self):  # Indica si el servicio está activo
        return self._disponible  # Devuelve True o False

    def cambiar_disponibilidad(self, estado):  # Activa o desactiva el servicio
        self._disponible = bool(estado)  # Guarda el nuevo estado
        texto = "activado" if self._disponible else "desactivado"  # Texto para el log
        registrar_log("INFO", f"Servicio {self.id} '{self.nombre}' {texto}.")  # Registra el cambio

    def capacidad_simultanea(self):  # Cuántas reservas a la vez admite el servicio en un mismo horario
        return 1  # Por defecto, una sola (una sala o un asesor no se pueden repartir)

    def unidades_requeridas(self, **parametros):  # Cuántas unidades ocupa una reserva
        return 1  # Por defecto, una

    @abstractmethod  # Cada servicio valida sus propios parámetros
    def validar_parametros(self, duracion, **parametros):  # Método abstracto de validación
        """Valida la duración y los datos propios del servicio."""  # Documentación

    @abstractmethod  # Cada servicio calcula su costo base a su manera
    def costo_base(self, duracion, **parametros):  # Método abstracto de costo
        """Costo antes de descuentos e impuestos."""  # Documentación

    def detalle(self):  # Dato propio del servicio para mostrar en tablas (las hijas lo sobrescriben)
        return ""  # Por defecto no hay detalle

    def calcular_costo(self, duracion, impuesto=None, descuento=None, **parametros):  # Método "sobrecargado"
        """
        Sobrecarga por parámetros opcionales (Python no admite varias firmas con el mismo nombre):
          calcular_costo(duracion)                      -> costo base
          calcular_costo(duracion, impuesto=0.19)       -> costo con impuesto
          calcular_costo(duracion, descuento=0.10)      -> costo con descuento
          calcular_costo(duracion, impuesto, descuento) -> costo con ambos
        """  # Documentación de las variantes
        self.validar_parametros(duracion, **parametros)  # Valida según el tipo de servicio (polimorfismo)
        total = self.costo_base(duracion, **parametros)  # Costo base propio de cada servicio
        if descuento is not None:  # Si se pidió un descuento
            if isinstance(descuento, bool) or not isinstance(descuento, (int, float)) or not 0 <= descuento < 1:  # Descuento no numérico o fuera de 0-99 %
                raise CalculoInconsistenteError(f"Descuento fuera de rango: {descuento}. Debe estar entre 0 y 0.99.")  # Error de cálculo
            total *= (1 - descuento)  # Aplica el descuento
        if impuesto is not None:  # Si se pidió aplicar impuesto
            if isinstance(impuesto, bool) or not isinstance(impuesto, (int, float)) or not 0 <= impuesto <= 1:  # Impuesto no numérico o fuera de 0-100 %
                raise CalculoInconsistenteError(f"Impuesto fuera de rango: {impuesto}. Debe estar entre 0 y 1.")  # Error de cálculo
            total *= (1 + impuesto)  # Aplica el impuesto
        if total <= 0:  # Un costo de cero o negativo no tiene sentido
            raise CalculoInconsistenteError(f"Costo calculado inválido: {total}.")  # Error de cálculo
        return round(total, 2)  # Total redondeado a dos decimales

    # --- Sobrecarga por tipo de argumento: cotizar() se comporta distinto según lo que reciba ---
    @singledispatchmethod  # Versión general: se usa cuando el tipo no tiene una versión registrada
    def cotizar(self, duracion, **parametros):  # Cotiza el precio final con IVA
        raise DatosInvalidosError(f"No se puede cotizar con un dato de tipo {type(duracion).__name__}.")  # Error

    @cotizar.register(int)  # Versión para un número entero de horas
    @cotizar.register(float)  # Versión para un número decimal de horas
    def _cotizar_horas(self, duracion, **parametros):  # Recibe la duración en horas
        return self.calcular_costo(duracion, impuesto=IVA, **parametros)  # Precio con IVA

    @cotizar.register(timedelta)  # Versión para una duración de tipo timedelta
    def _cotizar_timedelta(self, duracion, **parametros):  # Recibe un objeto timedelta
        horas = duracion.total_seconds() / 3600  # Convierte la duración a horas
        return self.calcular_costo(horas, impuesto=IVA, **parametros)  # Precio con IVA

    @cotizar.register(tuple)  # Versión para un intervalo (inicio, fin)
    def _cotizar_intervalo(self, intervalo, **parametros):  # Recibe dos fechas
        if len(intervalo) != 2 or not all(isinstance(f, datetime) for f in intervalo):  # Deben ser dos datetime
            raise DatosInvalidosError("El intervalo debe ser (inicio, fin) con dos fechas.")  # Error de formato
        inicio, fin = intervalo  # Separa las dos fechas
        if fin <= inicio:  # La fecha final debe ser posterior a la inicial
            raise DatosInvalidosError("La fecha final debe ser posterior a la inicial.")  # Error de lógica
        return self._cotizar_timedelta(fin - inicio, **parametros)  # Reutiliza la versión de timedelta

    def _validar_duracion(self, duracion):  # Validación común de la duración en horas
        if duracion is None:  # Revisa que exista
            raise ParametroFaltanteError("Debe indicar la duración del servicio.")  # Error si falta
        if isinstance(duracion, bool) or not isinstance(duracion, (int, float)):  # Debe ser numérica
            raise DatosInvalidosError(f"La duración debe ser un número de horas, no '{duracion}'.")  # Error de tipo
        if not self.DURACION_MIN <= duracion <= self.DURACION_MAX:  # Debe estar dentro del rango del servicio
            raise DatosInvalidosError(  # Lanza el error con el rango permitido
                f"Duración inválida para '{self.nombre}': {duracion} h "  # Primera parte del mensaje
                f"(permitido de {self.DURACION_MIN} a {self.DURACION_MAX} h).")  # Segunda parte del mensaje

    def describir(self):  # Descripción común de todos los servicios
        estado = "activo" if self.disponible else "inactivo"  # Texto del estado
        return f"{self.id} {self.TIPO} '{self.nombre}' - ${self.tarifa_hora:,.0f}/h - {self.detalle()} ({estado})"  # Texto del servicio


class ReservaSala(Servicio):  # Servicio especializado 1: reserva de salas
    """Reserva de salas de reuniones según su capacidad."""  # Documentación de la clase

    TIPO = "Sala"  # Nombre del tipo
    DURACION_MAX = 12  # Una sala se puede reservar hasta 12 horas
    CAMPO_CREACION = ("capacidad", "Capacidad (personas)", int)  # Dato para crear la sala
    CAMPO_RESERVA = ("asistentes", "Número de asistentes", int)  # Dato que pide la reserva

    def __init__(self, nombre, tarifa_hora, capacidad, disponible=True):  # Constructor con la capacidad
        super().__init__(nombre, tarifa_hora, disponible)  # Validaciones comunes de Servicio
        if isinstance(capacidad, bool) or not isinstance(capacidad, int) or capacidad <= 0:  # Entero positivo
            raise DatosInvalidosError(f"Capacidad inválida para la sala: {capacidad}.")  # Error de dato
        self._capacidad = capacidad  # Guarda la capacidad
        EntidadSistema.__init__(self)  # Asigna el identificador cuando todo es válido

    def validar_parametros(self, duracion, **parametros):  # Sobrescribe la validación
        self._validar_duracion(duracion)  # Valida la duración (1 a 12 h)
        asistentes = parametros.get("asistentes")  # Número de asistentes
        if asistentes is None:  # Revisa que se haya enviado
            raise ParametroFaltanteError("La reserva de sala necesita el número de asistentes.")  # Error si falta
        if isinstance(asistentes, bool) or not isinstance(asistentes, int) or asistentes <= 0:  # Entero positivo
            raise DatosInvalidosError(f"Número de asistentes inválido: {asistentes}.")  # Error de dato
        if asistentes > self._capacidad:  # Revisa que quepan en la sala
            raise DatosInvalidosError(  # Error si no caben
                f"La sala '{self.nombre}' tiene capacidad para {self._capacidad}, no para {asistentes}.")  # Mensaje

    def costo_base(self, duracion, **parametros):  # Sobrescribe el cálculo de costo
        recargo = 1.15 if duracion > 8 else 1.0  # Jornadas de más de 8 h tienen un recargo del 15 %
        return self.tarifa_hora * duracion * recargo  # Tarifa × horas × recargo

    def detalle(self):  # Sobrescribe el detalle
        return f"capacidad {self._capacidad} personas"  # Texto propio de la sala


class AlquilerEquipo(Servicio):  # Servicio especializado 2: alquiler de equipos
    """Alquiler de equipos (portátiles, proyectores, etc.) por unidades."""  # Documentación de la clase

    TIPO = "Alquiler de equipo"  # Nombre del tipo
    DURACION_MAX = 72  # Un equipo se puede alquilar hasta 72 horas
    CAMPO_CREACION = ("unidades_disponibles", "Unidades disponibles", int)  # Dato para crear el servicio
    CAMPO_RESERVA = ("cantidad", "Cantidad de equipos", int)  # Dato que pide la reserva
    SEGURO_POR_UNIDAD = 5000  # Valor fijo del seguro por cada equipo alquilado

    def __init__(self, nombre, tarifa_hora, unidades_disponibles, disponible=True):  # Constructor con inventario
        super().__init__(nombre, tarifa_hora, disponible)  # Validaciones comunes
        if isinstance(unidades_disponibles, bool) or not isinstance(unidades_disponibles, int):  # Debe ser entero
            raise DatosInvalidosError(f"Inventario inválido: {unidades_disponibles}.")  # Error de tipo
        if unidades_disponibles <= 0:  # Debe haber al menos un equipo
            raise DatosInvalidosError(f"El inventario debe ser mayor que cero: {unidades_disponibles}.")  # Error
        self._unidades = unidades_disponibles  # Guarda el inventario
        EntidadSistema.__init__(self)  # Asigna el identificador cuando todo es válido

    def capacidad_simultanea(self):  # Sobrescribe: varias reservas a la vez mientras haya equipos
        return self._unidades  # El límite es el inventario

    def unidades_requeridas(self, **parametros):  # Sobrescribe: cada reserva ocupa la cantidad pedida
        return parametros.get("cantidad", 1)  # Cantidad pedida (1 por defecto)

    def validar_parametros(self, duracion, **parametros):  # Sobrescribe la validación
        self._validar_duracion(duracion)  # Valida la duración (1 a 72 h)
        cantidad = parametros.get("cantidad", 1)  # Cantidad pedida
        if isinstance(cantidad, bool) or not isinstance(cantidad, int) or cantidad <= 0:  # Entero positivo
            raise DatosInvalidosError(f"Cantidad de equipos inválida: {cantidad}.")  # Error de dato
        if cantidad > self._unidades:  # Más de lo que existe en inventario
            raise ServicioNoDisponibleError(  # El servicio no puede atender el pedido
                f"Solo existen {self._unidades} unidades de '{self.nombre}', se pidieron {cantidad}.")  # Mensaje

    def costo_base(self, duracion, **parametros):  # Sobrescribe el cálculo de costo
        cantidad = parametros.get("cantidad", 1)  # Cantidad pedida
        return self.tarifa_hora * duracion * cantidad + self.SEGURO_POR_UNIDAD * cantidad  # Alquiler + seguro

    def detalle(self):  # Sobrescribe el detalle
        return f"{self._unidades} unidades"  # Texto propio del equipo


class AsesoriaEspecializada(Servicio):  # Servicio especializado 3: asesorías
    """Asesoría con un especialista; el nivel cambia el valor."""  # Documentación de la clase

    TIPO = "Asesoría"  # Nombre del tipo
    DURACION_MAX = 8  # Una asesoría dura hasta 8 horas
    CAMPO_CREACION = ("area", "Área de especialidad", str)  # Dato para crear la asesoría
    CAMPO_RESERVA = ("nivel", "Nivel (basico, intermedio o experto)", str)  # Dato que pide la reserva
    NIVELES = {"basico": 1.0, "intermedio": 1.3, "experto": 1.7}  # Multiplicador de costo por nivel

    def __init__(self, nombre, tarifa_hora, area, disponible=True):  # Constructor con el área
        super().__init__(nombre, tarifa_hora, disponible)  # Validaciones comunes
        if area is None or str(area).strip() == "":  # El área es obligatoria
            raise ParametroFaltanteError("La asesoría necesita un área de especialidad.")  # Error si falta
        self._area = str(area).strip()  # Guarda el área
        EntidadSistema.__init__(self)  # Asigna el identificador cuando todo es válido

    def validar_parametros(self, duracion, **parametros):  # Sobrescribe la validación
        self._validar_duracion(duracion)  # Valida la duración (1 a 8 h)
        nivel = parametros.get("nivel", "basico")  # Nivel pedido (básico por defecto)
        if nivel not in self.NIVELES:  # Revisa que el nivel exista
            raise DatosInvalidosError(f"Nivel de asesoría desconocido: '{nivel}'. Use basico, intermedio o experto.")  # Error de dato

    def costo_base(self, duracion, **parametros):  # Sobrescribe el cálculo de costo
        nivel = parametros.get("nivel", "basico")  # Nivel pedido
        return self.tarifa_hora * duracion * self.NIVELES[nivel]  # Tarifa × horas × multiplicador del nivel

    def detalle(self):  # Sobrescribe el detalle
        return f"área: {self._area}"  # Texto propio de la asesoría


# Catálogo de tipos de servicio: para agregar uno nuevo basta con crear la clase y registrarla aquí
TIPOS_SERVICIO = {clase.TIPO: clase for clase in (ReservaSala, AlquilerEquipo, AsesoriaEspecializada)}  # Tipo -> clase


# =============================================================================
# 6. CLASE RESERVA
# =============================================================================

class Reserva(EntidadSistema):  # La reserva une cliente, servicio, fecha, duración y estado
    """Reserva de un servicio hecha por un cliente para una fecha y hora."""  # Documentación de la clase

    PREFIJO = "R"  # Las reservas se identifican como R-001, R-002...
    PENDIENTE, CONFIRMADA, PROCESADA, CANCELADA = "PENDIENTE", "CONFIRMADA", "PROCESADA", "CANCELADA"  # Estados
    ESTADOS_ACTIVOS = (PENDIENTE, CONFIRMADA, PROCESADA)  # Estados que ocupan el horario del servicio

    def __init__(self, cliente, servicio, inicio, duracion, **parametros):  # Constructor de la reserva
        Reserva.validar_datos(cliente, servicio, inicio, duracion, **parametros)  # Valida todo antes de crearla
        self.cliente = cliente  # Cliente que reserva
        self.servicio = servicio  # Servicio reservado
        self.inicio = inicio  # Fecha y hora de inicio
        self.duracion = duracion  # Duración en horas
        self.parametros = dict(parametros)  # Copia de los datos propios (asistentes, cantidad, nivel)
        self.__estado = Reserva.PENDIENTE  # Toda reserva empieza pendiente (atributo privado)
        self.factura = None  # Desglose del cobro; se llena al procesar
        self.multa = 0.0  # Multa por cancelación tardía
        super().__init__()  # Asigna el identificador

    @staticmethod  # Método estático: no necesita un objeto para usarse
    def validar_datos(cliente, servicio, inicio, duracion, **parametros):  # Reglas para crear una reserva
        if not isinstance(cliente, Cliente):  # Debe ser un objeto Cliente
            raise ReservaInvalidaError("La reserva necesita un cliente registrado.")  # Error
        if not isinstance(servicio, Servicio):  # Debe ser un objeto Servicio
            raise ReservaInvalidaError("La reserva necesita un servicio válido.")  # Error
        if not servicio.disponible:  # El servicio debe estar activo
            raise ServicioNoDisponibleError(f"El servicio '{servicio.nombre}' no está disponible.")  # Error
        if not isinstance(inicio, datetime):  # La fecha debe ser un datetime
            raise DatosInvalidosError("La fecha de inicio no es válida.")  # Error de tipo
        try:  # Intenta validar los datos propios del servicio
            servicio.validar_parametros(duracion, **parametros)  # Validación polimórfica
        except (DatosInvalidosError, ParametroFaltanteError) as error:  # Si los datos no sirven
            raise ReservaInvalidaError("No se pudo crear la reserva por datos incorrectos.") from error  # Encadena

    @property  # Propiedad de solo lectura
    def estado(self):  # Estado actual de la reserva
        return self.__estado  # Devuelve el estado privado

    @property  # Propiedad calculada
    def fin(self):  # Fecha y hora en que termina la reserva
        return self.inicio + timedelta(hours=self.duracion)  # Inicio + duración

    @property  # Propiedad calculada
    def unidades(self):  # Unidades del servicio que ocupa esta reserva
        return self.servicio.unidades_requeridas(**self.parametros)  # Lo decide cada servicio (polimorfismo)

    @property  # Propiedad calculada
    def total(self):  # Valor total cobrado (None si no se ha procesado)
        return self.factura["total"] if self.factura else None  # Lo toma de la factura

    def se_cruza_con(self, inicio, fin):  # Indica si la reserva ocupa parte del intervalo dado
        return self.estado in Reserva.ESTADOS_ACTIVOS and self.inicio < fin and inicio < self.fin  # Hay traslape

    def confirmar(self):  # Confirma la reserva
        if self.__estado != Reserva.PENDIENTE:  # Solo se confirma una reserva pendiente
            raise OperacionNoPermitidaError(f"No se puede confirmar la reserva {self.id}: está {self.__estado}.")  # Error de estado
        self.__estado = Reserva.CONFIRMADA  # Cambia el estado
        registrar_log("INFO", f"Reserva {self.id} confirmada.")  # Registra el evento

    def procesar(self, descuento=None):  # Cobra la reserva y genera la factura
        if self.__estado != Reserva.CONFIRMADA:  # Solo se cobra una reserva confirmada
            raise OperacionNoPermitidaError(f"Solo se procesan reservas confirmadas ({self.id} está {self.__estado}).")  # Error de estado
        if descuento is None and self.cliente.es_frecuente:  # Si no hay descuento manual y el cliente es frecuente
            descuento = DESCUENTO_FRECUENTE  # Aplica el descuento automático
        try:  # Intenta calcular los valores
            subtotal = self.servicio.calcular_costo(self.duracion, **self.parametros)  # Costo base
            total = self.servicio.calcular_costo(  # Costo final con descuento e IVA
                self.duracion, impuesto=IVA, descuento=descuento, **self.parametros)  # Usa la versión completa
        except CalculoInconsistenteError as error:  # Si un cálculo no es válido
            raise ReservaInvalidaError(f"La reserva {self.id} no se pudo procesar.") from error  # Encadena el error
        else:  # Solo si los cálculos salieron bien
            valor_descuento = round(subtotal * (descuento or 0), 2)  # Valor descontado
            valor_iva = round((subtotal - valor_descuento) * IVA, 2)  # Valor del IVA
            if abs(subtotal - valor_descuento + valor_iva - total) > 0.05:  # Comprueba que las cuentas cuadren
                raise CalculoInconsistenteError(f"El desglose de la reserva {self.id} no coincide con el total.")  # Error de cálculo
            numero = EntidadSistema._contadores.get("F", 0) + 1  # Siguiente número de factura (se reinicia con los IDs)
            EntidadSistema._contadores["F"] = numero  # Guarda el número usado
            self.factura = {  # Guarda el desglose del cobro
                "numero": f"F-{numero:04d}",  # Número de factura
                "subtotal": subtotal,  # Valor antes de descuento e IVA
                "porcentaje_descuento": descuento or 0,  # Porcentaje de descuento aplicado
                "descuento": valor_descuento,  # Valor descontado
                "iva": valor_iva,  # Valor del IVA
                "total": total,  # Valor total a pagar
                "fecha": datetime.now(),  # Momento del cobro
            }  # Fin del diccionario de la factura
            self.__estado = Reserva.PROCESADA  # Marca la reserva como pagada
            self.cliente.registrar_pago()  # Suma la reserva al historial del cliente
            registrar_log("INFO", f"Reserva {self.id} procesada. Factura {self.factura['numero']} por ${total:,.2f}")  # Registra el cobro
        return self.total  # Devuelve el total cobrado

    def cancelar(self, ahora=None):  # Cancela la reserva y calcula la multa si es tarde
        if self.__estado in (Reserva.PROCESADA, Reserva.CANCELADA):  # No se cancela algo pagado o ya cancelado
            raise OperacionNoPermitidaError(f"No se puede cancelar la reserva {self.id}: está {self.__estado}.")  # Error de estado
        ahora = ahora or datetime.now()  # Momento de la cancelación
        if ahora >= self.inicio:  # La reserva ya empezó
            raise OperacionNoPermitidaError(f"La reserva {self.id} ya inició; no se puede cancelar.")  # Error
        horas_restantes = (self.inicio - ahora).total_seconds() / 3600  # Anticipación en horas
        if horas_restantes < HORAS_SIN_MULTA:  # Cancelación tardía
            costo = self.servicio.calcular_costo(self.duracion, **self.parametros)  # Costo base de la reserva
            self.multa = round(costo * PORCENTAJE_MULTA, 2)  # Multa del 20 %
        self.__estado = Reserva.CANCELADA  # Cambia el estado
        registrar_log("INFO", f"Reserva {self.id} cancelada con {horas_restantes:.1f} h de anticipación. "  # Registra la cancelación
                              f"Multa: ${self.multa:,.2f}")  # Registra el evento y la multa
        return self.multa  # Devuelve la multa (0 si no hubo)

    def generar_factura(self):  # Devuelve la factura como texto
        if self.__estado != Reserva.PROCESADA or not self.factura:  # Solo existe para reservas pagadas
            raise OperacionNoPermitidaError(f"La reserva {self.id} no tiene factura: está {self.__estado}.")  # Error de estado
        f = self.factura  # Atajo para el diccionario de la factura
        lineas = [  # Líneas de la factura
            "=" * 46,  # Línea decorativa
            f"SOFTWARE FJ - FACTURA {f['numero']}",  # Encabezado
            "=" * 46,  # Línea decorativa
            f"Fecha:     {f['fecha'].strftime(FORMATO_FECHA)}",  # Fecha del cobro
            f"Cliente:   {self.cliente.nombre} (Doc. {self.cliente.documento})",  # Datos del cliente
            f"Reserva:   {self.id} - {self.servicio.TIPO} '{self.servicio.nombre}'",  # Datos de la reserva
            f"Horario:   {self.inicio.strftime(FORMATO_FECHA)} a {self.fin.strftime('%H:%M')} ({self.duracion} h)",  # Horario de la reserva
            "-" * 46,  # Separador
            f"Subtotal:                 ${f['subtotal']:>14,.2f}",  # Subtotal
            f"Descuento ({f['porcentaje_descuento']:.0%}):           -${f['descuento']:>14,.2f}",  # Descuento
            f"IVA ({IVA:.0%}):                 ${f['iva']:>14,.2f}",  # IVA
            f"TOTAL:                    ${f['total']:>14,.2f}",  # Total
            "=" * 46,  # Línea decorativa
        ]  # Fin de la lista de líneas
        return "\n".join(lineas)  # Une las líneas en un solo texto

    def describir(self):  # Implementa el método abstracto
        total = f"${self.total:,.2f}" if self.total is not None else "sin cobrar"  # Texto del total
        multa = f", multa ${self.multa:,.2f}" if self.multa else ""  # Texto de la multa si existe
        return (f"{self.id} [{self.estado}] {self.cliente.nombre} -> {self.servicio.nombre}, "  # Primera parte
                f"{self.inicio.strftime(FORMATO_FECHA)} ({self.duracion} h), {total}{multa}")  # Segunda parte


# =============================================================================
# 7. GESTOR DEL SISTEMA (LISTAS INTERNAS, SIN BASE DE DATOS)
# =============================================================================

class SistemaSoftwareFJ:  # Administra todas las listas en memoria
    """Guarda clientes, servicios y reservas en listas y aplica las reglas del negocio."""  # Documentación

    def __init__(self):  # Constructor del sistema
        self.clientes = []  # Lista de clientes registrados
        self.servicios = []  # Lista de servicios
        self.reservas = []  # Lista de reservas

    # --- Búsquedas ---
    def buscar_cliente(self, documento):  # Busca un cliente por su documento
        for cliente in self.clientes:  # Recorre la lista de clientes
            if cliente.documento == str(documento).strip():  # Compara el documento
                return cliente  # Lo devuelve si lo encuentra
        raise EntidadNoEncontradaError(f"No existe un cliente con documento {documento}.")  # Error si no existe

    def buscar_servicio(self, identificador):  # Busca un servicio por su ID
        for servicio in self.servicios:  # Recorre la lista de servicios
            if servicio.id == identificador:  # Compara el ID
                return servicio  # Lo devuelve si lo encuentra
        raise EntidadNoEncontradaError(f"No existe el servicio {identificador}.")  # Error si no existe

    def buscar_reserva(self, identificador):  # Busca una reserva por su ID
        for reserva in self.reservas:  # Recorre la lista de reservas
            if reserva.id == identificador:  # Compara el ID
                return reserva  # La devuelve si la encuentra
        raise EntidadNoEncontradaError(f"No existe la reserva {identificador}.")  # Error si no existe

    # --- Registro de clientes y servicios ---
    def registrar_cliente(self, nombre, documento, correo, telefono):  # Registra un cliente nuevo
        try:  # Intenta crear el cliente
            if any(c.documento == str(documento).strip() for c in self.clientes):  # Revisa que no esté repetido
                raise DatosInvalidosError(f"Ya existe un cliente con documento {documento}.")  # Error de duplicado
            cliente = Cliente(nombre, documento, correo, telefono)  # Crea el objeto (aquí se validan los datos)
        except ErrorSoftwareFJ as error:  # Si hay un error del sistema
            registrar_log("ERROR", f"Registro de cliente fallido: {texto_error(error)}")  # Lo registra
            raise  # Lo vuelve a lanzar para que quien llamó decida qué mostrar
        else:  # Si no hubo error
            self.clientes.append(cliente)  # Agrega el cliente a la lista
            registrar_log("INFO", f"Cliente registrado: {cliente}")  # Registra el evento
            return cliente  # Devuelve el cliente creado

    def agregar_servicio(self, clase_servicio, *args, **kwargs):  # Crea un servicio de cualquier tipo
        try:  # Intenta crear el servicio
            if not (isinstance(clase_servicio, type) and issubclass(clase_servicio, Servicio)):  # Debe ser un tipo
                raise DatosInvalidosError(f"Tipo de servicio desconocido: {clase_servicio}.")  # Error de tipo
            servicio = clase_servicio(*args, **kwargs)  # Crea el objeto de la clase indicada
        except TypeError as error:  # Si faltan o sobran argumentos al crear la clase
            nuevo = ParametroFaltanteError("Faltan datos para crear el servicio.")  # Error propio del sistema
            registrar_log("ERROR", f"Creación de servicio fallida: {nuevo} ({error})")  # Lo registra
            raise nuevo from error  # Lanza el error propio encadenado al original
        except ErrorSoftwareFJ as error:  # Si los datos del servicio no son válidos
            registrar_log("ERROR", f"Creación de servicio fallida: {texto_error(error)}")  # Lo registra
            raise  # Lo vuelve a lanzar
        else:  # Si no hubo error
            self.servicios.append(servicio)  # Agrega el servicio a la lista
            registrar_log("INFO", f"Servicio creado: {servicio}")  # Registra el evento
            return servicio  # Devuelve el servicio creado

    # --- Reservas ---
    def _verificar_cupo(self, servicio, inicio, fin, unidades):  # Revisa choques de horario y cupo
        ocupadas = sum(r.unidades for r in self.reservas  # Suma las unidades ocupadas...
                       if r.servicio is servicio and r.se_cruza_con(inicio, fin))  # ...por reservas que se cruzan
        capacidad = servicio.capacidad_simultanea()  # Cupo del servicio (1 o el inventario)
        if ocupadas + unidades > capacidad:  # Si no alcanza el cupo en ese horario
            raise ConflictoHorarioError(  # Error de choque de horario
                f"'{servicio.nombre}' no tiene cupo entre {inicio.strftime(FORMATO_FECHA)} y "  # Primera parte
                f"{fin.strftime('%H:%M')}: ocupadas {ocupadas} de {capacidad}, se piden {unidades}.")  # Segunda parte

    def crear_reserva(self, cliente, servicio, inicio, duracion, ahora=None, **parametros):  # Crea una reserva
        try:  # Intenta crear la reserva
            Reserva.validar_datos(cliente, servicio, inicio, duracion, **parametros)  # Reglas básicas
            ahora = ahora or datetime.now()  # Momento actual (se puede fijar para la simulación)
            if inicio < ahora:  # No se reserva en el pasado
                raise ReservaInvalidaError(f"La fecha {inicio.strftime(FORMATO_FECHA)} ya pasó.")  # Error de fecha
            fin = inicio + timedelta(hours=duracion)  # Hora de finalización
            self._verificar_cupo(servicio, inicio, fin, servicio.unidades_requeridas(**parametros))  # Choques
            reserva = Reserva(cliente, servicio, inicio, duracion, **parametros)  # Crea el objeto
        except ErrorSoftwareFJ as error:  # Si ocurre cualquier error del sistema
            registrar_log("ERROR", f"Reserva rechazada: {texto_error(error)}")  # Lo registra con su causa
            raise  # Lo vuelve a lanzar
        else:  # Si todo salió bien
            self.reservas.append(reserva)  # Agrega la reserva a la lista
            registrar_log("INFO", f"Reserva creada: {reserva}")  # Registra el evento
            return reserva  # Devuelve la reserva
        finally:  # Se ejecuta siempre
            registrar_log("DEBUG", f"Intento de reserva terminado. Reservas en el sistema: {len(self.reservas)}.")  # Registra el cierre del intento

    def confirmar_reserva(self, identificador):  # Confirma una reserva por su ID
        return self._operar_reserva(identificador, "confirmar")  # Usa el método común

    def procesar_reserva(self, identificador, descuento=None):  # Cobra una reserva por su ID
        return self._operar_reserva(identificador, "procesar", descuento=descuento)  # Usa el método común

    def cancelar_reserva(self, identificador, ahora=None):  # Cancela una reserva por su ID
        return self._operar_reserva(identificador, "cancelar", ahora=ahora)  # Usa el método común

    def _operar_reserva(self, identificador, accion, **argumentos):  # Ejecuta una acción y registra el resultado
        try:  # Intenta ejecutar la acción
            reserva = self.buscar_reserva(identificador)  # Busca la reserva
            resultado = getattr(reserva, accion)(**argumentos)  # Llama confirmar, procesar o cancelar
        except ErrorSoftwareFJ as error:  # Si la acción no se pudo hacer
            registrar_log("ERROR", f"No se pudo {accion} la reserva {identificador}: {texto_error(error)}")  # Log
            raise  # Lo vuelve a lanzar
        else:  # Si la acción salió bien
            return resultado  # Devuelve lo que respondió la reserva

    # --- Reportes ---
    def reporte(self):  # Calcula los indicadores del negocio
        pagadas = [r for r in self.reservas if r.estado == Reserva.PROCESADA]  # Reservas cobradas
        ingresos_por_tipo = {}  # Ingresos agrupados por tipo de servicio
        for reserva in pagadas:  # Recorre las reservas cobradas
            tipo = reserva.servicio.TIPO  # Tipo del servicio
            ingresos_por_tipo[tipo] = ingresos_por_tipo.get(tipo, 0) + reserva.total  # Suma el ingreso
        por_estado = {e: 0 for e in (Reserva.PENDIENTE, Reserva.CONFIRMADA, Reserva.PROCESADA, Reserva.CANCELADA)}  # Contador por estado
        for reserva in self.reservas:  # Recorre todas las reservas
            por_estado[reserva.estado] += 1  # Cuenta cuántas hay en cada estado
        mejor = max(self.clientes, key=lambda c: c.reservas_pagadas, default=None)  # Cliente con más pagos
        return {  # Devuelve el resumen
            "ingresos": round(sum(r.total for r in pagadas), 2),  # Total facturado
            "multas": round(sum(r.multa for r in self.reservas), 2),  # Total de multas
            "ingresos_por_tipo": ingresos_por_tipo,  # Ingresos por tipo de servicio
            "reservas_por_estado": por_estado,  # Conteo por estado
            "mejor_cliente": mejor if mejor and mejor.reservas_pagadas else None,  # Cliente destacado
            "clientes": len(self.clientes),  # Número de clientes
            "servicios": len(self.servicios),  # Número de servicios
        }  # Fin del diccionario

    def texto_reporte(self):  # Devuelve el reporte en texto
        datos = self.reporte()  # Calcula los indicadores
        lineas = ["REPORTE DE SOFTWARE FJ", "-" * 40]  # Encabezado
        lineas.append(f"Clientes: {datos['clientes']}  |  Servicios: {datos['servicios']}")  # Totales
        lineas.append("Reservas por estado:")  # Subtítulo
        for estado, cantidad in datos["reservas_por_estado"].items():  # Recorre los estados
            lineas.append(f"  {estado:<11} {cantidad}")  # Una línea por estado
        lineas.append("Ingresos por tipo de servicio:")  # Subtítulo
        for tipo, valor in datos["ingresos_por_tipo"].items():  # Recorre los tipos
            lineas.append(f"  {tipo:<20} ${valor:>14,.2f}")  # Una línea por tipo
        lineas.append(f"Total facturado:       ${datos['ingresos']:>14,.2f}")  # Total facturado
        lineas.append(f"Multas por cancelación: ${datos['multas']:>13,.2f}")  # Total de multas
        mejor = datos["mejor_cliente"]  # Cliente destacado
        texto_mejor = f"{mejor.nombre} ({mejor.reservas_pagadas} pagadas)" if mejor else "ninguno"  # Texto
        lineas.append(f"Cliente con más reservas pagadas: {texto_mejor}")  # Línea del cliente
        return "\n".join(lineas)  # Une las líneas


# =============================================================================
# 8. SIMULACIÓN DE OPERACIONES (MÍNIMO 10; AQUÍ SE HACEN 27)
# =============================================================================

def ejecutar_simulacion(sistema=None, salida=print):  # Ejecuta todas las operaciones de prueba
    """Simula operaciones válidas e inválidas; ningún error detiene el programa."""  # Documentación
    sistema = sistema if sistema is not None else SistemaSoftwareFJ()  # Usa el sistema recibido o crea uno
    ahora = datetime(2026, 12, 1, 8, 0)  # Fecha fija de la simulación para que el resultado sea repetible
    dia = lambda d, h, m=0: datetime(2026, 12, d, h, m)  # Atajo para crear fechas de diciembre de 2026
    contador = [0]  # Número de la operación (lista para poder modificarlo dentro de la función interna)

    def operacion(titulo, funcion):  # Ejecuta una operación sin que un error detenga el programa
        contador[0] += 1  # Aumenta el número de operación
        salida(f"\nOperación {contador[0]}: {titulo}")  # Muestra el título
        registrar_log("INFO", f"--- Operación {contador[0]}: {titulo} ---")  # Lo registra en el log
        try:  # Intenta ejecutar la operación
            resultado = funcion()  # Ejecuta la función recibida
        except ErrorSoftwareFJ as error:  # Error esperado del negocio
            salida(f"  ✗ {texto_error(error)}")  # Lo muestra con su causa
            return None  # Sigue con la siguiente operación
        except Exception as error:  # Cualquier otro error inesperado
            registrar_log("CRITICAL", f"Error inesperado en la operación {contador[0]}: {error!r}")  # Lo registra
            salida(f"  ✗ Error inesperado controlado: {error!r}")  # Lo muestra
            return None  # Sigue con la siguiente operación
        else:  # Si no hubo error
            if resultado is not None:  # Si la operación devolvió algo
                salida(f"  ✓ {resultado}")  # Lo muestra
            return resultado  # Devuelve el resultado
        finally:  # Se ejecuta siempre
            registrar_log("DEBUG", f"Operación {contador[0]} finalizada.")  # Marca el final en el log

    registrar_log("INFO", "===== Inicio de la simulación Software FJ =====")  # Marca el inicio
    # --- Clientes (1 a 6) ---
    ana = operacion("Registrar cliente válido", lambda: sistema.registrar_cliente(  # Cliente correcto
        "Ana María Gómez", "1032456789", "ana.gomez@correo.com", "3104567890"))  # Datos de Ana
    luis = operacion("Registrar segundo cliente válido", lambda: sistema.registrar_cliente(  # Cliente correcto
        "Luis Pérez", "79856321", "luis.perez@correo.com", "3157894561"))  # Datos de Luis
    operacion("Registrar tercer cliente válido", lambda: sistema.registrar_cliente(  # Cliente correcto
        "Marta Rojas", "52123987", "marta.rojas@empresa.co", "3209876543"))  # Datos de Marta
    operacion("Registrar cliente con correo inválido", lambda: sistema.registrar_cliente(  # Error de formato
        "Carlos Ruiz", "1020304050", "carlos-correo.com", "3001234567"))  # Correo sin @
    operacion("Registrar cliente sin nombre", lambda: sistema.registrar_cliente(  # Error de dato faltante
        "", "1099887766", "x@correo.com", "3001234567"))  # Nombre vacío
    operacion("Registrar cliente con documento repetido", lambda: sistema.registrar_cliente(  # Error de duplicado
        "Ana Gómez", "1032456789", "otra@correo.com", "3001234567"))  # Documento de Ana
    # --- Servicios (7 a 11) ---
    sala = operacion("Crear servicio de sala", lambda: sistema.agregar_servicio(  # Servicio correcto
        ReservaSala, "Sala Innovación", 80000, capacidad=10))  # Sala para 10 personas
    portatil = operacion("Crear servicio de alquiler de equipos", lambda: sistema.agregar_servicio(  # Correcto
        AlquilerEquipo, "Portátil Dell", 15000, unidades_disponibles=5))  # 5 portátiles
    asesoria = operacion("Crear servicio de asesoría", lambda: sistema.agregar_servicio(  # Servicio correcto
        AsesoriaEspecializada, "Asesoría Cloud", 120000, area="Computación en la nube"))  # Asesoría
    operacion("Crear servicio con tarifa negativa", lambda: sistema.agregar_servicio(  # Error de dato
        ReservaSala, "Sala Fantasma", -5000, capacidad=4))  # Tarifa negativa
    operacion("Crear asesoría sin área de especialidad", lambda: sistema.agregar_servicio(  # Error de faltante
        AsesoriaEspecializada, "Asesoría Express", 90000))  # Falta el área
    # --- Reservas exitosas (12 a 14) ---
    r1 = operacion("Reservar la sala el 3 de diciembre a las 9:00", lambda: sistema.crear_reserva(  # Correcta
        ana, sala, dia(3, 9), 3, ahora=ahora, asistentes=8))  # 3 horas para 8 personas
    operacion("Confirmar y cobrar la reserva de sala (factura)", lambda: (  # Flujo completo de cobro
        sistema.confirmar_reserva(r1.id), sistema.procesar_reserva(r1.id), r1.generar_factura())[2])  # Factura
    operacion("Reservar 3 portátiles el 4 de diciembre", lambda: sistema.crear_reserva(  # Correcta
        luis, portatil, dia(4, 8), 10, ahora=ahora, cantidad=3))  # 10 horas, 3 equipos
    # --- Reservas fallidas (15 a 20) ---
    operacion("Reservar la sala en un horario que se cruza", lambda: sistema.crear_reserva(  # Choque de horario
        luis, sala, dia(3, 11), 2, ahora=ahora, asistentes=4))  # 11:00 se cruza con 9:00-12:00
    operacion("Reservar 3 portátiles más en el mismo horario", lambda: sistema.crear_reserva(  # Sin cupo
        ana, portatil, dia(4, 12), 4, ahora=ahora, cantidad=3))  # Solo quedan 2 libres
    operacion("Reservar la sala para 25 personas", lambda: sistema.crear_reserva(  # Error encadenado
        luis, sala, dia(5, 9), 2, ahora=ahora, asistentes=25))  # Supera la capacidad
    operacion("Reservar en una fecha que ya pasó", lambda: sistema.crear_reserva(  # Fecha inválida
        ana, asesoria, datetime(2026, 11, 20, 10, 0), 2, ahora=ahora, nivel="basico"))  # 20 de noviembre
    operacion("Reservar un servicio desactivado", lambda: (  # Servicio no disponible
        portatil.cambiar_disponibilidad(False),  # Desactiva el servicio
        sistema.crear_reserva(ana, portatil, dia(6, 9), 2, ahora=ahora, cantidad=1))[1])  # Intenta reservarlo
    operacion("Reservar con un cliente que no existe", lambda: sistema.crear_reserva(  # Entidad no encontrada
        sistema.buscar_cliente("99999999"), asesoria, dia(6, 9), 1, ahora=ahora))  # Documento inexistente
    portatil.cambiar_disponibilidad(True)  # Se reactiva el servicio para el resto de la simulación
    # --- Cancelaciones, operaciones no permitidas y recuperación (21 a 25) ---
    r2 = operacion("Reservar asesoría para el 1 de diciembre a las 14:00", lambda: sistema.crear_reserva(  # OK
        luis, asesoria, dia(1, 14), 2, ahora=ahora, nivel="experto"))  # Seis horas después de "ahora"
    operacion("Cancelar con menos de 24 h (con multa)", lambda: "Multa cobrada: ${:,.2f}".format(  # Multa del 20 %
        sistema.cancelar_reserva(r2.id, ahora=ahora)))  # Cancela 6 h antes del inicio
    operacion("Cobrar una reserva cancelada", lambda: (  # Operación no permitida
        sistema.procesar_reserva(r2.id)))  # Una reserva cancelada no se cobra
    operacion("Cobrar con un descuento del 150 %", lambda: (  # Cálculo inconsistente encadenado
        sistema.confirmar_reserva(sistema.reservas[1].id),  # Confirma la reserva de portátiles
        sistema.procesar_reserva(sistema.reservas[1].id, descuento=1.5))[1])  # Descuento imposible
    operacion("Cobrar la misma reserva con un descuento válido del 5 %", lambda: (  # El sistema se recupera
        sistema.procesar_reserva(sistema.reservas[1].id, descuento=0.05),  # Cobro correcto
        sistema.reservas[1].generar_factura())[1])  # Muestra la factura
    # --- Cliente frecuente y sobrecarga (26 y 27) ---
    def cliente_frecuente():  # Ana paga tres reservas más; la cuarta pagada recibe el descuento automático
        for numero in (8, 9, 10):  # Tres reservas de asesoría en días distintos
            reserva = sistema.crear_reserva(ana, asesoria, dia(numero, 10), 1, ahora=ahora, nivel="basico")  # Crea
            sistema.confirmar_reserva(reserva.id)  # La confirma
            sistema.procesar_reserva(reserva.id)  # La cobra
        return (f"{ana.nombre} tiene {ana.reservas_pagadas} reservas pagadas y es frecuente: {ana.es_frecuente}. "  # Resultado de la prueba
                f"Descuento aplicado en la última: {reserva.factura['porcentaje_descuento']:.0%}")  # Resultado

    operacion("Cliente frecuente: descuento automático del 10 %", cliente_frecuente)  # Ejecuta la prueba

    def variantes_costo():  # Muestra la sobrecarga de calcular_costo() y cotizar()
        return "\n    ".join([  # Une las variantes en varias líneas
            "Variantes de calcular_costo() y cotizar() para 4 h de asesoría:",  # Título
            f"calcular_costo(4)                 = ${asesoria.calcular_costo(4):,.2f}",  # Costo base
            f"calcular_costo(4, impuesto=IVA)   = ${asesoria.calcular_costo(4, impuesto=IVA):,.2f}",  # Con IVA
            f"calcular_costo(4, descuento=0.15) = ${asesoria.calcular_costo(4, descuento=0.15):,.2f}",  # Descuento
            f"cotizar(4)              [int]     = ${asesoria.cotizar(4):,.2f}",  # Por horas
            f"cotizar(timedelta(4 h)) [timedelta] = ${asesoria.cotizar(timedelta(hours=4)):,.2f}",  # Por timedelta
            f"cotizar((inicio, fin))  [tuple]   = ${asesoria.cotizar((dia(2, 8), dia(2, 12))):,.2f}",  # Intervalo
        ])  # Fin de la lista

    operacion("Sobrecarga de métodos (parámetros opcionales y tipo de dato)", variantes_costo)  # Ejecuta
    salida("\n" + sistema.texto_reporte())  # Muestra el reporte final
    registrar_log("INFO", "===== Fin de la simulación: el sistema terminó sin interrupciones =====")  # Fin
    return sistema  # Devuelve el sistema con los datos de la simulación


def main():  # Punto de entrada en consola
    print("=" * 70)  # Línea decorativa
    print(" SOFTWARE FJ - Sistema de Gestión de Clientes, Servicios y Reservas")  # Título
    print("=" * 70)  # Línea decorativa
    sistema = ejecutar_simulacion()  # Ejecuta todas las operaciones
    print("\nReservas registradas:")  # Subtítulo
    for reserva in sistema.reservas:  # Recorre las reservas
        print(f"  - {reserva}")  # Muestra cada una
    print(f"\nTodos los eventos y errores quedaron en el archivo '{ARCHIVO_LOG}'.")  # Aviso final


if __name__ == "__main__":  # Solo se ejecuta si el archivo se corre directamente
    main()  # Llama a la función principal
