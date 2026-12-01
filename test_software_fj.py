# -*- coding: utf-8 -*-
# =============================================================================
# Pruebas automáticas del sistema Software FJ (unittest, biblioteca estándar)
# Curso: Programación (213023) - UNAD - Fase 4: Componente práctico
# Ejecución: python -m unittest -v test_software_fj.py
# Cada prueba comprueba una regla del negocio o una excepción del Anexo 3.
# =============================================================================

import os  # Para borrar el archivo de log de pruebas
import tempfile  # Para crear una carpeta temporal donde guardar el log de pruebas
import unittest  # Marco de pruebas de la biblioteca estándar
from datetime import datetime, timedelta  # Fechas para las reservas de prueba
import software_fj as fj  # Módulo que se va a probar

AHORA = datetime(2026, 12, 1, 8, 0)  # Fecha fija de referencia para que las pruebas sean repetibles


class BaseSoftwareFJ(unittest.TestCase):  # Clase base con la preparación común de todas las pruebas
    """Prepara un sistema limpio y un log temporal antes de cada prueba."""  # Documentación

    def setUp(self):  # Se ejecuta antes de cada prueba
        self.carpeta = tempfile.mkdtemp()  # Carpeta temporal
        self.log_original = fj.ARCHIVO_LOG  # Guarda el nombre real del log
        fj.ARCHIVO_LOG = os.path.join(self.carpeta, "pruebas.log")  # Las pruebas escriben en otro archivo
        fj.EntidadSistema.reiniciar_contadores()  # Los IDs empiezan en 001
        self.sistema = fj.SistemaSoftwareFJ()  # Sistema vacío
        self.ana = self.sistema.registrar_cliente("Ana Gómez", "1032456789", "ana@correo.com", "3104567890")  # Cliente
        self.sala = self.sistema.agregar_servicio(fj.ReservaSala, "Sala A", 80000, capacidad=10)  # Sala
        self.equipo = self.sistema.agregar_servicio(fj.AlquilerEquipo, "Portátil", 15000, unidades_disponibles=5)  # Equipos
        self.asesoria = self.sistema.agregar_servicio(fj.AsesoriaEspecializada, "Cloud", 120000, area="Nube")  # Asesoría

    def tearDown(self):  # Se ejecuta después de cada prueba
        fj.ARCHIVO_LOG = self.log_original  # Restaura el nombre real del log
        fj.OYENTES_LOG.clear()  # Quita los oyentes que haya dejado la prueba

    def reservar(self, servicio, dia, hora, horas, **extra):  # Atajo para crear una reserva de prueba
        return self.sistema.crear_reserva(self.ana, servicio, datetime(2026, 12, dia, hora), horas,  # Crea
                                          ahora=AHORA, **extra)  # Con la fecha fija de referencia


class TestCliente(BaseSoftwareFJ):  # Pruebas de la clase Cliente
    def test_cliente_valido(self):  # Un cliente correcto queda registrado
        self.assertEqual(self.ana.id, "C-001")  # Recibe el primer ID
        self.assertEqual(len(self.sistema.clientes), 1)  # Está en la lista

    def test_correo_invalido(self):  # Correo sin @
        with self.assertRaises(fj.DatosInvalidosError):  # Debe lanzar DatosInvalidosError
            self.sistema.registrar_cliente("Luis Pérez", "79856321", "luis-correo.com", "3157894561")  # Correo malo

    def test_nombre_vacio(self):  # Nombre vacío
        with self.assertRaises(fj.ParametroFaltanteError):  # Debe lanzar ParametroFaltanteError
            fj.Cliente("", "79856321", "luis@correo.com", "3157894561")  # Sin nombre

    def test_documento_y_telefono_invalidos(self):  # Documento corto y teléfono que no es celular
        with self.assertRaises(fj.DatosInvalidosError):  # Documento de 3 dígitos
            fj.Cliente("Luis Pérez", "123", "luis@correo.com", "3157894561")  # Documento malo
        with self.assertRaises(fj.DatosInvalidosError):  # Teléfono fijo
            fj.Cliente("Luis Pérez", "79856321", "luis@correo.com", "6012345678")  # No empieza por 3

    def test_documento_repetido(self):  # No se permiten dos clientes con el mismo documento
        with self.assertRaises(fj.DatosInvalidosError):  # Debe rechazarlo
            self.sistema.registrar_cliente("Otra Ana", "1032456789", "otra@correo.com", "3001234567")  # Repetido

    def test_encapsulacion(self):  # Los datos personales son privados
        self.assertFalse(hasattr(self.ana, "__documento"))  # No se accede directamente al atributo privado
        with self.assertRaises(fj.DatosInvalidosError):  # El setter valida incluso después de crear el cliente
            self.ana.correo = "correo-malo"  # Intento de asignar un correo inválido

    def test_id_no_se_gasta_con_datos_invalidos(self):  # Un registro fallido no consume un ID
        with self.assertRaises(fj.ErrorSoftwareFJ):  # Registro inválido
            self.sistema.registrar_cliente("X", "1", "x", "1")  # Datos malos
        luis = self.sistema.registrar_cliente("Luis Pérez", "79856321", "luis@correo.com", "3157894561")  # Válido
        self.assertEqual(luis.id, "C-002")  # Sigue la numeración sin saltos


class TestServicios(BaseSoftwareFJ):  # Pruebas de los servicios
    def test_clase_abstracta_no_se_instancia(self):  # Servicio es abstracta
        with self.assertRaises(TypeError):  # Python no deja crear objetos de clases abstractas
            fj.Servicio("Genérico", 1000)  # Intento de instanciarla

    def test_tarifa_invalida(self):  # Tarifas negativas o de texto
        with self.assertRaises(fj.DatosInvalidosError):  # Tarifa negativa
            fj.ReservaSala("Sala X", -1, capacidad=4)  # Valor negativo
        with self.assertRaises(fj.DatosInvalidosError):  # Tarifa de texto
            fj.ReservaSala("Sala X", "mil", capacidad=4)  # Texto en lugar de número

    def test_faltan_datos_para_crear(self):  # Faltan argumentos al crear el servicio
        with self.assertRaises(fj.ParametroFaltanteError) as contexto:  # El sistema traduce el TypeError
            self.sistema.agregar_servicio(fj.AsesoriaEspecializada, "Sin área", 90000)  # Falta el área
        self.assertIsInstance(contexto.exception.__cause__, TypeError)  # Encadenamiento con el error original

    def test_polimorfismo_costo_base(self):  # Cada servicio calcula distinto con la misma llamada
        self.assertEqual(self.sala.costo_base(2, asistentes=5), 160000)  # 80000 × 2
        self.assertEqual(self.equipo.costo_base(2, cantidad=2), 70000)  # 15000 × 2 × 2 + seguro 2 × 5000
        self.assertEqual(self.asesoria.costo_base(2, nivel="experto"), 408000)  # 120000 × 2 × 1.7

    def test_recargo_jornada_larga(self):  # Las salas tienen recargo del 15 % después de 8 horas
        self.assertAlmostEqual(self.sala.costo_base(10, asistentes=5), 80000 * 10 * 1.15)  # Con recargo

    def test_sobrecarga_calcular_costo(self):  # Variantes por parámetros opcionales
        self.assertEqual(self.asesoria.calcular_costo(4), 480000)  # Costo base
        self.assertEqual(self.asesoria.calcular_costo(4, impuesto=fj.IVA), 571200)  # Con IVA
        self.assertEqual(self.asesoria.calcular_costo(4, descuento=0.15), 408000)  # Con descuento
        self.assertEqual(self.asesoria.calcular_costo(4, fj.IVA, 0.15), 485520)  # Con ambos

    def test_sobrecarga_cotizar_por_tipo(self):  # Variantes por tipo de argumento (singledispatchmethod)
        inicio = datetime(2026, 12, 2, 8)  # Inicio del intervalo
        por_horas = self.asesoria.cotizar(4)  # Versión int
        self.assertEqual(self.asesoria.cotizar(4.0), por_horas)  # Versión float
        self.assertEqual(self.asesoria.cotizar(timedelta(hours=4)), por_horas)  # Versión timedelta
        self.assertEqual(self.asesoria.cotizar((inicio, inicio + timedelta(hours=4))), por_horas)  # Versión tuple
        with self.assertRaises(fj.DatosInvalidosError):  # Un tipo no registrado
            self.asesoria.cotizar("cuatro horas")  # Texto

    def test_calculo_inconsistente(self):  # Descuentos o impuestos fuera de rango
        with self.assertRaises(fj.CalculoInconsistenteError):  # Descuento del 150 %
            self.sala.calcular_costo(2, descuento=1.5, asistentes=3)  # Valor imposible
        with self.assertRaises(fj.CalculoInconsistenteError):  # Impuesto negativo
            self.sala.calcular_costo(2, impuesto=-0.1, asistentes=3)  # Valor imposible

    def test_parametros_invalidos(self):  # Validaciones propias de cada servicio
        with self.assertRaises(fj.DatosInvalidosError):  # Nivel que no existe
            self.asesoria.validar_parametros(2, nivel="maestro")  # Nivel desconocido
        with self.assertRaises(fj.ServicioNoDisponibleError):  # Más equipos que el inventario
            self.equipo.validar_parametros(2, cantidad=9)  # Solo hay 5
        with self.assertRaises(fj.DatosInvalidosError):  # Duración fuera de rango
            self.asesoria.validar_parametros(9)  # Máximo 8 h


class TestReservas(BaseSoftwareFJ):  # Pruebas de las reservas
    def test_flujo_completo_con_factura(self):  # Crear, confirmar, cobrar y facturar
        reserva = self.reservar(self.sala, 3, 9, 3, asistentes=8)  # Crea la reserva
        self.sistema.confirmar_reserva(reserva.id)  # La confirma
        total = self.sistema.procesar_reserva(reserva.id)  # La cobra
        self.assertEqual(total, 285600)  # 240000 + 19 % de IVA
        self.assertEqual(reserva.estado, fj.Reserva.PROCESADA)  # Queda pagada
        self.assertIn("F-0001", reserva.generar_factura())  # Tiene número de factura

    def test_choque_de_horario(self):  # La sala no se puede reservar dos veces a la misma hora
        self.reservar(self.sala, 3, 9, 3, asistentes=8)  # De 9:00 a 12:00
        with self.assertRaises(fj.ConflictoHorarioError):  # 11:00 se cruza
            self.reservar(self.sala, 3, 11, 2, asistentes=4)  # De 11:00 a 13:00
        self.reservar(self.sala, 3, 12, 2, asistentes=4)  # De 12:00 a 14:00 sí se puede

    def test_cupo_de_equipos(self):  # Varios alquileres a la vez mientras haya inventario
        self.reservar(self.equipo, 4, 8, 5, cantidad=3)  # Ocupa 3 de 5
        self.reservar(self.equipo, 4, 9, 2, cantidad=2)  # Ocupa los 2 restantes
        with self.assertRaises(fj.ConflictoHorarioError):  # Ya no queda ninguno
            self.reservar(self.equipo, 4, 10, 1, cantidad=1)  # Pide uno más

    def test_capacidad_superada_encadenada(self):  # Error encadenado al superar la capacidad
        with self.assertRaises(fj.ReservaInvalidaError) as contexto:  # Error de la reserva
            self.reservar(self.sala, 5, 9, 2, asistentes=25)  # 25 personas en una sala de 10
        self.assertIsInstance(contexto.exception.__cause__, fj.DatosInvalidosError)  # Causa original

    def test_fecha_pasada_y_servicio_inactivo(self):  # Otras reservas rechazadas
        with self.assertRaises(fj.ReservaInvalidaError):  # Fecha anterior a "ahora"
            self.sistema.crear_reserva(self.ana, self.sala, datetime(2026, 11, 1, 9), 2, ahora=AHORA, asistentes=2)  # 1 de noviembre
        self.sala.cambiar_disponibilidad(False)  # Desactiva la sala
        with self.assertRaises(fj.ServicioNoDisponibleError):  # Servicio inactivo
            self.reservar(self.sala, 6, 9, 2, asistentes=2)  # Intento de reserva

    def test_cancelacion_con_y_sin_multa(self):  # Multa del 20 % con menos de 24 h
        tarde = self.reservar(self.asesoria, 1, 14, 2, nivel="experto")  # Seis horas después de AHORA
        self.assertEqual(self.sistema.cancelar_reserva(tarde.id, ahora=AHORA), 81600)  # 20 % de 408000
        temprano = self.reservar(self.asesoria, 10, 14, 2)  # Nueve días después
        self.assertEqual(self.sistema.cancelar_reserva(temprano.id, ahora=AHORA), 0)  # Sin multa

    def test_operaciones_no_permitidas(self):  # Acciones que el estado no permite
        reserva = self.reservar(self.sala, 3, 9, 2, asistentes=4)  # Reserva pendiente
        with self.assertRaises(fj.OperacionNoPermitidaError):  # Cobrar sin confirmar
            self.sistema.procesar_reserva(reserva.id)  # No está confirmada
        self.sistema.confirmar_reserva(reserva.id)  # La confirma
        self.sistema.procesar_reserva(reserva.id)  # La cobra
        with self.assertRaises(fj.OperacionNoPermitidaError):  # Cancelar algo ya cobrado
            self.sistema.cancelar_reserva(reserva.id, ahora=AHORA)  # Ya está pagada

    def test_descuento_invalido_no_cambia_estado(self):  # Si el cobro falla, la reserva sigue confirmada
        reserva = self.reservar(self.sala, 3, 9, 2, asistentes=4)  # Reserva
        self.sistema.confirmar_reserva(reserva.id)  # Confirmada
        with self.assertRaises(fj.ReservaInvalidaError) as contexto:  # Descuento imposible
            self.sistema.procesar_reserva(reserva.id, descuento=1.5)  # 150 %
        self.assertIsInstance(contexto.exception.__cause__, fj.CalculoInconsistenteError)  # Causa encadenada
        self.assertEqual(reserva.estado, fj.Reserva.CONFIRMADA)  # El estado no cambió

    def test_cliente_frecuente(self):  # Descuento automático desde la cuarta reserva pagada
        for dia in (8, 9, 10, 11):  # Cuatro reservas
            reserva = self.reservar(self.asesoria, dia, 10, 1)  # Una hora de asesoría básica
            self.sistema.confirmar_reserva(reserva.id)  # Confirmada
            self.sistema.procesar_reserva(reserva.id)  # Pagada
        self.assertTrue(self.ana.es_frecuente)  # Ya es frecuente
        self.assertEqual(reserva.factura["porcentaje_descuento"], fj.DESCUENTO_FRECUENTE)  # La cuarta tiene 10 %

    def test_busquedas_inexistentes(self):  # Buscar algo que no existe
        with self.assertRaises(fj.EntidadNoEncontradaError):  # Cliente inexistente
            self.sistema.buscar_cliente("99999999")  # Documento que no existe
        with self.assertRaises(fj.EntidadNoEncontradaError):  # Reserva inexistente
            self.sistema.confirmar_reserva("R-999")  # ID que no existe

    def test_reporte(self):  # El reporte suma ingresos y multas
        reserva = self.reservar(self.sala, 3, 9, 3, asistentes=8)  # Reserva
        self.sistema.confirmar_reserva(reserva.id)  # Confirmada
        self.sistema.procesar_reserva(reserva.id)  # Pagada
        datos = self.sistema.reporte()  # Calcula el reporte
        self.assertEqual(datos["ingresos"], 285600)  # Ingreso de la reserva
        self.assertEqual(datos["ingresos_por_tipo"]["Sala"], 285600)  # Agrupado por tipo


class TestLogYSimulacion(BaseSoftwareFJ):  # Pruebas del log y de la simulación completa
    def test_log_y_oyentes(self):  # El log se escribe y avisa a los oyentes
        recibidas = []  # Líneas que recibe el oyente
        fj.OYENTES_LOG.append(recibidas.append)  # Suscribe el oyente
        fj.registrar_log("INFO", "prueba de log")  # Registra un evento
        with open(fj.ARCHIVO_LOG, encoding="utf-8") as archivo:  # Abre el log de pruebas
            self.assertIn("prueba de log", archivo.read())  # El evento quedó escrito
        self.assertTrue(recibidas[-1].endswith("prueba de log"))  # El oyente lo recibió

    def test_oyente_con_error_se_retira(self):  # Un oyente que falla no detiene el sistema
        def oyente_malo(_linea):  # Oyente que siempre falla
            raise RuntimeError("falla")  # Error intencional
        fj.OYENTES_LOG.append(oyente_malo)  # Lo suscribe
        fj.registrar_log("INFO", "evento")  # No debe lanzar error
        self.assertNotIn(oyente_malo, fj.OYENTES_LOG)  # Se retiró solo

    def test_simulacion_completa(self):  # Las 27 operaciones se ejecutan sin detener el programa
        fj.EntidadSistema.reiniciar_contadores()  # IDs desde 001
        salida = []  # Texto que imprime la simulación
        sistema = fj.ejecutar_simulacion(salida=salida.append)  # Ejecuta la simulación
        operaciones = [linea for linea in salida if linea.startswith("\nOperación")]  # Títulos de operaciones
        self.assertEqual(len(operaciones), 27)  # Son 27 operaciones
        self.assertEqual(sistema.reporte()["reservas_por_estado"]["PROCESADA"], 5)  # Cinco reservas pagadas
        with open(fj.ARCHIVO_LOG, encoding="utf-8") as archivo:  # Abre el log
            self.assertNotIn("[CRITICAL]", archivo.read())  # No hubo errores inesperados


if __name__ == "__main__":  # Permite ejecutar el archivo directamente
    unittest.main(verbosity=2)  # Ejecuta todas las pruebas mostrando cada una
