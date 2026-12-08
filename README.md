# godoy-brandon-proyecto

API de un taller mecánico hecha con FastAPI y SQLite.

## Herramientas con las que se hizo

**Servidor (API)**

| Herramienta | Para qué se usó |
| --- | --- |
| Python 3.14 | Lenguaje de todo el servidor |
| FastAPI 0.162 | Rutas de la API y documentación automática en `/docs` |
| Uvicorn 0.54 | Servidor que ejecuta la API |
| Pydantic 2.14 | Validar los datos que entran y salen |
| SQLite | Base de datos (`taller.db`), con `crear_bd.sql` y las migraciones de la carpeta `migraciones` |
| PyJWT 2.15 | Tokens de inicio de sesión |
| python-multipart 0.0.33 | Leer el formulario de inicio de sesión |
| Biblioteca estándar de Python | Contraseñas cifradas (`hashlib`, `hmac`), correo (`smtplib`), PDF y Excel hechos a mano (`zipfile`, `xml`) |

**Interfaz web**

| Herramienta | Para qué se usó |
| --- | --- |
| HTML, CSS y JavaScript sin frameworks | Toda la página de la carpeta `frontend` |
| Íconos SVG propios | Íconos del menú, los estados y los botones |
| Google Fonts (Manrope y JetBrains Mono) | Tipografía |

**Pruebas y revisión**

| Herramienta | Para qué se usó |
| --- | --- |
| pytest 9.2 | Pruebas automáticas de la carpeta `tests` |
| httpx 0.28 | Cliente que usan las pruebas para llamar a la API |
| pyflakes | Buscar errores y código sin usar en Python |
| Node.js | Revisar que `app.js` no tenga errores de sintaxis |

**Trabajo y entrega**

| Herramienta | Para qué se usó |
| --- | --- |
| Git y GitHub | Control de versiones y repositorio del proyecto |
| PowerShell | Crear el entorno, instalar dependencias y arrancar la API |
| Diagramas ER y UML | Diseño de la base y de las clases (carpeta `Diagrama ER y UML`) |

## Cómo ejecutarla (PowerShell)

1. Crea el entorno virtual e instala las dependencias:

   ```powershell
   python -m venv venv
   venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Inicia la API. La primera vez crea `taller.db` a partir de `crear_bd.sql` y la clave secreta que firma los tokens:

   ```powershell
   uvicorn main:app --reload
   ```

   Si el puerto 8000 está ocupado por otra API, agrega `--port 8001` y usa ese número en las direcciones.

   La clave se guarda en el archivo `.clave_secreta`, que Git ignora para que nunca se suba. Si lo borras se crea una nueva y los tokens anteriores dejan de servir. En un servidor real se puede usar la variable de entorno `TALLER_CLAVE_SECRETA` en su lugar.

3. Abre http://127.0.0.1:8000 e inicia sesión con una de las cuentas de la empresa (abajo).

   La documentación de la API queda en http://127.0.0.1:8000/docs. Ahí usa el botón **Authorize** con una de esas cuentas.

Si ya tenías una `taller.db` de antes, la API la actualiza sola al arrancar sin borrar tus datos. Las cuentas que ya existían quedan como administrador.

## Cuentas y roles

No hay registro público: las cuentas las entrega la empresa. La primera vez se crean estas cuatro:

| Usuario | Contraseña | Rol | Qué puede hacer |
|---|---|---|---|
| `admin` | `Admin2026!` | Administración | Todo: además edita y elimina clientes y vehículos, anula pagos y crea o elimina cuentas |
| `recepcion` | `Recepcion2026!` | Recepción | Registra clientes y vehículos (no los edita ni elimina), y maneja mecánicos, repuestos, proyectos, cobros y mensajes |
| `mecanico` | `Mecanico2026!` | Mecánico | Solo su área: sus trabajos, sus reportes y su perfil |
| `auxiliar` | `Auxiliar2026!` | Auxiliar de operaciones y traslado | Solo su área: bandeja de trabajos nuevos y sus trabajos (llevar piezas, recibir producto, traer y llevar vehículos) |

**Cambie estas contraseñas** después de entrar (`POST /auth/cambiar-password`, o desde «Mi perfil» en el caso del mecánico). La cuenta `mecanico` queda vinculada al primer mecánico activo. Para otros mecánicos, el administrador crea una cuenta en **Cuentas** y elige su ficha.

## Área del mecánico

El mecánico entra a una interfaz limitada, sin precios ni datos de contacto de los clientes:

- **Mis trabajos:** los vehículos que le asignó recepción, como líder o como parte del equipo. Cada proyecto muestra su descripción (el auto, lo que tiene y las indicaciones del cliente) y los **problemas que surgieron**: los avisos que el equipo mandó a recepción mientras trabajaba (por ejemplo, «falta un repuesto»).
- **Bandeja:** arriba los mensajes nuevos y abajo el **historial** de toda la conversación con recepción (lo que recibió y lo que envió). Ahí llegan los mensajes de recepción (por ejemplo, «Material enviado» cuando aceptan una petición) y los reportes que el líder hizo sobre él, con lo que decidió recepción. Mientras tenga un proyecto activo puede **escribir a recepción** para pedir cosas o avisar algo; sin proyecto activo el botón queda bloqueado.
- **Reportes:** informa fallas de equipo o herramientas, falta de repuestos, problemas de seguridad u otros. También llegan a recepción.
- **Mi perfil:** sus datos personales, sus números, su historial de créditos y el cambio de contraseña.

### Equipo y líder del trabajo

Recepción arma el equipo de cada orden: elige el **líder del trabajo** (se sugiere el de más créditos, pero lo elige a mano) y los demás mecánicos que lo acompañan. Dentro de cada trabajo hay una sección **Equipo** con todos sus miembros y la tarea de cada uno. Cada acompañante recibe en su **Bandeja** un mensaje con el líder que le tocó, para que se dirija con él (si recepción cambia al líder, el aviso le llega de nuevo). Los mecánicos marcados como **solo ayudante** entran a cualquier equipo, pero nunca aparecen entre los líderes.

El líder administra ese trabajo, y solo ese, mientras está «recibido» o «en reparación»:

- Asigna una tarea a cada miembro y califica su trabajo.
- Reporta a un miembro si hace falta. El reporte se queda dentro del trabajo (no en la sección Reportes) y le llega a recepción. Al resolverlo, recepción decide cuántos créditos bajarle al reportado (enteros, de 0 a 100) y el reporte le llega a la bandeja del reportado.
- Es el único que empieza la reparación y la marca como lista. Para marcarla lista debe haber calificado a todo el equipo.

Al marcar el trabajo como listo, el líder pierde estos permisos. Los miembros pueden ser de menor nivel que el auto, para que aprendan junto al líder; el líder sí debe tener el nivel.

### Créditos (fama) y niveles

Cuando el líder culmina un proyecto, recepción lo califica en **Puntuaciones**, antes o después de entregar el vehículo: la entrega no depende de la calificación. El líder gana o pierde los créditos de esa calificación. Cada acompañante recibe la mitad según la calificación de recepción y la otra mitad según lo calificó su líder. Los autos más valiosos valen más:

| Calificación | Significa | Gama baja | Gama media | Gama de lujo |
|---|---|---|---|---|
| Excelente | Quedó perfecto y a tiempo | +20 | +30 | +40 |
| Bueno | Cumplió con lo esperado | +10 | +15 | +20 |
| Con fallas | Quedaron detalles o hubo retrasos | -10 | -15 | -20 |
| Requiere retrabajo | Salió mal y hay que volver a repararlo | -25 | -37 | -50 |

Los créditos nunca bajan de 0. Con más créditos el mecánico sube de nivel y puede recibir mejores autos:

| Nivel | Desde | Autos que puede trabajar |
|---|---|---|
| Aprendiz | 0 | Gama baja |
| Técnico | 100 | Gama baja y media |
| Maestro | 250 | Todas, hasta la gama de lujo |

Por ejemplo, en un auto de gama baja que recepción califica «Bueno» (+10), un acompañante que su líder calificó «Excelente» (+20) gana (10 + 20) / 2 = 15.

Recepción no puede poner como líder a un mecánico con menos nivel que la gama del auto. Si baja de nivel, conserva los trabajos que ya tenía. Las reglas están en `creditos.py`.

### Gama y clase de cada auto

Cada vehículo tiene una **clase de auto**: mecánico (de cambios), automático, semiautomático (CVT o doble embrague), eléctrico o híbrido. Su **gama** (baja, media o de lujo) no se elige a mano: `gamas.py` la calcula con los datos del auto.

1. **Marca:** las de lujo (BMW, Mercedes-Benz, Audi, Lexus, Porsche, Tesla…) siempre son de gama de lujo.
2. **Modelo:** en las demás marcas, algunos modelos suben de gama. Land Cruiser, Prado o Patrol son de lujo. Camionetas y sedanes medianos (Hilux, RAV4, CR-V, Tucson, Camry…) son de gama media. El resto es de gama baja.
3. **Clase:** un eléctrico o híbrido de gama baja sube a gama media.
4. **Años:** con más de 15 años baja un escalón. Uno de marca de lujo nunca baja de gama media.

Mientras se llena el formulario se ve la gama que tendrá el auto y por qué. Al arrancar, la API recalcula la gama de todos los autos, porque cambia con los años. Donde aparece un auto (tablero, tarjetas, cobros, el asistente o el PDF) se muestran su gama y su clase.

**Disponibilidad:** un mecánico trabaja en un solo proyecto activo («recibido» o «en reparación») a la vez. Al armar un proyecto, los que ya están en otro aparecen como **No disponible (proyecto #N)** y la API no deja asignarlos. Al culminar su proyecto vuelven a estar disponibles.

Además, desde cada trabajo cualquier miembro del equipo puede **pedir material** al almacén (repuesto, cantidad y para qué). Ve si su petición está pendiente, enviada o rechazada.

## Área del auxiliar de operaciones y traslado

Los auxiliares reciben los productos nuevos, llevan las piezas a los talleres y traen o llevan los vehículos:

- **Bandeja:** los trabajos nuevos. Los que recepción les asigna y las piezas que se aprueban (se crean solas al aceptar una petición de material). Una tarea sin auxiliar asignado la toma el primero que la acepte.
- **Pedidos:** lo que viene en camino de los proveedores; al llegar, el ayudante **confirma que llegó** y el producto entra al almacén.
- **Reportes y avisos:** para mantener al tanto a la administración (por ejemplo, producto dañado o una falla en la bodega).
- En la **Bandeja**, además de los trabajos nuevos, está la **mensajería con recepción**. Recepción tiene en su Bandeja → Mensajes dos partes: **Mecánicos** y **Ayudantes**. Un ayudante con un traslado en curso aparece como **«No disponible»** al asignar otro.
- **Trabajos:** lo que aceptaron. Al terminar marcan **Realizado** (con una nota opcional) y queda en su historial. Si era «Recibir producto», la cantidad entra sola al almacén.

## Copias en PDF de reportes y cobros

Cada reporte que se envía (de un mecánico o de un líder sobre su equipo) guarda en ese momento una **copia en PDF** junto al reporte: título, tipo, quién lo envió, fecha, proyecto y descripción. El mecánico la abre desde «Mis reportes», recepción desde la Bandeja y la administración la tiene archivada en **Administración**. Igual con los cobros: cada **pago, anticipo y venta** guarda su **factura del SAR en PDF** (ver «Facturación según el SAR» abajo). Se abre con «Comprobante» en Ver pagos, Ventas, Anticipos y Movimientos, y la administración tiene el archivo completo con la **nota del sistema** de cada cobro. Los PDF se generan con `pdf.py`, sin librerías externas.

## Facturación según el SAR

Cada **pago, anticipo y venta** sale con una factura que cumple lo que pide el SAR (Servicio de Administración de Rentas de Honduras):

| En la factura | Cómo lo hace el sistema |
|---|---|
| **Número correlativo** | `000-001-01-00000001`: establecimiento, punto de emisión, tipo de documento (01 = factura) y correlativo de 8 dígitos. Sale del talonario vigente, sin saltos ni repetidos (si dos cajas cobran a la vez, solo una toma cada número). |
| **CAI, rango y fecha límite** | El Código de Autorización de Impresión, el rango autorizado (del … al …) y la fecha límite de emisión. Sin un CAI vigente (vencido o con el rango agotado) el sistema no deja cobrar. |
| **Datos del emisor** | Razón social, RTN, dirección, teléfono y correo del taller. |
| **Datos del cliente** | Nombre, identidad y **RTN** si lo pide (14 dígitos); sin RTN sale «Consumidor final». También los campos de orden de compra exenta, constancia de exonerado y registro SAG. |
| **Impuestos** | Subtotal, descuentos y rebajas, importe exonerado, exento, **gravado 15 %** y 18 %, **ISV 15 %** y 18 % y total. Los precios del taller **ya incluyen el ISV**: la factura separa el importe gravado y el impuesto sin cambiar lo que paga el cliente. |
| **Total en letras** | «MIL DOSCIENTOS CINCUENTA LEMPIRAS CON 50/100». |
| **Leyendas** | «Original: Cliente · Copia: Obligado tributario emisor» y «La factura es beneficio de todos. ¡Exíjala!». |
| **Anulación** | Una factura no se borra: si se anula el pago queda marcada como **anulada**, con su número, para que el correlativo no tenga huecos. |

En **Facturación SAR** (solo administración) se ve el talonario vigente, cuántos números le quedan, los días de vigencia del CAI, el ISV del mes y todas las facturas por año, mes y semana. Con **Registrar CAI nuevo** se carga el siguiente talonario que autorice el SAR; el rango nuevo debe empezar después del último número usado. Al actualizar, los cobros que ya existían recibieron su número en orden de fecha.

> **Datos de ejemplo.** El RTN, la dirección, el correo y el CAI que trae el sistema son inventados para la clase. Antes de facturar de verdad, cambie `EMISOR` en `facturacion.py` por los datos del RTN del taller y registre el CAI real en Facturación SAR.

### Códigos de descuento

La administración crea códigos en **Códigos de descuento**: porcentaje (por ejemplo 10 %) o monto fijo (L 500), con fecha de vencimiento opcional; el sistema propone uno difícil de adivinar (`TG-7KQ2MX`). Recepción tiene ahí un apartado para **verificar** el código que trae el cliente. Para usarlo se escribe en el campo «Código de descuento» del pago, el anticipo, la venta o la entrega, y «Aplicar» muestra cuánto descuenta y ajusta el monto.

- Cada código se **canjea una sola vez**. Si ya se usó, el sistema no lo acepta y dice cuándo y en qué factura se usó; también avisa si venció o no existe.
- El porcentaje se calcula sobre el total del proyecto o de la venta, sin pasar del saldo. Un proyecto lleva un solo código.
- El descuento aparece en la factura («Descuentos y rebajas otorgados») y baja el total del proyecto.
- Si se anula el pago donde se usó, el código vuelve a quedar disponible.

## Área de recepción

Recepción (y administración) tiene más poder que los mecánicos:

| Sección | Qué hace |
|---|---|
| **Proyectos** | Proyectos de trabajo: vehículo, datos del cliente, problema, **indicaciones del cliente** (los mecánicos también las ven) y **fecha límite de entrega** (la que pide el cliente, o «No especificó»). Al elegir el vehículo, el formulario marca solo la **gama del auto** (baja, media o de lujo); si se toca una gama, la lista de vehículos muestra solo los de esa gama. Las tarjetas avisan si la entrega está cerca o vencida. El tablero es **de la semana**: cada columna (con su ícono) muestra 3 proyectos, primero los que hay que entregar antes, y **«+X proyectos»** abre la columna completa como **baraja de cartas** con una **cinta** abajo para subir cualquiera al frente. Los entregados se quedan hasta el domingo y luego pasan al **Historial**, por año, mes y **semana** (y por **década** cuando ya hay diez años). Debajo del tablero, **Retrasados e importantes** junta los proyectos vencidos y los que vencen en los próximos dos días. **Entregar vehículo** cobra en ese momento: ya pagado, solo se entrega; con abonos, se cobra lo que falta; sin pagos, se cobra todo (efectivo, tarjeta o transferencia). En todos los formularios, al completar un campo o con Enter el cursor pasa solo al siguiente. Los mecánicos se eligen en dos apartados con buscador: **Líder** y **Acompañantes**. Al abrir un proyecto se ven su costo, lo pagado, el saldo, los problemas que surgieron y un botón para mandar un mensaje a su equipo. |
| **Bandeja** | Recibe lo que mandan los mecánicos: **peticiones de material** («Aceptar y enviar» descuenta el material del almacén, lo agrega al proyecto, crea la tarea para que un auxiliar lo lleve al taller del mecánico y le manda «Producto enviado» con el botón **Recibido**; o rechazar con un motivo), **reportes** (en los del líder, recepción decide cuántos créditos bajar al reportado) y **avisos** (trabajo listo, problemas que surgieron). En **Mensajes**, arriba están los **mensajes nuevos** de los mecánicos (se responden o se marcan como leídos) y abajo el **historial**: una conversación por mecánico con todo lo enviado y recibido, del más viejo al más nuevo, con buscador y filtro (todos, recibidos o enviados). Nada se borra al leerlo. |
| **Cobros** | Total, pagado y saldo de cada proyecto. **Registrar pago** abre una ventana con tres opciones: **producto individual** (venta de un repuesto suelto del almacén), **trabajo de taller** (pago de un proyecto) o **pago anticipado**. Un trabajo **solo se cobra cuando está listo** (o ya entregado); mientras está «recibido» o «en reparación» solo acepta anticipos. Los **pagos anticipados** están en la pestaña **Anticipos** de Cobros: los adelantos registrados y los proyectos activos que todavía pueden recibir uno. La deuda corre desde que el trabajo quedó listo: al cumplir un mes sin pagar se marca **«1 mes de retraso»** (y así cada mes), la fila se resalta en rojo y aparece en **Pagos retrasados**, con los más atrasados primero. En **Historial por mes** los cobros quedan guardados por año y por mes (al pasar diciembre empieza un año nuevo). Las demás pestañas usan los mismos **desplegables por año, mes y semana** (cada mes se abre en sus semanas, de lunes a domingo), con el total de cada uno y la fecha y hora del último pago. Ese desplegable es el mismo en todo lo que se guarda: proyectos entregados, movimientos, puntuaciones, mensajes, avisos, reportes, traslados, entregas, pedidos y cierres de caja; lo pendiente queda siempre a la vista. Las listas largas (tarjetas de la Bandeja, semanas con muchos registros, tablas del almacén, clientes y vehículos, productos de un pedido) muestran los primeros y un botón **«+X reportes / productos / proyectos…»** para ver el resto; en la Bandeja, «Por atender» e «Historial» también se abren y se cierran. Un **buscador** filtra mientras se escribe en cualquier pestaña. Cada proyecto tiene su **factura en PDF** (ícono de factura): cliente, vehículo, diagnóstico, equipo, problemas que surgieron, repuestos, mano de obra, pagos y saldo. Al cobrar un trabajo no hay que elegir el tipo: si aún no está listo se registra como anticipo y, si ya está listo, como pago; se puede pagar el saldo completo, la mitad o abonar cualquier monto. En cada pago, anticipo o venta se piden los datos de quien paga (nombres, apellidos, identidad y correo opcional) y la forma de pago: con **tarjeta**, la marca, los últimos 4 dígitos, el titular y el número de autorización (nunca el número completo ni el código de seguridad); con **transferencia**, el banco y la referencia. Solo administración puede anular un pago. |
| **Historial de cobros** | Archivo de todos los cobros, cada uno con su **factura en PDF** (imprimir, ver o descargar). Los cobros se ven **por mes**; al terminar un mes el sistema lo archiva solo con sus totales, su PDF y su Excel, y al terminar diciembre archiva el **año completo** (si se anula un cobro archivado, su mes y su año se rehacen). Arriba, una **búsqueda global** encuentra un cobro en cualquier año por factura, cliente, identidad, placa, concepto, forma de pago, monto o fecha. Al registrar un cobro sale una ventana con la factura lista para **imprimir**. La factura es un documento interno: no sustituye a la factura fiscal del SAR. |
| **Proveedores** | Solo para la **administración** (recepción no ve esta sección). Los proveedores y los **pedidos de producto nuevo**: se escribe cada producto y su cantidad, y aparte, bloqueados, salen solos el **código, la tanda y el costo unitario** del proveedor (cada producto del almacén los guarda y se corrigen en Almacén), con el total de cada producto y abajo el **total a pagar**. El pedido se **paga al encargarlo**, directo con el **dinero de la empresa** (un pedido pagado ya no se cancela), y después se elige si se **imprime el comprobante** o no; el comprobante lleva la firma de quien hizo el pedido (el nombre de su cuenta) y queda guardado en el pedido. Solo los productos nuevos esperan la **factura del proveedor** para su tanda y costo, y ese pedido se paga solo cuando se registra. Cada mes del historial tiene su total y un **Excel de todo lo comprado**. Los pagos a proveedores no entran en el cierre de caja. Cada pedido pasa por *pedido → en camino* (se anota cuándo llega; el transporte lo maneja el proveedor) *→ recibido*: solo la administración marca **Recibido**, y el producto entra al almacén (los nuevos se crean). Si algo llegó dañado, la administración lo reporta (se descuenta del almacén). El pedido y cada daño guardan su **PDF** (la «factura» con el camión) en el **historial de pedidos**, que tiene buscador. Los botones de correo abren el mensaje para el proveedor con el correo del taller en copia. |
| **Traslados** | Traslados de **material** (piezas para los mecánicos y mercadería) y de **autos** (traerlos al taller o llevarlos al cliente), en pestañas separadas y filtrados por asignar, en curso o realizados. Los hacen los auxiliares: **Nueva tarea** para traer un vehículo al taller, llevarlo al cliente, recibir producto del proveedor u otra cosa, asignada a un auxiliar o a cualquiera. Pestañas por aceptar, en curso y realizadas, y **Entregas de material**: quién llevó cada pieza y cuándo el mecánico la marcó **Recibido**. |
| **Talleres** | Los talleres **del edificio** (todos en el mismo lugar, sin dirección) y los **talleres de afuera** (rectificadoras, pintura…, con su dirección), con teléfono, encargado, horario y capacidad. Pestañas para ver unos u otros. Cada mecánico se asocia a un taller; ahí le llevan las piezas. |
| **Gráficas** | Cada gráfica muestra **un mes** a la vez, con flechas para ir al mes anterior o al siguiente: «Proyectos por estado» en el Resumen (los proyectos que entraron ese mes) y «Mis números» del mecánico (sus trabajos y calificaciones del mes). |
| **Pagos al personal** | Solo para la **administración**. La planilla de cada mes: a cada empleado (mecánicos, ayudantes, recepción, auxiliares y administración) se le calcula su **sueldo base**, su **comisión** y los descuentos de **IHSS (3.5 %)** y **RAP (1.5 %)**, y se le paga una vez por mes (efectivo, transferencia o cheque, con bono opcional). Cada pago guarda su **boleta en PDF**, y el mes completo se baja en **Excel** o **PDF**. Sueldos base: administración L 25,000, recepción L 14,000, auxiliar L 12,000, mecánico Aprendiz L 11,000, Técnico L 14,500, Maestro L 18,000 y solo ayudante L 10,000. Comisiones: el mecánico gana el **12 %** de la mano de obra de los proyectos entregados en el mes que dirigió y el **6 %** de los que acompañó; recepción, el **1 %** de lo que cobró en el mes; el auxiliar, L 100 por cada traslado o entrega terminada. La tabla agrupa al personal por **rango de trabajo** (Administración, Recepción y caja, Operaciones y traslado, Mecánicos y Ayudantes), cada rango se abre o se cierra y muestra su subtotal; el Excel y el PDF del mes siguen ese orden con un subtotal por rango. Las tasas están en `planilla.py`. |
| **Cierre de caja** | Lo cobrado en el día por forma de pago (efectivo, tarjeta, transferencia). Al final del día se escribe el efectivo contado: el sistema dice si cuadra, sobra o falta, y guarda el cierre con su PDF en el historial. Con la caja de hoy cerrada ya no se registran más cobros; solo la administración puede reabrirla. |
| **Movimientos** | Historial de todo lo que mueve dinero o material: pagos, anticipos, pagos anulados, ventas de repuestos, solicitudes aceptadas y repuestos usados o devueltos en los proyectos, con fecha, proyecto, cantidad, monto y quién lo hizo. Se filtra por tipo y se busca. |
| **Almacén** | Inventario de repuestos. Con «Enviar» se manda material a un proyecto activo: se descuenta del almacén y se suma al costo. |
| **Puntuaciones** | Los **líderes por calificar** (proyectos listos o entregados), con los resultados que dieron a cada acompañante, y el **historial** de todas las puntuaciones. También el ranking de mecánicos y el **ajuste manual de créditos** (enteros de -100 a 100, con motivo y proyecto opcional). |
| **Vehículos** | Registro de vehículos **organizado por gama** (baja, media o de lujo, calculada sola) o por **clase de auto** (mecánico, automático, semiautomático, eléctrico o híbrido), con pestañas para filtrar. Con el reloj se abre su **historial**: todos sus proyectos, cuánto se ha gastado y cuánto se debe. |
| **Clientes** | Organizados por la **escala de trabajo de sus autos** (la más alta si tiene varios); los que aún no tienen vehículo van aparte. |

El cobro del trabajo empieza cuando el líder lo marca listo; antes, el cliente solo puede dejar anticipos. Entregar un proyecto con saldo pendiente es posible: el sistema avisa cuánto debe el cliente, y el saldo queda en Cobros.

Solo la **administración** elimina mecánicos y ve el apartado **Administración**, con **Hojas y listados** (reportes y cobros en **Excel**, listado de reportes en PDF; ver `excel.py`) y los **reportes y avisos de los ayudantes**. Además: el archivo de reportes y de **comprobantes de cobro** en PDF (ver o descargar, con la nota del sistema), el historial de entregas y las tareas de traslado realizadas.

## Interfaz web

La carpeta `frontend/` tiene la página que FastAPI sirve en la raíz (`index.html`, `estilos.css` y `app.js`, sin librerías externas). Lo que se ve depende del rol:

- **Administración y recepción:** el menú está en **submenús** (Taller, Dinero, Inventario y compras, Registros, Administración) que se abren y cierran; el usuario, el modo claro y Salir están **arriba**. Secciones: Resumen, Proyectos (tablero por estado), Bandeja, Cobros, Movimientos, Almacén, Puntuaciones, Vehículos, Clientes y Mecánicos. **Cuentas** es solo para administración, y solo ella ve los botones de editar y eliminar en Clientes y Vehículos.
- **Mecánico:** el área descrita arriba.

En todas las páginas, el botón **«i»** del encabezado (o la tecla **?**) abre el **centro de ayuda**: para qué sirve la sección, cómo se usa, qué tener en cuenta, el flujo del taller y la ayuda de las demás secciones. Las páginas ya no llevan textos de explicación.

La página pide sus archivos con un número de versión (`app.js?v=19`). Si se cambian, hay que subir ese número en `index.html` para que los navegadores bajen la versión nueva.

Tiene modo oscuro (con luces de neón) y un modo claro propio, con colores sobrios y sin brillos. Las gráficas se animan al aparecer, y las tablas y tarjetas que no están dentro de un bloque entran con una animación suave. El diseño se adapta al celular. La sesión se guarda solo mientras la pestaña esté abierta.

## Módulos

| Módulo | Ruta | Además del CRUD |
|---|---|---|
| Clientes | `/clientes` | Editar y eliminar: solo administración |
| Vehículos | `/vehiculos` | Filtrar por `?cliente_id=`; editar y eliminar: solo administración |
| Mecánicos | `/mecanicos` | Filtrar con `?solo_activos=true` |
| Repuestos | `/repuestos` | |
| Órdenes de servicio | `/ordenes` | Filtrar por `?estado=` o `?vehiculo_id=`. `fecha_limite` opcional (`null` = el cliente no especificó), no antes de la fecha de ingreso |
| Cuentas (solo administración) | `/usuarios` | Sin edición: se crean y se eliminan |
| Área del mecánico | `/mecanico/...` | Perfil, trabajos, avisos, reportes, y equipo del líder (`/mecanico/trabajos/{id}/equipo/{miembro}` y `/reportes-equipo`) |
| Notificaciones y reportes | `/notificaciones`, `/reportes` | Para administración y recepción |
| Peticiones de material | `/peticiones` | Enviar (`/{id}/enviar`) o rechazar (`/{id}/rechazar`) |
| Cobros | `/cobros`, `/ordenes/{id}/cobro`, `/ordenes/{id}/pagos` | `tipo`: `pago` o `anticipo`, con los datos de quien paga y de la tarjeta o transferencia. Anular: `DELETE /pagos/{id}` (solo administración) |
| Anticipos | `/anticipos` | Lista de pagos anticipados con los datos del proyecto |
| Talleres | `/talleres` | Cada mecánico tiene `taller_id` |
| Tareas de traslado | `/tareas` (recepción) y `/auxiliar/tareas` (auxiliar) | Aceptar: `POST /auxiliar/tareas/{id}/aceptar` · realizada: `POST /auxiliar/tareas/{id}/realizada` |
| Entregas de material | `/peticiones/entregas` | El mecánico confirma con `POST /mecanico/peticiones/{id}/recibido` |
| PDF de reportes | `/reportes/{id}/pdf` y `/mecanico/reportes/{id}/pdf` | Copia guardada al enviar el reporte |
| Factura de cada cobro | `/pagos/{id}/pdf`, `/ventas/{id}/pdf` y `/comprobantes` (solo administración) | Factura del SAR, guardada al registrar el cobro. Pagos y ventas aceptan `cliente_rtn` y `codigo_descuento` |
| Facturación SAR | `/facturacion` y `POST /facturacion/talonarios` (solo administración), `/facturacion/facturas` | Talonario (CAI) vigente, datos del emisor, lo facturado en el mes y todas las facturas |
| Códigos de descuento | `/descuentos` (crear, ver y borrar: solo administración), `/descuentos/verificar?codigo=` | Verificar responde 404 si no existe y 400 si ya se usó o venció, con el motivo. Con `base` y `tope` calcula cuánto descontaría |
| Factura del proyecto | `/ordenes/{id}/factura` | PDF con todo lo que se hizo y se gastó |
| Cierre de caja | `/caja/resumen`, `/caja/cierres` | PDF: `/caja/cierres/{id}/pdf` · reabrir: `DELETE /caja/cierres/{id}` (solo administración) |
| Excel y listados | `/reportes/excel`, `/comprobantes/excel`, `/reportes/listado.pdf` | Solo administración |
| Ayudantes | `/avisos-auxiliares`, `/mensajes-auxiliares` (recepción) y `/auxiliar/pedidos`, `/auxiliar/avisos`, `/auxiliar/mensajes` (ayudante) | |
| Historial de cobros | `/cobros/historial` | Pagos, anticipos y ventas con su fecha, para agruparlos por año y mes |
| Archivo de cobros | `/cobros/archivo`, `/cobros/archivo/{periodo}/pdf` y `/xlsx` | `periodo`: un mes (`2026-11`) o un año (`2026`). Excel: solo administración |
| Proveedores y pedidos | `/proveedores`, `/pedidos` | En camino: `POST /pedidos/{id}/en-camino` · recibido y daños (solo administración): `POST /pedidos/{id}/recibido` y `/danos` · PDF: `/pedidos/{id}/pdf` y `/danos/{id}/pdf` · correo: `/pedidos/{id}/correo` |
| Ventas de repuestos | `/ventas` | Venta de un producto individual: descuenta del almacén |
| Historial de movimientos | `/movimientos` | Filtrar por uno o varios tipos: `?tipo=pago&tipo=venta` |
| Créditos e historial | `/mecanicos/{id}/creditos`, `/vehiculos/{id}/historial` | Ajuste manual de créditos e historial de un vehículo |
| Mensajes | `/mensajes` (recepción) y `/mecanico/mensajes` (mecánico) | En los dos sentidos: recepción escribe a uno o varios mecánicos y lee lo recibido (`?direccion=a_recepcion`); el mecánico con proyecto activo escribe con `POST /mecanico/mensajes` |

Rutas propias de una orden:

- `POST /ordenes/{id}/repuestos`: agrega un repuesto y lo descuenta del inventario.
- `GET /ordenes/{id}/repuestos`: lista los repuestos usados en la orden.
- `DELETE /ordenes/{id}/repuestos/{detalle_id}`: quita un repuesto y lo devuelve al inventario.
- `POST /ordenes/{id}/avanzar`: pasa al siguiente estado (`recibido` → `en reparacion` → `listo` → `entregado`). Para entregar no hace falta calificar.
- `POST /ordenes/{id}/calificar`: califica un trabajo listo o entregado con `{"calificacion": "excelente" | "bien" | "con problemas" | "rehacer"}`. Solo una vez.
- `GET /ordenes/{id}/total`: suma la mano de obra y los repuestos.

Reglas del taller:

- Una orden solo se puede editar, eliminar o cambiar sus repuestos mientras está `recibido` o `en reparacion`.
- No se puede usar un repuesto si no hay existencia suficiente.
- No se puede asignar una orden a un mecánico inactivo.
- No se puede borrar un registro que otros usan (por ejemplo, un cliente con vehículos o un mecánico con órdenes). A un mecánico que ya no trabaja se le marca `activo: false`.
- El total usa el precio actual de cada repuesto.

La lógica sigue el diagrama UML: `repositorios.py` tiene `RepositorioBase` con las operaciones comunes y un repositorio por tabla. Los datos que se reciben se validan con los modelos de `modelos.py`.

## Tuerquita, el asistente

Tuerquita responde en el chat con los datos del sistema, sin internet y sin costo. Reconoce palabras clave, palabras de la calle («pisto», «troca», «chamba», «refacciones») y errores de escritura («inventrio», «atrazado»). Cada cuenta solo recibe lo que ya ve en su área.

También responde preguntas avanzadas: cuánto se cobró este mes comparado con el anterior, el mejor mecánico del mes, el cliente que más debe, los repuestos que más salen, los mejores clientes, cuánto tarda una reparación, cómo van las calificaciones y qué marcas se atienden más. El mecánico puede preguntar cuántos trabajos ha terminado este mes.

Si no está segura de qué se pregunta, no muestra datos: contesta «¿Es esto lo que busca?» con las solicitudes posibles como botones. Al tocar una, responde con los datos o los pasos.

## Correo del taller

Los mensajes a los proveedores llevan en copia el correo del taller. Se toma de la variable `TALLER_CORREO` o del archivo `.correo_taller` (una línea con el correo), que Git ignora para que no quede publicado. Esos botones abren el programa de correo con el mensaje listo.

### Recuperar la contraseña

En la pantalla de acceso, **¿Olvidó su contraseña?** pide solo el nombre de usuario y manda un **código de 6 dígitos** al correo de la cuenta (el que la administración pone en **Cuentas** con el ícono de sobre; las cuentas de mecánico sin correo usan el de su ficha). Con ese código y la contraseña nueva se cambia la contraseña. El código vence en 15 minutos, solo vale el último que se pidió, deja de servir tras 5 intentos fallidos y se guarda cifrado. La respuesta es la misma exista o no la cuenta, para no revelar qué usuarios hay.

Para que los correos salgan de verdad, cree el archivo `.correo_smtp` en la carpeta del proyecto (Git lo ignora) con los datos del servidor de correo, una línea por dato:

```
servidor=smtp.gmail.com
puerto=587
usuario=cuenta.del.taller@gmail.com
clave=contraseña de aplicación
```

También sirven las variables `TALLER_SMTP_SERVIDOR`, `TALLER_SMTP_PUERTO`, `TALLER_SMTP_USUARIO`, `TALLER_SMTP_CLAVE` y `TALLER_SMTP_REMITENTE`. Con Gmail se usa una **contraseña de aplicación**, no la contraseña normal. Mientras no haya servidor configurado, cada correo se guarda como archivo `.eml` en la carpeta `correos_salientes` (también ignorada) y se puede abrir con doble clic para ver el código.

## Seguridad

Lo que protege al sistema (en `seguridad.py`, `proteccion.py` y los permisos de cada ruta):

| Protección | Qué hace |
|---|---|
| **Contraseñas cifradas** | PBKDF2-SHA256 con 200,000 vueltas y una sal distinta por cuenta. Nunca se guardan en texto. |
| **Contraseñas fuertes** | Toda contraseña nueva (cuenta nueva, cambio o recuperación) necesita **8 caracteres o más, con letras y números**. |
| **Bloqueo por intentos** | Tras **5 fallos** con la misma cuenta (o 30 desde la misma dirección) en 15 minutos, no se puede volver a intentar por **15 minutos**, aunque la contraseña sea la buena. Al entrar bien se borran los fallos. |
| **Cuentas que no se delatan** | Con un usuario que no existe, el inicio de sesión responde igual y tarda lo mismo. La recuperación de contraseña responde igual exista o no la cuenta. |
| **Sesiones** | Token JWT firmado que vence en 60 minutos. Lleva una huella de la contraseña: al **cambiar la contraseña se cierran las demás sesiones** abiertas. |
| **Permisos por rol** | Cada ruta revisa el rol en el servidor (no solo se esconde en la pantalla). Proveedores, pedidos, pagos al personal y cuentas son solo de la administración. |
| **Encabezados de seguridad** | `Content-Security-Policy` (solo corren los scripts del propio sitio), `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` y, con HTTPS, `Strict-Transport-Security`. Los datos (JSON, PDF, Excel) llevan `Cache-Control: no-store`. |
| **SQL seguro** | Todas las consultas pasan los datos como parámetros: no hay inyección SQL. |
| **Datos privados fuera de Git** | La base (`*.db`), `.clave_secreta`, `.correo_taller` y `.correo_smtp` están en `.gitignore`. De las tarjetas solo se guardan la marca y los últimos 4 dígitos. |

### Publicarlo en internet

1. **Cambie las contraseñas iniciales** de las cuentas `admin`, `recepcion`, `mecanico` y `auxiliar`: las de este README son públicas.
2. Use **HTTPS** (por ejemplo, detrás de un proxy como Caddy o Nginx, o en un servicio que lo dé solo).
3. Arranque en **modo producción**:

```powershell
$env:TALLER_PRODUCCION = "1"
$env:TALLER_HOSTS = "taller.ejemplo.com"
$env:TALLER_CLAVE_SECRETA = "una-clave-larga-al-azar-de-32-caracteres-o-mas"
uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers
```

En modo producción la documentación de la API (`/docs`) no queda pública, solo se aceptan los dominios de `TALLER_HOSTS`, y **el sistema no arranca** si la clave secreta es corta o si alguna cuenta sigue con su contraseña inicial: el mensaje dice cuál cambiar.

## Pruebas

```powershell
pytest
```

Las pruebas usan una base temporal y su propia clave, así que no tocan `taller.db`.
