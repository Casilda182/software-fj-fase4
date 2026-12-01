# -*- coding: utf-8 -*-
# =============================================================================
# Sistema Integral de Gestión de Clientes, Servicios y Reservas - Software FJ
# Curso: Programación (213023) - UNAD - Fase 4: Componente práctico
# Descripción: aplicación orientada a objetos, sin base de datos, que gestiona
# clientes, servicios y reservas con manejo avanzado de excepciones y un
# archivo de logs donde se registran todos los eventos y errores.
# =============================================================================

from abc import ABC, abstractmethod  # Importa las herramientas para crear clases abstractas
from datetime import datetime  # Importa datetime para registrar la fecha y hora de cada evento
import re  # Importa expresiones regulares para validar correos y teléfonos

ARCHIVO_LOG = "software_fj.log"  # Nombre del archivo donde se guardan los eventos y errores
IVA = 0.19  # Porcentaje de impuesto (IVA) que se aplica por defecto en Colombia


# =============================================================================
# 1. REGISTRO DE EVENTOS (LOGS)
# =============================================================================

def registrar_log(nivel, mensaje):  # Función que escribe una línea en el archivo de logs
    """Escribe un evento o error en el archivo de logs con fecha y hora."""  # Documentación de la función
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Obtiene la fecha y hora actual con formato legible
    linea = f"[{fecha}] [{nivel}] {mensaje}\n"  # Arma la línea que se va a guardar
    archivo = None  # Inicializa la variable del archivo para poder cerrarla en finally
    try:  # Intenta abrir y escribir en el archivo
        archivo = open(ARCHIVO_LOG, "a", encoding="utf-8")  # Abre el archivo en modo agregar (no borra lo anterior)
        archivo.write(linea)  # Escribe la línea del evento
    except OSError as error:  # Si el archivo no se puede abrir o escribir
        print(f"No se pudo escribir en el log: {error}")  # Avisa en pantalla pero no detiene el programa
    finally:  # Este bloque se ejecuta siempre, haya error o no
        if archivo is not None:  # Si el archivo se llegó a abrir
            archivo.close()  # Lo cierra para liberar el recurso


# =============================================================================
# 2. EXCEPCIONES PERSONALIZADAS
# =============================================================================

class ErrorSoftwareFJ(Exception):  # Excepción base de todo el sistema; hereda de Exception
    """Excepción general de la aplicación Software FJ."""  # Documentación de la clase


class DatosInvalidosError(ErrorSoftwareFJ):  # Error cuando un dato no cumple las validaciones
    """Se lanza cuando un dato tiene un formato o valor incorrecto."""  # Documentación de la clase


class ParametroFaltanteError(ErrorSoftwareFJ):  # Error cuando falta un dato obligatorio
    """Se lanza cuando no se envía un parámetro obligatorio."""  # Documentación de la clase


class ServicioNoDisponibleError(ErrorSoftwareFJ):  # Error cuando el servicio no se puede reservar
    """Se lanza cuando el servicio solicitado no está disponible."""  # Documentación de la clase


class ReservaInvalidaError(ErrorSoftwareFJ):  # Error cuando una reserva no se puede crear o procesar
    """Se lanza cuando una reserva no cumple las reglas del negocio."""  # Documentación de la clase


class OperacionNoPermitidaError(ErrorSoftwareFJ):  # Error cuando se intenta una acción prohibida
    """Se lanza cuando se intenta una operación que el estado actual no permite."""  # Documentación de la clase


class CalculoInconsistenteError(ErrorSoftwareFJ):  # Error cuando un cálculo da un resultado ilógico
    """Se lanza cuando un cálculo de costos produce un valor inconsistente."""  # Documentación de la clase


# =============================================================================
# 3. CLASE ABSTRACTA GENERAL
# =============================================================================

class EntidadSistema(ABC):  # Clase abstracta que representa cualquier entidad del sistema
    """Entidad general: todo objeto del sistema tiene un identificador y sabe describirse."""  # Documentación

    _contador = 0  # Contador compartido para generar identificadores únicos

    def __init__(self):  # Constructor de la entidad
        EntidadSistema._contador += 1  # Aumenta el contador cada vez que se crea una entidad
        self._id = EntidadSistema._contador  # Asigna el identificador único a la entidad
        self._fecha_creacion = datetime.now()  # Guarda el momento en que se creó la entidad

    @property  # Convierte el método en una propiedad de solo lectura
    def id(self):  # Permite consultar el identificador
        return self._id  # Devuelve el identificador de la entidad

    @abstractmethod  # Obliga a que las clases hijas implementen este método
    def describir(self):  # Método que cada entidad debe definir para describirse
        """Devuelve una descripción en texto de la entidad."""  # Documentación del método

    def __str__(self):  # Define cómo se muestra la entidad al imprimirla
        return self.describir()  # Usa la descripción propia de cada clase hija


# =============================================================================
# 4. CLASE CLIENTE (ENCAPSULACIÓN Y VALIDACIONES)
# =============================================================================

class Cliente(EntidadSistema):  # Cliente hereda de la entidad general
    """Cliente de Software FJ con sus datos personales protegidos."""  # Documentación de la clase

    def __init__(self, nombre, documento, correo, telefono):  # Constructor con los datos del cliente
        super().__init__()  # Llama al constructor de la clase padre para asignar el id
        self.nombre = nombre  # Asigna el nombre usando el setter, que lo valida
        self.documento = documento  # Asigna el documento usando el setter, que lo valida
        self.correo = correo  # Asigna el correo usando el setter, que lo valida
        self.telefono = telefono  # Asigna el teléfono usando el setter, que lo valida

    # --- Nombre ---
    @property  # Getter del nombre
    def nombre(self):  # Permite leer el nombre
        return self.__nombre  # Devuelve el atributo privado (doble guion bajo = encapsulado)

    @nombre.setter  # Setter del nombre
    def nombre(self, valor):  # Valida y guarda el nombre
        if valor is None or str(valor).strip() == "":  # Revisa que el nombre no esté vacío
            raise ParametroFaltanteError("El nombre del cliente es obligatorio.")  # Lanza error si falta
        if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñ ]{3,60}", str(valor).strip()):  # Solo letras y espacios, 3 a 60
            raise DatosInvalidosError(f"Nombre inválido: '{valor}'. Solo se permiten letras.")  # Error de formato
        self.__nombre = str(valor).strip().title()  # Guarda el nombre limpio y con mayúscula inicial

    # --- Documento ---
    @property  # Getter del documento
    def documento(self):  # Permite leer el documento
        return self.__documento  # Devuelve el documento privado

    @documento.setter  # Setter del documento
    def documento(self, valor):  # Valida y guarda el documento
        if valor is None or str(valor).strip() == "":  # Revisa que el documento no esté vacío
            raise ParametroFaltanteError("El documento del cliente es obligatorio.")  # Error si falta
        if not str(valor).isdigit() or not 6 <= len(str(valor)) <= 10:  # Solo números, entre 6 y 10 dígitos
            raise DatosInvalidosError(f"Documento inválido: '{valor}'. Debe tener entre 6 y 10 dígitos.")  # Error
        self.__documento = str(valor)  # Guarda el documento como texto

    # --- Correo ---
    @property  # Getter del correo
    def correo(self):  # Permite leer el correo
        return self.__correo  # Devuelve el correo privado

    @correo.setter  # Setter del correo
    def correo(self, valor):  # Valida y guarda el correo
        if valor is None or str(valor).strip() == "":  # Revisa que el correo no esté vacío
            raise ParametroFaltanteError("El correo del cliente es obligatorio.")  # Error si falta
        if not re.fullmatch(r"[\w.+-]+@[\w-]+\.[\w.]+", str(valor).strip()):  # Revisa el formato usuario@dominio.ext
            raise DatosInvalidosError(f"Correo inválido: '{valor}'.")  # Error de formato
        self.__correo = str(valor).strip().lower()  # Guarda el correo en minúsculas

    # --- Teléfono ---
    @property  # Getter del teléfono
    def telefono(self):  # Permite leer el teléfono
        return self.__telefono  # Devuelve el teléfono privado

    @telefono.setter  # Setter del teléfono
    def telefono(self, valor):  # Valida y guarda el teléfono
        if not re.fullmatch(r"3\d{9}", str(valor)):  # Celular colombiano: 10 dígitos que empiezan por 3
            raise DatosInvalidosError(f"Teléfono inválido: '{valor}'. Debe ser un celular de 10 dígitos.")  # Error
        self.__telefono = str(valor)  # Guarda el teléfono

    def describir(self):  # Implementa el método abstracto de la entidad
        return f"Cliente #{self.id}: {self.nombre} (Doc. {self.documento}, {self.correo})"  # Texto del cliente


# =============================================================================
# 5. CLASE ABSTRACTA SERVICIO Y SERVICIOS ESPECIALIZADOS (HERENCIA Y POLIMORFISMO)
# =============================================================================

class Servicio(EntidadSistema):  # Clase abstracta para todos los servicios
    """Servicio general que ofrece Software FJ."""  # Documentación de la clase

    def __init__(self, nombre, tarifa_hora, disponible=True):  # Constructor común de los servicios
        super().__init__()  # Asigna el id llamando a la clase padre
        if not nombre:  # Revisa que el servicio tenga nombre
            raise ParametroFaltanteError("El servicio necesita un nombre.")  # Error si falta
        if not isinstance(tarifa_hora, (int, float)) or tarifa_hora <= 0:  # La tarifa debe ser un número positivo
            raise DatosInvalidosError(f"Tarifa inválida para '{nombre}': {tarifa_hora}.")  # Error de tarifa
        self._nombre = nombre  # Guarda el nombre del servicio (protegido)
        self._tarifa_hora = float(tarifa_hora)  # Guarda la tarifa por hora como número decimal
        self._disponible = disponible  # Guarda si el servicio está disponible

    @property  # Propiedad de solo lectura
    def nombre(self):  # Permite leer el nombre
        return self._nombre  # Devuelve el nombre del servicio

    @property  # Propiedad de solo lectura
    def disponible(self):  # Permite saber si el servicio está disponible
        return self._disponible  # Devuelve True o False

    def cambiar_disponibilidad(self, estado):  # Permite activar o desactivar el servicio
        self._disponible = bool(estado)  # Guarda el nuevo estado
        registrar_log("INFO", f"Servicio '{self.nombre}' disponible = {self._disponible}")  # Registra el cambio

    @abstractmethod  # Cada servicio valida sus propios parámetros
    def validar_parametros(self, duracion, **parametros):  # Método abstracto de validación
        """Valida la duración y los parámetros propios del servicio."""  # Documentación

    @abstractmethod  # Cada servicio calcula su costo base a su manera
    def costo_base(self, duracion, **parametros):  # Método abstracto de costo
        """Calcula el costo antes de impuestos y descuentos."""  # Documentación

    def calcular_costo(self, duracion, impuesto=None, descuento=None, **parametros):  # Método "sobrecargado"
        """
        Python no tiene sobrecarga como Java, así que se simula con parámetros opcionales.
        Variantes:
          calcular_costo(duracion)                      -> costo base
          calcular_costo(duracion, impuesto=0.19)       -> costo con impuesto
          calcular_costo(duracion, descuento=0.10)      -> costo con descuento
          calcular_costo(duracion, impuesto, descuento) -> costo con ambos
        """  # Documentación de las variantes
        self.validar_parametros(duracion, **parametros)  # Primero valida los datos (polimorfismo)
        total = self.costo_base(duracion, **parametros)  # Calcula el costo base según el tipo de servicio
        if descuento is not None:  # Si se envió un descuento
            if not 0 <= descuento < 1:  # El descuento debe estar entre 0 % y 99 %
                raise CalculoInconsistenteError(f"Descuento fuera de rango: {descuento}.")  # Error de cálculo
            total *= (1 - descuento)  # Aplica el descuento
        if impuesto is not None:  # Si se envió un impuesto
            if not 0 <= impuesto <= 1:  # El impuesto debe estar entre 0 % y 100 %
                raise CalculoInconsistenteError(f"Impuesto fuera de rango: {impuesto}.")  # Error de cálculo
            total *= (1 + impuesto)  # Aplica el impuesto
        if total <= 0:  # Un costo final de cero o negativo no tiene sentido
            raise CalculoInconsistenteError(f"Costo calculado inválido: {total}.")  # Error de cálculo
        return round(total, 2)  # Devuelve el total redondeado a dos decimales

    def _validar_duracion(self, duracion, minimo, maximo):  # Validación común de la duración en horas
        if duracion is None:  # Revisa que la duración exista
            raise ParametroFaltanteError("Debe indicar la duración del servicio.")  # Error si falta
        if not isinstance(duracion, (int, float)) or not minimo <= duracion <= maximo:  # Revisa el rango
            raise DatosInvalidosError(  # Lanza error si la duración está fuera de rango
                f"Duración inválida para '{self.nombre}': {duracion} h (permitido {minimo}-{maximo} h).")  # Mensaje


class ReservaSala(Servicio):  # Servicio especializado 1: reserva de salas
    """Reserva de salas de reuniones según su capacidad."""  # Documentación de la clase

    def __init__(self, nombre, tarifa_hora, capacidad, disponible=True):  # Constructor con capacidad
        super().__init__(nombre, tarifa_hora, disponible)  # Llama al constructor de Servicio
        if not isinstance(capacidad, int) or capacidad <= 0:  # La capacidad debe ser entero positivo
            raise DatosInvalidosError(f"Capacidad inválida para la sala: {capacidad}.")  # Error de dato
        self._capacidad = capacidad  # Guarda la capacidad de la sala

    def validar_parametros(self, duracion, **parametros):  # Sobrescribe la validación
        self._validar_duracion(duracion, 1, 12)  # Una sala se reserva entre 1 y 12 horas
        asistentes = parametros.get("asistentes")  # Obtiene el número de asistentes
        if asistentes is None:  # Revisa que se haya enviado
            raise ParametroFaltanteError("La reserva de sala necesita el número de asistentes.")  # Error si falta
        if asistentes > self._capacidad:  # Revisa que quepan en la sala
            raise DatosInvalidosError(  # Error si hay más asistentes que capacidad
                f"La sala '{self.nombre}' tiene capacidad para {self._capacidad}, no para {asistentes}.")  # Mensaje

    def costo_base(self, duracion, **parametros):  # Sobrescribe el cálculo de costo
        return self._tarifa_hora * duracion  # Costo = tarifa por hora × horas

    def describir(self):  # Sobrescribe la descripción
        return f"Sala '{self.nombre}' (capacidad {self._capacidad}) - ${self._tarifa_hora:,.0f}/h"  # Texto


class AlquilerEquipo(Servicio):  # Servicio especializado 2: alquiler de equipos
    """Alquiler de equipos (portátiles, proyectores, etc.) por unidades."""  # Documentación de la clase

    def __init__(self, nombre, tarifa_hora, unidades_disponibles, disponible=True):  # Constructor con inventario
        super().__init__(nombre, tarifa_hora, disponible)  # Llama al constructor de Servicio
        if not isinstance(unidades_disponibles, int) or unidades_disponibles < 0:  # Inventario no negativo
            raise DatosInvalidosError(f"Inventario inválido: {unidades_disponibles}.")  # Error de dato
        self._unidades = unidades_disponibles  # Guarda cuántos equipos hay

    def validar_parametros(self, duracion, **parametros):  # Sobrescribe la validación
        self._validar_duracion(duracion, 1, 72)  # Un equipo se alquila entre 1 y 72 horas
        cantidad = parametros.get("cantidad", 1)  # Obtiene la cantidad pedida (1 por defecto)
        if not isinstance(cantidad, int) or cantidad <= 0:  # La cantidad debe ser entero positivo
            raise DatosInvalidosError(f"Cantidad de equipos inválida: {cantidad}.")  # Error de dato
        if cantidad > self._unidades:  # Revisa que haya suficientes equipos
            raise ServicioNoDisponibleError(  # Error si no alcanza el inventario
                f"Solo hay {self._unidades} unidades de '{self.nombre}', se pidieron {cantidad}.")  # Mensaje

    def costo_base(self, duracion, **parametros):  # Sobrescribe el cálculo de costo
        return self._tarifa_hora * duracion * parametros.get("cantidad", 1)  # Tarifa × horas × cantidad

    def describir(self):  # Sobrescribe la descripción
        return f"Equipo '{self.nombre}' ({self._unidades} unidades) - ${self._tarifa_hora:,.0f}/h c/u"  # Texto


class AsesoriaEspecializada(Servicio):  # Servicio especializado 3: asesorías
    """Asesoría con un especialista; el nivel cambia el valor."""  # Documentación de la clase

    NIVELES = {"basico": 1.0, "intermedio": 1.3, "experto": 1.7}  # Multiplicador de costo por nivel

    def __init__(self, nombre, tarifa_hora, area, disponible=True):  # Constructor con área de la asesoría
        super().__init__(nombre, tarifa_hora, disponible)  # Llama al constructor de Servicio
        if not area:  # El área es obligatoria
            raise ParametroFaltanteError("La asesoría necesita un área de especialidad.")  # Error si falta
        self._area = area  # Guarda el área de la asesoría

    def validar_parametros(self, duracion, **parametros):  # Sobrescribe la validación
        self._validar_duracion(duracion, 1, 8)  # Una asesoría dura entre 1 y 8 horas
        nivel = parametros.get("nivel", "basico")  # Obtiene el nivel (básico por defecto)
        if nivel not in self.NIVELES:  # Revisa que el nivel exista
            raise DatosInvalidosError(f"Nivel de asesoría desconocido: '{nivel}'.")  # Error de dato

    def costo_base(self, duracion, **parametros):  # Sobrescribe el cálculo de costo
        nivel = parametros.get("nivel", "basico")  # Obtiene el nivel
        return self._tarifa_hora * duracion * self.NIVELES[nivel]  # Tarifa × horas × multiplicador

    def describir(self):  # Sobrescribe la descripción
        return f"Asesoría '{self.nombre}' en {self._area} - ${self._tarifa_hora:,.0f}/h"  # Texto


# =============================================================================
# 6. CLASE RESERVA
# =============================================================================

class Reserva(EntidadSistema):  # La reserva une cliente, servicio, duración y estado
    """Reserva de un servicio hecha por un cliente."""  # Documentación de la clase

    ESTADOS = ("PENDIENTE", "CONFIRMADA", "PROCESADA", "CANCELADA")  # Estados posibles de una reserva

    def __init__(self, cliente, servicio, duracion, **parametros):  # Constructor de la reserva
        super().__init__()  # Asigna el id
        if not isinstance(cliente, Cliente):  # Revisa que el cliente sea un objeto Cliente
            raise ReservaInvalidaError("La reserva necesita un cliente válido.")  # Error si no lo es
        if not isinstance(servicio, Servicio):  # Revisa que el servicio sea un objeto Servicio
            raise ReservaInvalidaError("La reserva necesita un servicio válido.")  # Error si no lo es
        if not servicio.disponible:  # Revisa que el servicio esté disponible
            raise ServicioNoDisponibleError(f"El servicio '{servicio.nombre}' no está disponible.")  # Error
        try:  # Intenta validar los parámetros del servicio
            servicio.validar_parametros(duracion, **parametros)  # Valida según el tipo de servicio
        except (DatosInvalidosError, ParametroFaltanteError) as error:  # Si la validación falla
            raise ReservaInvalidaError("No se pudo crear la reserva por datos incorrectos.") from error  # Encadena
        self.cliente = cliente  # Guarda el cliente
        self.servicio = servicio  # Guarda el servicio
        self.duracion = duracion  # Guarda la duración en horas
        self.parametros = parametros  # Guarda los parámetros extra (asistentes, cantidad, nivel)
        self.__estado = "PENDIENTE"  # Toda reserva empieza pendiente (atributo privado)
        self.total = None  # El total se calcula al procesar

    @property  # Propiedad de solo lectura
    def estado(self):  # Permite consultar el estado
        return self.__estado  # Devuelve el estado actual

    def confirmar(self):  # Confirma la reserva
        if self.__estado != "PENDIENTE":  # Solo se confirma una reserva pendiente
            raise OperacionNoPermitidaError(f"No se puede confirmar una reserva {self.__estado}.")  # Error
        self.__estado = "CONFIRMADA"  # Cambia el estado
        registrar_log("INFO", f"Reserva #{self.id} confirmada.")  # Registra el evento

    def cancelar(self):  # Cancela la reserva
        if self.__estado in ("PROCESADA", "CANCELADA"):  # No se cancela algo ya procesado o cancelado
            raise OperacionNoPermitidaError(f"No se puede cancelar una reserva {self.__estado}.")  # Error
        self.__estado = "CANCELADA"  # Cambia el estado
        registrar_log("INFO", f"Reserva #{self.id} cancelada.")  # Registra el evento

    def procesar(self, impuesto=IVA, descuento=None):  # Procesa la reserva y calcula el total
        if self.__estado != "CONFIRMADA":  # Solo se procesa una reserva confirmada
            raise OperacionNoPermitidaError(f"Solo se procesan reservas confirmadas (estado: {self.__estado}).")  # Error
        try:  # Intenta calcular el costo
            self.total = self.servicio.calcular_costo(  # Llama al cálculo del servicio
                self.duracion, impuesto=impuesto, descuento=descuento, **self.parametros)  # Con sus parámetros
        except CalculoInconsistenteError as error:  # Si el cálculo falla
            raise ReservaInvalidaError(f"La reserva #{self.id} no se pudo procesar.") from error  # Encadena
        else:  # Se ejecuta solo si no hubo error
            self.__estado = "PROCESADA"  # Marca la reserva como procesada
            registrar_log("INFO", f"Reserva #{self.id} procesada. Total: ${self.total:,.2f}")  # Registra
        return self.total  # Devuelve el total

    def describir(self):  # Implementa el método abstracto
        total = f"${self.total:,.2f}" if self.total is not None else "sin calcular"  # Texto del total
        return (f"Reserva #{self.id} [{self.estado}] {self.cliente.nombre} -> "  # Primera parte del texto
                f"{self.servicio.nombre}, {self.duracion} h, total {total}")  # Segunda parte del texto


# =============================================================================
# 7. GESTOR DEL SISTEMA (LISTAS INTERNAS, SIN BASE DE DATOS)
# =============================================================================

class SistemaSoftwareFJ:  # Administra todas las listas en memoria
    """Guarda clientes, servicios y reservas en listas internas."""  # Documentación de la clase

    def __init__(self):  # Constructor del sistema
        self.clientes = []  # Lista de clientes registrados
        self.servicios = []  # Lista de servicios disponibles
        self.reservas = []  # Lista de reservas creadas

    def registrar_cliente(self, nombre, documento, correo, telefono):  # Registra un cliente nuevo
        try:  # Intenta crear el cliente
            if any(c.documento == str(documento) for c in self.clientes):  # Revisa que no esté repetido
                raise DatosInvalidosError(f"Ya existe un cliente con documento {documento}.")  # Error duplicado
            cliente = Cliente(nombre, documento, correo, telefono)  # Crea el objeto (aquí se validan los datos)
        except ErrorSoftwareFJ as error:  # Si hay un error del sistema
            registrar_log("ERROR", f"Registro de cliente fallido: {error}")  # Lo registra en el log
            print(f"  ✗ Cliente no registrado: {error}")  # Lo muestra en pantalla
            return None  # Devuelve None y el programa sigue funcionando
        else:  # Si no hubo error
            self.clientes.append(cliente)  # Agrega el cliente a la lista
            registrar_log("INFO", f"Cliente registrado: {cliente}")  # Registra el evento
            print(f"  ✓ {cliente}")  # Muestra el cliente en pantalla
            return cliente  # Devuelve el cliente creado

    def agregar_servicio(self, clase_servicio, *args, **kwargs):  # Crea un servicio de cualquier tipo
        try:  # Intenta crear el servicio
            servicio = clase_servicio(*args, **kwargs)  # Crea el objeto de la clase indicada
        except ErrorSoftwareFJ as error:  # Si el servicio tiene datos incorrectos
            registrar_log("ERROR", f"Creación de servicio fallida: {error}")  # Lo registra
            print(f"  ✗ Servicio no creado: {error}")  # Lo muestra
            return None  # Devuelve None y el programa sigue
        else:  # Si no hubo error
            self.servicios.append(servicio)  # Agrega el servicio a la lista
            registrar_log("INFO", f"Servicio creado: {servicio}")  # Registra el evento
            print(f"  ✓ {servicio}")  # Lo muestra
            return servicio  # Devuelve el servicio creado

    def crear_reserva(self, cliente, servicio, duracion, procesar=True, **parametros):  # Flujo completo
        try:  # Intenta hacer toda la reserva
            reserva = Reserva(cliente, servicio, duracion, **parametros)  # Crea la reserva
            self.reservas.append(reserva)  # La agrega a la lista
            registrar_log("INFO", f"Reserva creada: {reserva}")  # Registra la creación
            reserva.confirmar()  # La confirma
            if procesar:  # Si se pidió procesarla de una vez
                reserva.procesar(descuento=parametros.get("descuento_cliente"))  # La procesa con IVA
        except ErrorSoftwareFJ as error:  # Si ocurre cualquier error del sistema
            causa = f" | Causa: {error.__cause__}" if error.__cause__ else ""  # Muestra el error original encadenado
            registrar_log("ERROR", f"{type(error).__name__}: {error}{causa}")  # Lo registra con su causa
            print(f"  ✗ Reserva fallida: {error}{causa}")  # Lo muestra en pantalla
            return None  # Devuelve None y el programa sigue
        else:  # Si todo salió bien
            print(f"  ✓ {reserva}")  # Muestra la reserva
            return reserva  # Devuelve la reserva
        finally:  # Se ejecuta siempre
            registrar_log("DEBUG", f"Intento de reserva finalizado (total reservas: {len(self.reservas)}).")  # Registra el cierre


# =============================================================================
# 8. SIMULACIÓN DE OPERACIONES (MÍNIMO 10)
# =============================================================================

def operacion(numero, titulo, funcion):  # Ejecuta una operación sin que un error detenga el programa
    print(f"\nOperación {numero}: {titulo}")  # Muestra el título de la operación
    registrar_log("INFO", f"--- Operación {numero}: {titulo} ---")  # Lo registra en el log
    try:  # Intenta ejecutar la operación
        return funcion()  # Ejecuta la función recibida
    except Exception as error:  # Captura cualquier error inesperado
        registrar_log("CRITICAL", f"Error inesperado en operación {numero}: {error!r}")  # Lo registra
        print(f"  ✗ Error inesperado controlado: {error}")  # Lo muestra sin cerrar el programa
        return None  # Devuelve None para seguir con la siguiente operación


def main():  # Función principal del programa
    registrar_log("INFO", "===== Inicio de la simulación Software FJ =====")  # Marca el inicio en el log
    sistema = SistemaSoftwareFJ()  # Crea el sistema con sus listas vacías
    print("=" * 70)  # Línea decorativa
    print(" SOFTWARE FJ - Sistema de Gestión de Clientes, Servicios y Reservas")  # Título
    print("=" * 70)  # Línea decorativa

    # --- Clientes ---
    ana = operacion(1, "Registrar cliente válido", lambda: sistema.registrar_cliente(
        "Ana María Gómez", "1032456789", "ana.gomez@correo.com", "3104567890"))  # Cliente correcto
    luis = operacion(2, "Registrar segundo cliente válido", lambda: sistema.registrar_cliente(
        "Luis Pérez", "79856321", "luis.perez@correo.com", "3157894561"))  # Cliente correcto
    operacion(3, "Registrar cliente con correo inválido", lambda: sistema.registrar_cliente(
        "Carlos Ruiz", "1020304050", "carlos-correo.com", "3001234567"))  # Error: correo sin @
    operacion(4, "Registrar cliente sin nombre", lambda: sistema.registrar_cliente(
        "", "1099887766", "x@correo.com", "3001234567"))  # Error: falta el nombre
    operacion(5, "Registrar cliente con documento repetido", lambda: sistema.registrar_cliente(
        "Ana Gómez", "1032456789", "otra@correo.com", "3001234567"))  # Error: documento duplicado

    # --- Servicios ---
    sala = operacion(6, "Crear servicio de sala (válido)", lambda: sistema.agregar_servicio(
        ReservaSala, "Sala Innovación", 80000, capacidad=10))  # Servicio correcto
    portatil = operacion(7, "Crear servicio de alquiler de equipos (válido)", lambda: sistema.agregar_servicio(
        AlquilerEquipo, "Portátil Dell", 15000, unidades_disponibles=5))  # Servicio correcto
    asesoria = operacion(8, "Crear servicio de asesoría (válido)", lambda: sistema.agregar_servicio(
        AsesoriaEspecializada, "Asesoría Cloud", 120000, area="Computación en la nube"))  # Servicio correcto
    operacion(9, "Crear servicio con tarifa negativa (inválido)", lambda: sistema.agregar_servicio(
        ReservaSala, "Sala Fantasma", -5000, capacidad=4))  # Error: tarifa negativa

    # --- Reservas ---
    operacion(10, "Reserva exitosa de sala con IVA", lambda: sistema.crear_reserva(
        ana, sala, 3, asistentes=8))  # Reserva correcta
    operacion(11, "Reserva exitosa de asesoría nivel experto con descuento", lambda: sistema.crear_reserva(
        luis, asesoria, 2, nivel="experto", descuento_cliente=0.10))  # Reserva correcta con descuento
    operacion(12, "Reserva fallida: más asistentes que la capacidad", lambda: sistema.crear_reserva(
        luis, sala, 2, asistentes=25))  # Error encadenado: capacidad superada
    operacion(13, "Reserva fallida: más equipos de los disponibles", lambda: sistema.crear_reserva(
        ana, portatil, 5, cantidad=9))  # Error: inventario insuficiente
    operacion(14, "Reserva fallida: servicio no disponible", lambda: (
        portatil.cambiar_disponibilidad(False),  # Desactiva el servicio
        sistema.crear_reserva(ana, portatil, 4, cantidad=2))[1])  # Intenta reservarlo y falla
    operacion(15, "Reserva fallida: cliente inexistente (None)", lambda: sistema.crear_reserva(
        None, asesoria, 1))  # Error: el cliente no se registró

    # --- Operaciones sobre el estado de las reservas ---
    def cancelar_y_reintentar():  # Prueba de operaciones no permitidas
        reserva = sistema.crear_reserva(ana, asesoria, 1, procesar=False, nivel="basico")  # Reserva confirmada
        reserva.cancelar()  # La cancela
        print(f"  ✓ {reserva}")  # Muestra el estado cancelado
        try:  # Intenta procesar una reserva cancelada
            reserva.procesar()  # Esto no está permitido
        except OperacionNoPermitidaError as error:  # Captura el error
            registrar_log("WARNING", f"Operación bloqueada: {error}")  # Lo registra
            print(f"  ✗ Operación bloqueada: {error}")  # Lo muestra

    operacion(16, "Cancelar una reserva e intentar procesarla", cancelar_y_reintentar)  # Ejecuta la prueba

    def calculo_inconsistente():  # Prueba de un cálculo inconsistente
        reserva = sistema.crear_reserva(luis, sala, 2, procesar=False, asistentes=4)  # Reserva confirmada
        try:  # Intenta procesarla con un descuento imposible
            reserva.procesar(descuento=1.5)  # Descuento del 150 %
        except ReservaInvalidaError as error:  # Captura el error encadenado
            registrar_log("ERROR", f"{error} | Causa: {error.__cause__}")  # Lo registra con la causa
            print(f"  ✗ {error} | Causa: {error.__cause__}")  # Lo muestra

    operacion(17, "Procesar reserva con descuento imposible (150 %)", calculo_inconsistente)  # Ejecuta la prueba

    # --- Variantes del método sobrecargado ---
    def variantes_costo():  # Muestra las variantes de calcular_costo
        print(f"  Costo base 4 h:            ${asesoria.calcular_costo(4):,.2f}")  # Sin impuesto ni descuento
        print(f"  Con IVA:                   ${asesoria.calcular_costo(4, impuesto=IVA):,.2f}")  # Con impuesto
        print(f"  Con 15 % de descuento:     ${asesoria.calcular_costo(4, descuento=0.15):,.2f}")  # Con descuento
        print(f"  IVA + descuento + experto: "  # Con todo
              f"${asesoria.calcular_costo(4, IVA, 0.15, nivel='experto'):,.2f}")  # Variante completa

    operacion(18, "Variantes del cálculo de costos (sobrecarga)", variantes_costo)  # Ejecuta la prueba

    # --- Resumen ---
    print("\n" + "=" * 70)  # Línea decorativa
    print(" RESUMEN")  # Título del resumen
    print("=" * 70)  # Línea decorativa
    print(f"Clientes registrados: {len(sistema.clientes)}")  # Cantidad de clientes
    print(f"Servicios creados:    {len(sistema.servicios)}")  # Cantidad de servicios
    print(f"Reservas creadas:     {len(sistema.reservas)}")  # Cantidad de reservas
    for reserva in sistema.reservas:  # Recorre las reservas
        print(f"  - {reserva}")  # Muestra cada una
    print(f"\nTodos los eventos y errores quedaron en el archivo '{ARCHIVO_LOG}'.")  # Aviso final
    registrar_log("INFO", "===== Fin de la simulación: el sistema terminó sin interrupciones =====")  # Fin


if __name__ == "__main__":  # Solo se ejecuta si el archivo se corre directamente
    main()  # Llama a la función principal
