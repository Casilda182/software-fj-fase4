# Software FJ – Sistema Integral de Gestión de Clientes, Servicios y Reservas

**Curso:** Programación (213023) – Universidad Nacional Abierta y a Distancia (UNAD)
**Actividad:** Fase 4 – Componente práctico – Prácticas simuladas

## Descripción

Aplicación en Python, orientada a objetos y **sin base de datos**, que gestiona los clientes, servicios y reservas de la empresa Software FJ (reserva de salas, alquiler de equipos y asesorías especializadas). Toda la información se maneja con objetos y listas en memoria; el único archivo que se escribe es el registro de eventos y errores (`software_fj.log`).

## Cómo ejecutarlo

Se necesita Python 3.8 o superior y no hay que instalar librerías externas.

```bash
python software_fj.py
```

Al ejecutarse, el programa simula 18 operaciones y crea el archivo `software_fj.log` con todos los eventos y errores.

## Estructura del código

| Elemento | Qué demuestra |
|---|---|
| `EntidadSistema` | Clase abstracta general (abstracción) |
| `Cliente` | Encapsulación con atributos privados, propiedades y validaciones |
| `Servicio` | Clase abstracta con métodos abstractos |
| `ReservaSala`, `AlquilerEquipo`, `AsesoriaEspecializada` | Herencia y polimorfismo (métodos sobrescritos para calcular el costo, describir el servicio y validar parámetros) |
| `Servicio.calcular_costo()` | Sobrecarga mediante parámetros opcionales (costo base, con impuesto, con descuento o con ambos) |
| `Reserva` | Confirmación, cancelación y procesamiento con control de estados |
| `SistemaSoftwareFJ` | Manejo de listas internas de clientes, servicios y reservas |
| 7 excepciones personalizadas | Jerarquía basada en `ErrorSoftwareFJ` |
| `registrar_log()` | Archivo de logs con `try/except/finally` |

## Manejo de excepciones

- Excepciones personalizadas: `DatosInvalidosError`, `ParametroFaltanteError`, `ServicioNoDisponibleError`, `ReservaInvalidaError`, `OperacionNoPermitidaError` y `CalculoInconsistenteError`.
- Bloques `try/except`, `try/except/else` y `try/except/finally`.
- Encadenamiento de excepciones con `raise ... from error`; el log muestra la causa original.
- Ningún error detiene la aplicación: cada operación se ejecuta de forma controlada.

## Operaciones simuladas

1. Registro de clientes válidos e inválidos (correo mal escrito, nombre vacío, documento repetido).
2. Creación correcta e incorrecta de servicios (por ejemplo, una tarifa negativa).
3. Reservas exitosas, con IVA y con descuento.
4. Reservas fallidas: capacidad superada, inventario insuficiente, servicio no disponible o cliente inexistente.
5. Operaciones no permitidas (procesar una reserva cancelada) y cálculos inconsistentes (un descuento del 150 %).
6. Variantes del cálculo de costos para demostrar la sobrecarga.
