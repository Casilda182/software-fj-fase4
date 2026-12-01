# Software FJ – Sistema Integral de Gestión de Clientes, Servicios y Reservas

**Curso:** Programación (213023) – Universidad Nacional Abierta y a Distancia (UNAD)
**Actividad:** Fase 4 – Componente práctico – Prácticas simuladas

## Descripción

Aplicación en Python, orientada a objetos y **sin base de datos**, que gestiona los clientes, servicios y reservas de la empresa Software FJ: reserva de salas, alquiler de equipos y asesorías especializadas. Toda la información se maneja con objetos y listas en memoria; el único archivo que se escribe es el registro de eventos y errores (`software_fj.log`).

Además de lo que pide el Anexo 3, el sistema incluye:

- Agenda por fecha y hora, con control de choques de horario y del cupo de equipos.
- Multa del 20 % por cancelar con menos de 24 horas de anticipación.
- Facturas numeradas con subtotal, descuento, IVA y total.
- Descuento automático del 10 % para clientes frecuentes (desde la cuarta reserva pagada).
- Reporte de ingresos por tipo de servicio, multas y reservas por estado.
- Ventana gráfica en Tkinter y 30 pruebas automáticas.

## Archivos

| Archivo | Contenido |
|---|---|
| `software_fj.py` | Núcleo del sistema: clases, excepciones, log y simulación de 27 operaciones |
| `interfaz_software_fj.py` | Ventana gráfica (Tkinter) con pestañas de clientes, servicios, reservas, reportes y log |
| `test_software_fj.py` | 30 pruebas automáticas con `unittest` |
| `salida_ejecucion.txt` | Resultado de ejecutar la simulación |
| `resultado_pruebas.txt` | Resultado de ejecutar las pruebas |

Todas las líneas de código están documentadas con comentarios.

## Cómo ejecutarlo

Se necesita Python 3.8 o superior. No hay que instalar librerías externas.

```bash
python software_fj.py                       # Simulación de 27 operaciones en consola
python interfaz_software_fj.py              # Ventana gráfica
python -m unittest -v test_software_fj.py   # Pruebas automáticas
```

## Estructura del código

| Elemento | Qué demuestra |
|---|---|
| `EntidadSistema` | Clase abstracta general con identificadores por tipo (C-001, S-001, R-001) |
| `Cliente` | Encapsulación: atributos privados validados con propiedades |
| `Servicio` | Clase abstracta con métodos abstractos |
| `ReservaSala`, `AlquilerEquipo`, `AsesoriaEspecializada` | Herencia y polimorfismo: cada una sobrescribe la validación, el costo y el detalle |
| `Servicio.calcular_costo()` | Sobrecarga con parámetros opcionales (base, con impuesto, con descuento o con ambos) |
| `Servicio.cotizar()` | Sobrecarga por tipo de dato con `singledispatchmethod` (horas, `timedelta` o intervalo de fechas) |
| `Reserva` | Confirmación, cobro con factura y cancelación con multa |
| `SistemaSoftwareFJ` | Listas internas, choques de horario, búsquedas y reportes |
| `registrar_log()` | Archivo de logs con `try/except/finally` y aviso en vivo a la ventana gráfica |

## Manejo de excepciones

- Ocho excepciones propias que heredan de la excepción base `ErrorSoftwareFJ`: `DatosInvalidosError`, `ParametroFaltanteError`, `ServicioNoDisponibleError`, `ReservaInvalidaError`, `ConflictoHorarioError`, `OperacionNoPermitidaError`, `CalculoInconsistenteError` y `EntidadNoEncontradaError`.
- Bloques `try/except`, `try/except/else` y `try/except/finally`.
- Encadenamiento con `raise ... from error`; el log y la ventana muestran la causa original.
- Ningún error detiene la aplicación, ni en la consola ni en la ventana gráfica.
