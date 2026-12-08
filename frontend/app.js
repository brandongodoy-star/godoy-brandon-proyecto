"use strict";

// ===================== Utilidades =====================
const $ = (selector, raiz = document) => raiz.querySelector(selector);

/** Escapa el texto antes de meterlo en el HTML, para que nadie pueda inyectar código. */
const esc = (valor) =>
  String(valor ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const formatoDinero = new Intl.NumberFormat("es-HN", { style: "currency", currency: "HNL" });
const dinero = (valor) => formatoDinero.format(valor ?? 0);
const fecha = (iso) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString("es-HN", { day: "numeric", month: "short", year: "numeric" });
const fechaHora = (texto) =>
  new Date(String(texto).replace(" ", "T")).toLocaleString("es-HN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
const hora = (momento = new Date()) => momento.toLocaleTimeString("es-HN", { hour: "numeric", minute: "2-digit" });
const hoy = () => new Date().toLocaleDateString("en-CA"); // AAAA-MM-DD en la hora local
const iniciales = (nombre) =>
  String(nombre ?? "?").split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("");
const porId = (lista, id) => lista.find((item) => item.id === id);
const conSigno = (numero) => (numero > 0 ? `+${numero}` : `${numero}`);

function antiguedad(iso) {
  const anios = Math.floor((Date.now() - new Date(`${iso}T00:00:00`)) / (365.25 * 24 * 3600 * 1000));
  return anios >= 1 ? `${anios} año${anios === 1 ? "" : "s"}` : "menos de un año";
}

function leerGuardado(clave, almacen = sessionStorage) {
  try { return almacen.getItem(clave); } catch { return null; }
}
function guardar(clave, valor, almacen = sessionStorage) {
  try { valor == null ? almacen.removeItem(clave) : almacen.setItem(clave, valor); } catch {}
}

// ===================== Íconos =====================
const ICONOS = {
  contraer: '<path d="m7 15 5-5 5 5M7 20l5-5 5 5"/>',
  expandir: '<path d="m7 4 5 5 5-5M7 9l5 5 5-5"/>',
  chevron: '<path d="m9 6 6 6-6 6"/>',
  registradora: '<rect x="3" y="11" width="18" height="9" rx="1.5"/><path d="M6 11V6h8v5M9 8.5h2M7 15h2M11 15h2M15 15h2"/><path d="M16 11V8h3v3"/>',
  etiqueta: '<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.5"/>',
  factura: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
  imprimir: '<path d="M7 9V3h10v6"/><rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 14h10v7H7z"/>',
  excel: '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 8l8 8M16 8l-8 8"/>',
  rayo: '<path d="M13 2 4.5 13.5H12L11 22l8.5-11.5H12z"/>',
  engranaje: '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
  fabrica: '<path d="M3 21V10l5 3v-3l5 3V6l8 4v11z"/><path d="M7 17h2M12 17h2M17 17h1"/>',
  correo: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6.5 8.5 6 8.5-6"/>',
  taller: '<path d="M3 21V9.5L12 4l9 5.5V21"/><path d="M7 21v-7h10v7M7 17.5h10"/>',
  camion: '<path d="M2.5 6.5h11v9.5h-11zM13.5 9.5h4L21 13v3h-7.5"/><circle cx="6.5" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
  escudo: '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
  documento: '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
  descargar: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>',
  caja: '<path d="M3.5 8 12 4l8.5 4v8L12 20l-8.5-4z"/><path d="M3.5 8 12 12l8.5-4M12 12v8"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.6h.01"/>',
  calendario: '<rect x="3.5" y="5" width="17" height="15" rx="2"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  anticipo: '<circle cx="12" cy="13" r="7.5"/><path d="M12 9.5v3.5l2.5 1.5M9.5 2.5h5M12 2.5v3"/>',
  resumen: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
  ordenes: '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4.5V3h6v1.5M9 10h6M9 14h6M9 18h3"/>',
  clientes: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5M16 4.6a3.5 3.5 0 0 1 0 6.8M18.5 14.8c1.6.8 2.7 2.5 3 5.2"/>',
  vehiculos: '<path d="M4 15.5V12l1.8-4.6A2 2 0 0 1 7.7 6h8.6a2 2 0 0 1 1.9 1.4L20 12v3.5a1 1 0 0 1-1 1h-1M6 16.5H5a1 1 0 0 1-1-1M10 16.5h4M4 12h16"/><circle cx="8" cy="16.5" r="2"/><circle cx="16" cy="16.5" r="2"/>',
  logo: '<use href="/logo.svg?v=124#marca" transform="scale(.375)"/>',
  mecanicos: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.1l-5.7 5.7a1.9 1.9 0 0 0 2.7 2.7l5.7-5.7a4 4 0 0 0 5.1-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
  repuestos: '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
  usuarios: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3M14 9l2 2"/>',
  perfil: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4.5-6 8-6s7 2 8 6"/>',
  reporte: '<path d="M5 21V4h11l-1.5 4L16 12H5"/>',
  estrella: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',
  candado: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  enviar: '<path d="M21 3 10 14M21 3l-7 18-4-7-7-4z"/>',
  salir: '<path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 17l-5-5 5-5M5 12h11"/>',
  luna: '<path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/>',
  sol: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
  mas: '<path d="M12 5v14M5 12h14"/>',
  editar: '<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16z"/><path d="M13.5 6.5l4 4"/>',
  borrar: '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  cerrar: '<path d="M6 6l12 12M18 6 6 18"/>',
  flecha: '<path d="M5 12h14M13 6l6 6-6 6"/>',
  buscar: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
  alerta: '<path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
  check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  bandeja: '<path d="M3 13l2.5-7.5A2 2 0 0 1 7.4 4h9.2a2 2 0 0 1 1.9 1.5L21 13v5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M3 13h5l1.5 2.5h5L16 13h5"/>',
  dinero: '<rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 9v.01M18 15v.01"/>',
  reloj: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  // Estados del tablero: lista con lápiz, tuerca con llave inglesa, lista con cheque y llave entregada
  recibido: '<path d="M4 5h10M4 10h10M4 15h5"/><path d="M13 21l.8-3.6 6-6a1.8 1.8 0 0 1 2.6 2.6l-6 6z"/><path d="M18.4 12.8l2.6 2.6"/>',
  reparacion: '<path d="M7.5 2.8l4 2.3v4.6l-4 2.3-4-2.3V5.1z"/><circle cx="7.5" cy="7.4" r="1.5"/><path d="M21 13.6a3.3 3.3 0 0 1-4.3 3.9l-3.9 3.9a1.4 1.4 0 0 1-2-2l3.9-3.9a3.3 3.3 0 0 1 3.9-4.3l-2 2 .5 1.9 1.9.5z"/>',
  listo: '<path d="M4 5h10M4 10h10M4 15h5"/><path d="M12.5 17l3 3 6-6.5"/>',
  entregado: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M16 7l3 3M14 9l2 2"/>',
};
const icono = (nombre) => `<svg class="icono" viewBox="0 0 24 24" aria-hidden="true">${ICONOS[nombre] ?? ""}</svg>`;

function pintarIconos(raiz = document) {
  raiz.querySelectorAll("[data-icono]").forEach((elemento) => {
    elemento.innerHTML = icono(elemento.dataset.icono);
  });
}

// ===================== Reglas del taller =====================
const ESTADOS = [
  { clave: "recibido", nombre: "Recibido", color: "var(--recibido)", icono: "recibido" },
  { clave: "en reparacion", nombre: "En reparación", color: "var(--reparacion)", icono: "reparacion" },
  { clave: "listo", nombre: "Listo", color: "var(--listo)", icono: "listo" },
  { clave: "entregado", nombre: "Entregado", color: "var(--entregado)", icono: "entregado" },
];
const ESTADOS_EDITABLES = ["recibido", "en reparacion"];
const POCA_EXISTENCIA = 5;

// Gama de cada auto (se calcula sola en gamas.py). Mismas reglas de créditos que creditos.py
const CATEGORIAS = {
  estandar: { nombre: "Gama baja", clase: "insignia-neutra", multiplicador: 1 },
  premium: { nombre: "Gama media", clase: "insignia-premium", multiplicador: 1.5 },
  lujo: { nombre: "Gama de lujo", clase: "insignia-lujo", multiplicador: 2 },
};
const NIVELES = [
  { nombre: "Aprendiz", minimo: 0, categoria: "estandar", clase: "insignia-neutra" },
  { nombre: "Técnico", minimo: 100, categoria: "premium", clase: "insignia-premium" },
  { nombre: "Maestro", minimo: 250, categoria: "lujo", clase: "insignia-lujo" },
];
// Mismos nombres que creditos.NOMBRE_CALIFICACION; «retrabajo» es un arreglo que hubo que volver a hacer
const CALIFICACIONES = [
  { clave: "excelente", nombre: "Excelente", puntos: 20, texto: "Quedó perfecto y a tiempo" },
  { clave: "bien", nombre: "Bueno", puntos: 10, texto: "Cumplió con lo esperado" },
  { clave: "con problemas", nombre: "Con fallas", puntos: -10, texto: "Quedaron detalles o hubo retrasos" },
  { clave: "rehacer", nombre: "Requiere retrabajo", puntos: -25, texto: "Salió mal y hay que volver a repararlo" },
];
const TIPOS_REPORTE = {
  equipo: "Falla de equipo o herramienta",
  repuestos: "Faltan repuestos",
  seguridad: "Seguridad o accidente",
  otro: "Otro",
};
const ROLES = { administrador: "Administración", recepcion: "Recepción", mecanico: "Mecánico", auxiliar: "Auxiliar de operaciones y traslado" };
const esAuxiliar = () => estado.yo?.rol === "auxiliar";

const nivelDe = (creditos) => [...NIVELES].reverse().find((n) => creditos >= n.minimo);
const puedeTrabajar = (creditos, categoria) =>
  NIVELES.findIndex((n) => n.categoria === categoria) <= NIVELES.indexOf(nivelDe(creditos));
const puntosPor = (calificacion, categoria) =>
  Math.trunc(CALIFICACIONES.find((c) => c.clave === calificacion).puntos * CATEGORIAS[categoria].multiplicador);
const nombreCalificacion = (clave) => CALIFICACIONES.find((c) => c.clave === clave)?.nombre ?? clave;

const estado = {
  token: leerGuardado("taller-token"),
  yo: null,
  vistas: {},
  vista: "",
  busqueda: "",
  datos: {},
};
const esMecanico = () => estado.yo?.rol === "mecanico";

const nombreEstado = (clave) => ESTADOS.find((e) => e.clave === clave)?.nombre ?? clave;
const claseEstado = (clave) => `estado-${clave.replace(" ", "-")}`;
const insigniaEstado = (clave) =>
  `<span class="insignia ${claseEstado(clave)}"><span class="punto" style="background:currentColor"></span>${esc(nombreEstado(clave))}</span>`;
const insigniaCategoria = (clave) => `<span class="insignia ${CATEGORIAS[clave].clase}">${CATEGORIAS[clave].nombre}</span>`;
const ORDEN_ESCALAS = Object.keys(CATEGORIAS); // estándar → premium → lujo
// Clase de auto según cómo se maneja: de cambios (mecánico), automático, semiautomático, eléctrico o híbrido
const TRANSMISIONES = {
  mecanica: { nombre: "Mecánico", detalle: "De cambios (palanca y clutch)", icono: "engranaje" },
  automatica: { nombre: "Automático", detalle: "Caja automática", icono: "engranaje" },
  semiautomatica: { nombre: "Semiautomático", detalle: "CVT o doble embrague, sin clutch", icono: "engranaje" },
  electrica: { nombre: "Eléctrico", detalle: "Motor eléctrico, sin combustión", icono: "rayo" },
  hibrida: { nombre: "Híbrido", detalle: "Combustión y eléctrico", icono: "rayo" },
};
const transmisionDe = (t) => TRANSMISIONES[t] ?? TRANSMISIONES.mecanica;
const insigniaTransmision = (t) =>
  `<span class="insignia insignia-transmision insignia-${t ?? "mecanica"}">${icono(transmisionDe(t).icono)}${transmisionDe(t).nombre}</span>`;
/** Clase y gama juntas: así se nombra cada auto en cualquier parte del sistema. */
const insigniasAuto = (v) => (v ? `${insigniaCategoria(v.categoria)} ${insigniaTransmision(v.transmision)}` : "");
const claseYGama = (v) => (v ? `${transmisionDe(v.transmision).nombre} · ${CATEGORIAS[v.categoria].nombre}` : "");
/** Algunos datos (cobros, anticipos) traen solo la placa: se busca el auto para saber su clase. */
const autoPorPlaca = (placa) => estado.datos.vehiculos?.find((v) => v.placa === placa);
const claseYGamaPorPlaca = (placa) => { const texto = claseYGama(autoPorPlaca(placa)); return texto ? ` · ${texto}` : ""; };

/** Días que faltan para una fecha AAAA-MM-DD (negativo si ya pasó). */
const diasPara = (iso) => Math.round((new Date(`${iso}T00:00:00`) - new Date(`${hoy()}T00:00:00`)) / 86400000);

/** Insignia de la fecha límite de entrega: avisa si ya venció o si está cerca. */
function insigniaLimite(fechaLimite, estadoOrden) {
  const insignia = (clase, texto) => `<span class="insignia ${clase}">${icono("calendario")}${texto}</span>`;
  if (!fechaLimite) return insignia("insignia-neutra", "No especificó");
  const corta = new Date(`${fechaLimite}T00:00:00`).toLocaleDateString("es-HN", { day: "numeric", month: "short" });
  if (estadoOrden === "entregado") return insignia("insignia-neutra", `Límite ${corta}`);
  const dias = diasPara(fechaLimite);
  if (dias < 0) return insignia("insignia-peligro", `Vencido · ${corta}`);
  if (dias === 0) return insignia("insignia-peligro", "Entregar hoy");
  if (dias <= 2) return insignia("insignia-baja", `${dias === 1 ? "Mañana" : "En 2 días"} · ${corta}`);
  return insignia("insignia-ok", `Entregar el ${corta}`);
}
const insigniaNivel = (creditos) => {
  const nivel = nivelDe(creditos);
  return `<span class="insignia ${nivel.clase}">${icono("estrella")}${nivel.nombre}</span>`;
};
const insigniaCalificacion = (clave) => {
  const positiva = CALIFICACIONES.find((c) => c.clave === clave)?.puntos > 0;
  return `<span class="insignia ${positiva ? "insignia-ok" : "insignia-peligro"}">${esc(nombreCalificacion(clave))}</span>`;
};

// ===================== Conexión con la API =====================
class ErrorSilencioso extends Error {}

const TRADUCCIONES = [
  [/^Field required$/, "es obligatorio"],
  [/^String should have at least (\d+) characters?$/, "debe tener al menos $1 caracteres"],
  [/^String should have at most (\d+) characters?$/, "debe tener como máximo $1 caracteres"],
  [/^Input should be greater than or equal to (.+)$/, "debe ser mayor o igual que $1"],
  [/^Input should be greater than (.+)$/, "debe ser mayor que $1"],
  [/^String should match pattern .*$/, "no tiene el formato correcto"],
  [/^Value error, (.*)$/, "$1"],
];

function traducir(mensaje) {
  const [campo, ...resto] = String(mensaje).split(": ");
  const texto = resto.join(": ");
  if (!texto) return mensaje;
  for (const [patron, reemplazo] of TRADUCCIONES) {
    if (patron.test(texto)) return `${campo}: ${texto.replace(patron, reemplazo)}`;
  }
  return mensaje;
}

function mensajeDeError(cuerpo) {
  const detalle = cuerpo?.detail;
  if (Array.isArray(detalle)) return detalle.map(traducir).join(" · ");
  return detalle || "Ocurrió un error inesperado";
}

async function api(ruta, { metodo = "GET", datos, formulario } = {}) {
  const opciones = { method: metodo, headers: {} };
  if (estado.token) opciones.headers.Authorization = `Bearer ${estado.token}`;
  if (datos !== undefined) {
    opciones.headers["Content-Type"] = "application/json";
    opciones.body = JSON.stringify(datos);
  }
  if (formulario) opciones.body = new URLSearchParams(formulario);

  let respuesta;
  try {
    respuesta = await fetch(ruta, opciones);
  } catch {
    throw new Error("No se pudo conectar con la API. Revise que esté encendida.");
  }
  const cuerpo = await respuesta.json().catch(() => null);
  if (respuesta.status === 401 && estado.token) {
    cerrarSesion("Su sesión venció. Vuelva a iniciar sesión.");
    throw new ErrorSilencioso();
  }
  if (!respuesta.ok) throw new Error(mensajeDeError(cuerpo));
  return cuerpo;
}

/** Ejecuta una acción y muestra el error en un aviso si algo falla. */
async function intentar(accion) {
  try {
    return await accion();
  } catch (error) {
    if (!(error instanceof ErrorSilencioso)) aviso(error.message, "error");
    return undefined;
  }
}

async function cargarDatos() {
  const rutas = esMecanico()
    ? { trabajos: "/mecanico/trabajos", perfil: "/mecanico/perfil", reportes: "/mecanico/reportes", almacen: "/mecanico/repuestos", mensajes: "/mecanico/mensajes" }
    : esAuxiliar()
    ? { tareas: "/auxiliar/tareas", pedidos: "/auxiliar/pedidos", avisos: "/auxiliar/avisos", mensajes: "/auxiliar/mensajes" }
    : {
        clientes: "/clientes", vehiculos: "/vehiculos", mecanicos: "/mecanicos", repuestos: "/repuestos", ordenes: "/ordenes",
        notificaciones: "/notificaciones", peticiones: "/peticiones", reportesTaller: "/reportes", cobros: "/cobros", mensajes: "/mensajes",
        ventas: "/ventas", movimientos: "/movimientos", anticipos: "/anticipos", puntuaciones: "/mecanicos/puntuaciones",
        talleres: "/talleres", tareas: "/tareas", entregas: "/peticiones/entregas", auxiliares: "/tareas/auxiliares",
        historialCobros: "/cobros/historial", archivoCobros: "/cobros/archivo",
        caja: "/caja/resumen", cierres: "/caja/cierres", avisosAuxiliares: "/avisos-auxiliares", mensajesAuxiliares: "/mensajes-auxiliares",
      };
  if (estado.yo.rol === "administrador") {
    Object.assign(rutas, {
      usuarios: "/usuarios", comprobantes: "/comprobantes", proveedores: "/proveedores", pedidos: "/pedidos",
      planilla: `/planilla?periodo=${estado.periodoPlanilla ??= hoy().slice(0, 7)}`,
      descuentos: "/descuentos", facturacion: "/facturacion", facturas: "/facturacion/facturas",
    });
  }
  const respuestas = await Promise.all(Object.values(rutas).map((ruta) => api(ruta)));
  estado.datos = Object.fromEntries(Object.keys(rutas).map((clave, i) => [clave, respuestas[i]]));
}

// ===================== Avisos y diálogos =====================
function aviso(texto, tipo = "ok") {
  const elemento = document.createElement("div");
  elemento.className = `aviso ${tipo}`;
  elemento.innerHTML = `${icono(tipo === "error" ? "alerta" : "check")}<span>${esc(texto)}</span>`;
  const avisos = $("#avisos");
  avisos.append(elemento);
  // Se vuelve a mostrar como popover para quedar encima de cualquier diálogo abierto
  try {
    if (avisos.matches(":popover-open")) avisos.hidePopover();
    avisos.showPopover();
  } catch {}
  setTimeout(() => elemento.remove(), tipo === "error" ? 6000 : 3500);
}

const dialogo = $("#dialogo");
const confirmacion = $("#confirmacion");

function abrirDialogo(html, alPintar) {
  dialogo.classList.remove("dialogo-caja");
  dialogo.innerHTML = html;
  pintarIconos(dialogo);
  dialogo.querySelectorAll("[data-cerrar]").forEach((b) => b.addEventListener("click", () => dialogo.close()));
  if (!dialogo.open) dialogo.showModal();
  alPintar?.(dialogo);
}

// Cerrar al hacer clic fuera del cuadro
for (const d of [dialogo, confirmacion]) {
  d.addEventListener("click", (evento) => { if (evento.target === d) d.close(); });
}

/** Abre el diálogo chico y resuelve con el valor del botón elegido ("" si se cerró). */
function preguntar(html) {
  return new Promise((resolver) => {
    confirmacion.innerHTML = html;
    confirmacion.querySelectorAll("[data-respuesta]").forEach((b) =>
      b.addEventListener("click", () => confirmacion.close(b.dataset.respuesta))
    );
    confirmacion.addEventListener("close", () => resolver(confirmacion.returnValue), { once: true });
    confirmacion.returnValue = "";
    confirmacion.showModal();
  });
}

async function confirmar({ titulo, texto, boton = "Eliminar", clase = "boton-peligro-lleno" }) {
  const respuesta = await preguntar(`
    <div class="dialogo-encabezado"><div><h2>${esc(titulo)}</h2></div></div>
    <div class="dialogo-cuerpo"><p>${esc(texto)}</p></div>
    <div class="dialogo-pie">
      <button type="button" class="boton boton-secundario" data-respuesta="no">Cancelar</button>
      <button type="button" class="boton ${clase}" data-respuesta="si">${esc(boton)}</button>
    </div>`);
  return respuesta === "si";
}

const encabezadoDialogo = (titulo, subtitulo = "") => `
  <div class="dialogo-encabezado">
    <div><h2>${titulo}</h2>${subtitulo ? `<p>${subtitulo}</p>` : ""}</div>
    <button type="button" class="boton boton-icono" data-cerrar aria-label="Cerrar">${icono("cerrar")}</button>
  </div>`;

// ===================== Formularios genéricos =====================
function campoHTML(campo, valor) {
  const id = `campo-${campo.nombre}`;
  // «grupo»: campos que se muestran solo con cierta opción (por ejemplo, los de la tarjeta)
  const clase = `campo${campo.completo ? " completo" : ""}${campo.tipo === "checkbox" ? " campo-check" : ""}`;
  const grupo = campo.grupo ? ` data-grupo="${campo.grupo}"` : "";
  const enLinea = campo.enLinea ? " en-linea" : "";
  const atributos = [
    campo.requerido ? "required" : "",
    campo.minlength ? `minlength="${campo.minlength}"` : "",
    campo.maxlength ? `maxlength="${campo.maxlength}"` : "",
    campo.min !== undefined ? `min="${campo.min}"` : "",
    campo.max !== undefined ? `max="${campo.max}"` : "",
    campo.paso ? `step="${campo.paso}"` : "",
    campo.patron ? `pattern="${campo.patron}"` : "",
    campo.autocompletar ? `autocomplete="${campo.autocompletar}"` : "",
    campo.teclado ? `inputmode="${campo.teclado}"` : "",
  ].join(" ");
  const ayuda = campo.ayuda ? `<span class="ayuda">${esc(campo.ayuda)}</span>` : "";

  if (campo.tipo === "vista") {
    // Dato que el sistema calcula solo: se muestra pero no se escribe
    return `<div class="${clase}"${grupo}><span class="etiqueta-campo">${esc(campo.etiqueta)}</span>
      <div id="${id}" class="campo-vista" aria-live="polite"></div>${ayuda}</div>`;
  }
  if (campo.tipo === "checkbox") {
    return `<div class="${clase}"${grupo}><input id="${id}" name="${campo.nombre}" type="checkbox" ${valor ? "checked" : ""} />
      <label for="${id}">${esc(campo.etiqueta)}</label></div>`;
  }
  if (campo.tipo === "checks" || campo.tipo === "radios") {
    // Lista de opciones (varias con «checks», una con «radios»); «bloqueado» explica por qué no se puede elegir
    const varias = campo.tipo === "checks";
    const elegidos = new Set(varias ? valor ?? [] : valor == null ? [] : [valor]);
    const opciones = campo.opciones.map((o) => {
      const datos = Object.entries(o.datos ?? {}).map(([clave, v]) => `data-${clave}="${esc(v)}"`).join(" ");
      return `
      <label class="opcion ${o.bloqueado ? "bloqueada" : ""}" data-texto="${esc(`${o.texto} ${o.detalle ?? ""}`.toLowerCase())}" ${o.bloqueado ? 'data-bloqueado="1"' : ""} ${datos}>
        <input type="${varias ? "checkbox" : "radio"}" name="${campo.nombre}" value="${esc(o.valor)}"
          ${elegidos.has(o.valor) && !o.bloqueado ? "checked" : ""} ${o.bloqueado ? "disabled" : ""} ${!varias && campo.requerido ? "required" : ""} />
        <span class="principal"><strong>${esc(o.texto)}</strong>${o.detalle ? `<span>${esc(o.detalle)}</span>` : ""}</span>
        <span class="motivo">${esc(o.bloqueado ?? "")}</span>
      </label>`;
    }).join("");
    const buscador = campo.buscable
      ? `<label class="buscador buscador-chico">${icono("buscar")}<input type="search" class="buscar-opciones" placeholder="${esc(campo.textoBuscar ?? "Buscar…")}" aria-label="Buscar en ${esc(campo.etiqueta)}" /></label>`
      : "";
    return `<fieldset class="${clase} campo-checks${enLinea}"${grupo}><legend>${esc(campo.etiqueta)}</legend>${buscador}
      <div class="lista-opciones">${opciones || `<span class="ayuda">${esc(campo.textoVacio ?? "No hay opciones")}</span>`}</div>${ayuda}</fieldset>`;
  }
  if (campo.tipo === "select") {
    const opcion = (o) => `<option value="${esc(o.valor)}" ${o.valor === valor ? "selected" : ""} ${o.bloqueado ? "disabled" : ""}>${esc(o.texto)}${o.bloqueado ? ` — ${esc(o.bloqueado)}` : ""}</option>`;
    // Opciones con «grupo» se agrupan (por ejemplo, los vehículos por escala de trabajo)
    const grupos = [...new Set(campo.opciones.map((o) => o.grupo).filter(Boolean))];
    const opciones = grupos.length
      ? grupos.map((g) => `<optgroup label="${esc(g)}" data-grupo-opciones="${esc(g)}">${campo.opciones.filter((o) => o.grupo === g).map(opcion).join("")}</optgroup>`).join("")
      : campo.opciones.map(opcion).join("");
    const vacia = campo.textoVacio ?? "Seleccione…";
    return `<div class="${clase}"${grupo}><label for="${id}">${esc(campo.etiqueta)}</label>
      <select id="${id}" name="${campo.nombre}" ${atributos}>${vacia ? `<option value="">${esc(vacia)}</option>` : ""}${opciones}</select>${ayuda}</div>`;
  }
  if (campo.tipo === "textarea") {
    return `<div class="${clase}"${grupo}><label for="${id}">${esc(campo.etiqueta)}</label>
      <textarea id="${id}" name="${campo.nombre}" ${atributos}>${esc(valor)}</textarea>${ayuda}</div>`;
  }
  return `<div class="${clase}"${grupo}><label for="${id}">${esc(campo.etiqueta)}</label>
    <input id="${id}" name="${campo.nombre}" type="${campo.tipo ?? "text"}" value="${esc(valor)}" ${atributos} />${ayuda}</div>`;
}

function leerFormulario(formulario, campos) {
  const datos = {};
  for (const campo of campos) {
    if (campo.soloVista) continue; // se muestra en el formulario pero no se envía
    if (campo.tipo === "checks") {
      const marcados = formulario.querySelectorAll(`input[name="${campo.nombre}"]:checked`);
      datos[campo.nombre] = [...marcados].map((casilla) => Number(casilla.value));
      continue;
    }
    if (campo.tipo === "radios") {
      const marcado = formulario.querySelector(`input[name="${campo.nombre}"]:checked`);
      datos[campo.nombre] = !marcado ? null : campo.numerico === false ? marcado.value : Number(marcado.value);
      continue;
    }
    const control = formulario.elements[campo.nombre];
    if (control.disabled) datos[campo.nombre] = null; // campo de un grupo oculto
    else if (campo.tipo === "checkbox") datos[campo.nombre] = control.checked;
    else if (control.value.trim() === "") datos[campo.nombre] = null;
    else if (campo.tipo === "number" || (campo.tipo === "select" && campo.numerico !== false)) datos[campo.nombre] = Number(control.value);
    else datos[campo.nombre] = campo.tipo === "password" ? control.value : control.value.trim();
  }
  return datos;
}

/** Revisa un formulario con las reglas del navegador y muestra el primer error en `error`. */
function formularioValido(formulario, error) {
  if (formulario.checkValidity()) return true;
  const invalido = formulario.querySelector(":invalid");
  // En una lista de opciones el nombre del campo es la leyenda, no el texto de la opción
  const nombre = invalido.closest("fieldset")?.querySelector("legend")?.textContent ?? invalido.labels?.[0]?.textContent
    ?? invalido.closest(".campo")?.querySelector("label")?.textContent;
  error.textContent = `${nombre ?? "Un campo"}: ${invalido.validationMessage}`;
  invalido.focus();
  return false;
}

// ===================== Llenado rápido: cada campo lleva al siguiente =====================
// Quien atiende solo escribe: al completar un campo (o con Enter) el cursor pasa al siguiente,
// y en el último Enter envía el formulario.
const CAMPO_LLENO = {
  pagador_identidad: /^\d{4}-\d{4}-\d{5}$/,
  cliente_rtn: /^\d{4}-\d{4}-\d{6}$/,
  identidad: /^\d{4}-\d{4}-\d{5}$/,
  telefono: /^\d{4}-?\d{4}$/,
  placa: /^[A-Za-z]{3}-?\d{4}$/,
  anio: /^\d{4}$/,
};
const TEXTO_ESCRIBIBLE = /^(text|search|email|tel|number|password|url)$/;

/** Controles a los que se puede saltar, en orden; de cada grupo de opciones cuenta uno solo. */
function camposDe(formulario) {
  const vistos = new Set();
  return [...formulario.querySelectorAll("input, select, textarea")].filter((c) => {
    if (c.disabled || c.readOnly || c.tabIndex < 0 || /^(hidden|submit|button|reset|file)$/.test(c.type)) return false;
    if (c.classList.contains("buscar-opciones") || c.closest("[data-sin-salto]") || !c.getClientRects().length) return false;
    if (c.type === "radio") {
      if (vistos.has(c.name)) return false;
      vistos.add(c.name);
    }
    return true;
  });
}

const vacio = (c, formulario) => c.type === "radio" ? !formulario.querySelector(`input[name="${CSS.escape(c.name)}"]:checked`)
  : c.type === "checkbox" ? false : !c.value.trim();

function enfocar(control) {
  const formulario = control.form ?? control.closest("form");
  if (control.type === "radio") {
    const fieldset = control.closest("fieldset");
    const marcado = formulario.querySelector(`input[name="${CSS.escape(control.name)}"]:checked`);
    // Una lista larga sin elegir: se empieza por su buscador
    const buscador = !marcado && fieldset?.querySelector(".buscar-opciones");
    return (buscador || marcado || control).focus();
  }
  control.focus();
  if (control.value && TEXTO_ESCRIBIBLE.test(control.type)) try { control.select(); } catch { /* number en algunos navegadores */ }
}

/** Primer campo vacío del formulario (o el primero, si todo viene lleno). */
function enfocarPrimerVacio(formulario) {
  const lista = camposDe(formulario);
  const primero = lista.find((c) => vacio(c, formulario)) ?? lista[0];
  if (primero) enfocar(primero);
}

function irAlSiguiente(control, { enviar = false } = {}) {
  const formulario = control.form ?? control.closest("form");
  if (!formulario || formulario.dataset.sinSalto !== undefined) return;
  const lista = camposDe(formulario);
  const nombreGrupo = control.type === "radio" ? control.name : control.classList.contains("buscar-opciones")
    ? control.closest("fieldset")?.querySelector('input[type="radio"]')?.name : null;
  const i = lista.findIndex((c) => c === control || (nombreGrupo && c.type === "radio" && c.name === nombreGrupo));
  const siguiente = lista[i + 1];
  if (siguiente) enfocar(siguiente);
  else if (enviar) formulario.requestSubmit();
}

let ultimaTecla = { control: null, tecla: "", cuando: 0 };
const fueConFlechas = (control) => ultimaTecla.control === control && /^Arrow/.test(ultimaTecla.tecla) && Date.now() - ultimaTecla.cuando < 300;

document.addEventListener("keydown", (evento) => {
  const control = evento.target;
  if (!(control instanceof HTMLInputElement || control instanceof HTMLSelectElement)) return;
  ultimaTecla = { control, tecla: evento.key, cuando: Date.now() };
  if (evento.key !== "Enter" || evento.defaultPrevented || evento.isComposing || !control.closest("form")) return;
  evento.preventDefault();
  if (control.classList.contains("buscar-opciones")) {
    // Enter en el buscador elige la primera opción que se ve
    const opcion = [...control.closest("fieldset").querySelectorAll('.opcion:not([hidden]) input[type="radio"]:not(:disabled)')][0];
    if (!opcion) return;
    opcion.click();
    return irAlSiguiente(opcion);
  }
  if (control.type === "radio" && !control.checked) control.click();
  irAlSiguiente(control, { enviar: true });
});

// ===================== Identidad y RTN de Honduras =====================
// Municipios de cada departamento (01 Atlántida … 18 Yoro): la identidad y el RTN empiezan con ellos
const MUNICIPIOS_HN = [0, 8, 10, 21, 23, 12, 16, 19, 28, 6, 17, 4, 19, 28, 16, 23, 28, 9, 11];
const DOCUMENTOS_HN = { pagador_identidad: { largo: 13, nombre: "La identidad" }, cliente_rtn: { largo: 14, nombre: "El RTN" } };

/** Qué tiene mal una identidad (13 números) o un RTN (14); "" si está bien. */
function problemaDocumento(digitos, { largo, nombre }) {
  if (digitos.length !== largo) return `${nombre} lleva ${largo} números; van ${digitos.length}`;
  const departamento = Number(digitos.slice(0, 2)), municipio = Number(digitos.slice(2, 4));
  if (departamento < 1 || departamento > 18) return `El departamento ${digitos.slice(0, 2)} no existe: va del 01 al 18`;
  if (municipio < 1 || municipio > MUNICIPIOS_HN[departamento]) {
    return `El municipio ${digitos.slice(2, 4)} no existe en el departamento ${digitos.slice(0, 2)}: va del 01 al ${String(MUNICIPIOS_HN[departamento]).padStart(2, "0")}`;
  }
  if (largo === 13) {
    const anio = Number(digitos.slice(4, 8)), actual = new Date().getFullYear();
    if (anio < 1900 || anio > actual) return `El año ${digitos.slice(4, 8)} no es válido: va de 1900 a ${actual}`;
    if (digitos.slice(8) === "00000") return "Los últimos 5 números no pueden ser 00000";
  }
  return "";
}

// Mientras se escribe: solo números, los guiones se ponen solos (0801-1990-12345) y se avisa qué está mal.
// Va antes del salto automático para que este vea el valor ya con guiones.
document.addEventListener("input", (evento) => {
  const control = evento.target;
  const documento = control instanceof HTMLInputElement && DOCUMENTOS_HN[control.name];
  if (!documento) return;
  const alFinal = control.selectionStart === control.value.length;
  const digitos = control.value.replace(/\D/g, "").slice(0, documento.largo);
  const conGuiones = [digitos.slice(0, 4), digitos.slice(4, 8), digitos.slice(8)].filter(Boolean).join("-");
  if (alFinal && control.value !== conGuiones) control.value = conGuiones;
  control.setCustomValidity(digitos ? problemaDocumento(digitos, documento) : "");
  const ayuda = control.closest(".campo")?.querySelector(".ayuda");
  if (ayuda) {
    ayuda.dataset.original ??= ayuda.textContent;
    // Mientras se está escribiendo no se regaña: el aviso sale con el número completo
    const problema = digitos.length === documento.largo ? control.validationMessage : "";
    ayuda.textContent = problema || ayuda.dataset.original;
    ayuda.classList.toggle("negativo", Boolean(problema));
  }
});

document.addEventListener("input", (evento) => {
  const control = evento.target;
  if (!(control instanceof HTMLInputElement) || !TEXTO_ESCRIBIBLE.test(control.type) || !control.form) return;
  if (evento.inputType?.startsWith("delete")) return;
  const regla = CAMPO_LLENO[control.name];
  const largo = control.maxLength > 0 && control.maxLength <= 6 && control.value.length === control.maxLength;
  if ((regla ? regla.test(control.value) : largo) && control.checkValidity()) irAlSiguiente(control);
});

document.addEventListener("change", (evento) => {
  const control = evento.target;
  if (!control.form || fueConFlechas(control)) return;
  if (control instanceof HTMLSelectElement && !control.multiple && control.value) {
    requestAnimationFrame(() => irAlSiguiente(control));
  } else if (control.type === "radio") {
    // Después de que se muestren los campos que dependen de la opción (por ejemplo, los de la tarjeta)
    requestAnimationFrame(() => irAlSiguiente(control));
  } else if (control.type === "date" && control.value && !control.dataset.lleno) {
    control.dataset.lleno = "1";
    irAlSiguiente(control);
  }
});

/** Abre un formulario en el diálogo; al guardar llama a enviar(datos) y recarga la vista. */
function abrirFormulario({ titulo, subtitulo, campos, valores = {}, textoBoton = "Guardar", enviar, alTerminar }) {
  abrirDialogo(`
    <form id="formulario-dialogo" novalidate>
      ${encabezadoDialogo(esc(titulo), esc(subtitulo ?? ""))}
      <div class="dialogo-cuerpo">
        <div class="rejilla-campos">${campos.map((c) => campoHTML(c, valores[c.nombre] ?? c.porDefecto)).join("")}</div>
        <p class="mensaje-error" id="error-formulario" aria-live="polite"></p>
      </div>
      <div class="dialogo-pie">
        <button type="button" class="boton boton-secundario" data-cerrar>Cancelar</button>
        <button type="submit" class="boton boton-primario">${esc(textoBoton)}</button>
      </div>
    </form>`, (raiz) => {
    const formulario = $("#formulario-dialogo", raiz);
    enfocarPrimerVacio(formulario);
    // Buscadores de las listas de opciones: ocultan lo que no coincide (Enter no envía el formulario)
    formulario.querySelectorAll(".buscar-opciones").forEach((buscador) => {
      buscador.addEventListener("input", () => {
        const termino = buscador.value.trim().toLowerCase();
        buscador.closest("fieldset").querySelectorAll(".opcion").forEach((opcion) => {
          opcion.hidden = Boolean(termino) && !opcion.dataset.texto.includes(termino);
        });
      });
    });
    formulario.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const error = $("#error-formulario", raiz);
      if (!formularioValido(formulario, error)) return;
      const boton = formulario.querySelector("[type=submit]");
      boton.disabled = true;
      try {
        const resultado = await enviar(leerFormulario(formulario, campos));
        dialogo.close();
        await refrescar();
        alTerminar?.(resultado);
      } catch (e) {
        if (!(e instanceof ErrorSilencioso)) error.textContent = e.message;
      } finally {
        boton.disabled = false;
      }
    });
  });
}

// ===================== Personal: módulos con tabla =====================
const cantidad = (lista, campo, id) => lista.filter((item) => item[campo] === id).length;
const ordenesActivas = () => estado.datos.ordenes.filter((o) => o.estado !== "entregado");

/** Muestra en el formulario la gama que tendrá el auto y por qué, mientras se escriben sus datos. */
function conectarGama(raiz) {
  const formulario = $("#formulario-dialogo", raiz);
  const vista = $("#campo-gama", raiz);
  if (!formulario || !vista) return;
  let espera;
  const calcular = async () => {
    const leer = (nombre) => formulario.elements[nombre]?.value?.trim() ?? "";
    const clase = formulario.querySelector('input[name="transmision"]:checked')?.value ?? "mecanica";
    if (!leer("marca") || !leer("modelo")) {
      vista.innerHTML = `<span class="texto-tenue">Escriba la marca y el modelo.</span>`;
      return;
    }
    const consulta = new URLSearchParams({ marca: leer("marca"), modelo: leer("modelo"), anio: leer("anio") || "0", transmision: clase });
    try {
      const gama = await api(`/vehiculos/gama?${consulta}`);
      vista.innerHTML = `${insigniaCategoria(gama.categoria)}<span class="motivos-gama">${gama.motivos.map(esc).join(" · ")}</span>`;
    } catch {
      vista.innerHTML = `<span class="texto-tenue">Se calcula al guardar.</span>`;
    }
  };
  const pedir = () => { clearTimeout(espera); espera = setTimeout(calcular, 250); };
  formulario.addEventListener("input", pedir);
  formulario.addEventListener("change", pedir);
  calcular();
}

const UBICACIONES = {
  edificio: { nombre: "En el edificio", clase: "insignia-ok", icono: "taller" },
  externo: { nombre: "Talleres de afuera", clase: "insignia-premium", icono: "camion" },
};

/** Escala de trabajo de un cliente: la más alta entre sus vehículos ("sin" si no tiene). */
function escalaCliente(cliente) {
  const escalas = estado.datos.vehiculos.filter((v) => v.cliente_id === cliente.id).map((v) => v.categoria);
  return escalas.length ? ORDEN_ESCALAS.filter((e) => escalas.includes(e)).at(-1) : "sin";
}

const NOMBRE_EXISTENCIA = { agotado: "Agotados", poca: "Poca existencia", buena: "Buena existencia" };
const NOMBRE_DISPONIBLE = { libre: "Disponibles", ocupado: "En un proyecto", inactivo: "Inactivos" };
const NOMBRE_ROL = { administrador: "Administración", recepcion: "Recepción", mecanico: "Mecánicos", auxiliar: "Auxiliares" };
const tonoExistencia = (n) => (n === 0 ? "peligro" : n <= POCA_EXISTENCIA ? "reparacion" : "listo");

const MODULOS = {
  clientes: {
    ruta: "/clientes", singular: "cliente", editaSoloAdmin: true,
    columnas: [
      { titulo: "Nombre", valor: (c) => `<strong>${esc(c.nombre)}</strong>` },
      { titulo: "Teléfono", valor: (c) => `<span class="mono">${esc(c.telefono)}</span>` },
      { titulo: "Dirección", valor: (c) => esc(c.direccion || "—") },
      {
        titulo: "Gama de sus autos",
        valor: (c) => {
          const escalas = new Set(estado.datos.vehiculos.filter((v) => v.cliente_id === c.id).map((v) => v.categoria));
          return escalas.size ? ORDEN_ESCALAS.filter((e) => escalas.has(e)).map(insigniaCategoria).join(" ") : `<span class="texto-tenue">Sin vehículos</span>`;
        },
      },
      { titulo: "Vehículos", clase: "numero", valor: (c) => cantidad(estado.datos.vehiculos, "cliente_id", c.id) },
    ],
    grupos: {
      de: (c) => escalaCliente(c), claves: [...ORDEN_ESCALAS, "sin"], nombre: (e) => NOMBRE_ESCALA(e),
      insignia: (e) => (e === "sin" ? `<span class="insignia insignia-neutra">Sin vehículos</span>` : insigniaCategoria(e)),
      todas: "Todas las gamas", etiqueta: "Gama de sus autos", singular: "cliente", plural: "clientes",
    },
    texto: (c) => `${c.nombre} ${c.telefono} ${c.direccion ?? ""}`,
    nombre: (c) => c.nombre,
    campos: () => [
      { nombre: "nombre", etiqueta: "Nombre completo", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "telefono", etiqueta: "Teléfono", tipo: "tel", requerido: true, minlength: 8, maxlength: 20, ayuda: "Ejemplo: 9988-1122" },
      { nombre: "direccion", etiqueta: "Dirección", maxlength: 200 },
    ],
  },
  vehiculos: {
    ruta: "/vehiculos", singular: "vehículo", editaSoloAdmin: true,
    accionExtra: { icono: "reloj", etiqueta: "Historial del vehículo", hacer: (v) => abrirHistorialVehiculo(v) },
    columnas: [
      { titulo: "Placa", valor: (v) => `<span class="placa">${esc(v.placa)}</span>` },
      { titulo: "Vehículo", valor: (v) => `<div class="celda-doble"><strong>${esc(v.marca)} ${esc(v.modelo)}</strong><span>Año ${v.anio}</span></div>` },
      { titulo: "Gama", valor: (v) => insigniaCategoria(v.categoria) },
      { titulo: "Clase de auto", valor: (v) => insigniaTransmision(v.transmision) },
      { titulo: "Dueño", valor: (v) => esc(porId(estado.datos.clientes, v.cliente_id)?.nombre ?? "—") },
      { titulo: "Órdenes", clase: "numero", valor: (v) => cantidad(estado.datos.ordenes, "vehiculo_id", v.id) },
    ],
    // Se clasifican por gama o por clase de auto (mecánico, automático, semiautomático, eléctrico, híbrido)
    clasificaciones: [["escala", "Gama"], ["tipo", "Clase de auto"]],
    grupos: () => ((estado.clasificacion?.vehiculos ?? "escala") === "tipo"
      ? {
        de: (v) => v.transmision ?? "mecanica", claves: Object.keys(TRANSMISIONES), nombre: (t) => TRANSMISIONES[t].nombre,
        insignia: (t) => `<span class="insignia insignia-transmision insignia-${t}">${icono(TRANSMISIONES[t].icono)}${TRANSMISIONES[t].nombre} · ${TRANSMISIONES[t].detalle}</span>`,
        todas: "Todas las clases", etiqueta: "Clase de auto", singular: "vehículo", plural: "vehículos",
      }
      : {
        de: (v) => v.categoria, claves: ORDEN_ESCALAS, nombre: (e) => NOMBRE_ESCALA(e), insignia: insigniaCategoria,
        todas: "Todas las gamas", etiqueta: "Gama", singular: "vehículo", plural: "vehículos",
      }),
    texto: (v) => `${v.placa} ${v.marca} ${v.modelo} ${v.anio} ${claseYGama(v)} ${porId(estado.datos.clientes, v.cliente_id)?.nombre ?? ""}`,
    nombre: (v) => `${v.placa} (${v.marca} ${v.modelo})`,
    campos: () => [
      { nombre: "placa", etiqueta: "Placa", requerido: true, minlength: 3, maxlength: 10 },
      { nombre: "anio", etiqueta: "Año", tipo: "number", requerido: true, min: 1950, max: new Date().getFullYear() + 1 },
      { nombre: "marca", etiqueta: "Marca", requerido: true, minlength: 2, maxlength: 50 },
      { nombre: "modelo", etiqueta: "Modelo", requerido: true, maxlength: 50 },
      {
        nombre: "cliente_id", etiqueta: "Dueño", tipo: "select", requerido: true,
        opciones: estado.datos.clientes.map((c) => ({ valor: c.id, texto: `${c.nombre} · ${c.telefono}` })),
      },
      {
        nombre: "transmision", etiqueta: "Clase de auto", tipo: "radios", numerico: false, requerido: true, completo: true, enLinea: true,
        porDefecto: "mecanica", opciones: Object.entries(TRANSMISIONES).map(([valor, t]) => ({ valor, texto: t.nombre, detalle: t.detalle })),
      },
      { nombre: "gama", etiqueta: "Gama", tipo: "vista", soloVista: true, completo: true },
    ],
    // La gama se calcula sola con la marca, el modelo, el año y la clase de auto
    alAbrir: (raiz) => conectarGama(raiz),
  },
  mecanicos: {
    ruta: "/mecanicos", singular: "mecánico", eliminaSoloAdmin: true,
    grupos: () => {
      const ocupados = mecanicosOcupados();
      return {
        de: (m) => (!m.activo ? "inactivo" : ocupados.has(m.id) ? "ocupado" : "libre"), claves: ["libre", "ocupado", "inactivo"],
        nombre: (e) => NOMBRE_DISPONIBLE[e], insignia: (e) => NOMBRE_DISPONIBLE[e],
        todas: "Todos", etiqueta: "Disponibilidad", singular: "mecánico", plural: "mecánicos",
      };
    },
    // Se muestran como una colección de tarjetas, no como tabla
    tarjeta: (m) => {
      const nivel = nivelDe(m.creditos);
      const siguiente = NIVELES[NIVELES.indexOf(nivel) + 1];
      const progreso = siguiente ? Math.round(((m.creditos - nivel.minimo) / (siguiente.minimo - nivel.minimo)) * 100) : 100;
      const ocupado = mecanicosOcupados().get(m.id);
      const taller = porId(estado.datos.talleres, m.taller_id);
      return `
        <div class="tarjeta-mecanico ${m.activo ? "" : "inactivo"}">
          <div class="cara-mecanico">
            <span class="avatar avatar-grande">${esc(iniciales(m.nombre))}</span>
            <div class="celda-doble"><strong>${esc(m.nombre)}</strong><span>${esc(m.especialidad || "Sin especialidad")}</span></div>
          </div>
          <div class="fila-insignias">${insigniaNivel(m.creditos)}${m.solo_ayudante ? `<span class="insignia insignia-ayudante">${icono("perfil")}Solo ayudante</span>` : ""}
            ${!m.activo ? `<span class="insignia insignia-neutra">Inactivo</span>`
              : ocupado ? `<span class="insignia insignia-premium">${icono("ordenes")}Proyecto #${ocupado}</span>`
              : `<span class="insignia insignia-ok">${icono("check")}Disponible</span>`}</div>
          <div class="progreso-creditos" title="${siguiente ? `Le faltan ${siguiente.minimo - m.creditos} créditos para ${siguiente.nombre}` : "Nivel más alto"}">
            <div class="barra-creditos"><span style="width:${progreso}%"></span></div>
            <span>${m.creditos} créditos${siguiente ? ` · ${siguiente.nombre} en ${siguiente.minimo}` : " · nivel máximo"}</span>
          </div>
          <ul class="datos-tarea">
            <li>${icono("taller")}<span>${esc(taller?.nombre ?? "Sin taller")}</span></li>
            <li>${icono("perfil")}<span class="mono">${esc(m.telefono || "Sin teléfono")}</span></li>
            ${m.correo ? `<li>${icono("correo")}<span>${esc(m.correo)}</span></li>` : ""}
          </ul>
        </div>`;
    },
    columnas: [
      { titulo: "Nombre", valor: (m) => `<div class="mecanico-mini"><span class="avatar">${esc(iniciales(m.nombre))}</span><div class="celda-doble"><strong>${esc(m.nombre)}</strong><span>${esc(m.especialidad || "Sin especialidad")}</span></div></div>` },
      { titulo: "Nivel", valor: (m) => `${insigniaNivel(m.creditos)}${m.solo_ayudante ? " " + `<span class="insignia insignia-ayudante">${icono("perfil")}Solo ayudante</span>` : ""} <span class="texto-tenue">${m.creditos} cr.</span>` },
      { titulo: "Estado", valor: (m) => (m.activo ? `<span class="insignia insignia-ok">Activo</span>` : `<span class="insignia insignia-neutra">Inactivo</span>`) },
      { titulo: "Taller", valor: (m) => esc(porId(estado.datos.talleres, m.taller_id)?.nombre ?? "Sin taller") },
      { titulo: "Teléfono", valor: (m) => `<span class="mono">${esc(m.telefono || "—")}</span>` },
      { titulo: "En curso", clase: "numero", valor: (m) => cantidad(ordenesActivas(), "mecanico_id", m.id) },
    ],
    texto: (m) => `${m.nombre} ${m.especialidad ?? ""} ${m.nivel} ${m.solo_ayudante ? "ayudante" : ""} ${m.correo ?? ""} ${porId(estado.datos.talleres, m.taller_id)?.nombre ?? ""}`,
    nombre: (m) => m.nombre,
    ayudaEliminar: "Si ya tiene órdenes no se puede eliminar; en ese caso edítelo y desmarque «Activo».",
    campos: () => [
      { nombre: "nombre", etiqueta: "Nombre completo", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "especialidad", etiqueta: "Especialidad", maxlength: 60 },
      { nombre: "telefono", etiqueta: "Teléfono", tipo: "tel", maxlength: 20 },
      { nombre: "correo", etiqueta: "Correo", tipo: "email", maxlength: 100 },
      { nombre: "fecha_contratacion", etiqueta: "Fecha de contratación", tipo: "date", max: hoy() },
      {
        nombre: "taller_id", etiqueta: "Taller donde trabaja", tipo: "select", textoVacio: "Sin taller",
        opciones: estado.datos.talleres.filter((t) => t.activo).map((t) => ({
          valor: t.id, texto: t.ubicacion === "externo" ? `${t.nombre} (afuera)` : t.nombre,
        })),
      },
      { nombre: "activo", etiqueta: "Activo (puede recibir órdenes)", tipo: "checkbox", porDefecto: true, completo: true },
      { nombre: "solo_ayudante", etiqueta: "Solo ayudante (va en el equipo de un líder, nunca dirige)", tipo: "checkbox", completo: true },
    ],
  },
  repuestos: {
    ruta: "/repuestos", singular: "repuesto",
    grupos: {
      de: (r) => (r.existencia === 0 ? "agotado" : r.existencia <= POCA_EXISTENCIA ? "poca" : "buena"), claves: ["agotado", "poca", "buena"],
      nombre: (e) => NOMBRE_EXISTENCIA[e], detalleTodas: (lista) => `${dinero(lista.reduce((s, r) => s + r.precio * r.existencia, 0))} en bodega`,
      insignia: (e) => `<span class="insignia ${{ agotado: "insignia-peligro", poca: "insignia-baja", buena: "insignia-ok" }[e]}">${NOMBRE_EXISTENCIA[e]}</span>`,
      todas: "Todos", etiqueta: "Existencia", singular: "repuesto", plural: "repuestos",
    },
    accionExtra: { icono: "enviar", etiqueta: "Enviar a un proyecto", hacer: (r) => enviarMaterial(r) },
    columnas: [
      { titulo: "Repuesto", valor: (r) => `<div class="celda-doble"><strong>${esc(r.nombre)}</strong><span class="mono">${esc(r.codigo ?? "")}</span></div>` },
      { titulo: "Proveedor", valor: (r) => r.costo ? `<div class="celda-doble"><strong>${dinero(r.costo)}</strong><span class="mono">tanda ${esc(r.tanda ?? "—")}</span></div>` : `<span class="texto-tenue">—</span>` },
      { titulo: "Precio", clase: "numero", valor: (r) => dinero(r.precio) },
      { titulo: "Existencia", valor: (r) => `<div class="nivel-existencia" style="--tono:var(--${tonoExistencia(r.existencia)});--nivel:${Math.min(1, r.existencia / (POCA_EXISTENCIA * 4))}"><strong>${r.existencia || "Agotado"}</strong><i></i></div>` },
      { titulo: "Valor en bodega", clase: "numero", valor: (r) => dinero(r.precio * r.existencia) },
    ],
    texto: (r) => r.nombre,
    nombre: (r) => r.nombre,
    campos: () => [
      { nombre: "nombre", etiqueta: "Nombre", requerido: true, minlength: 2, maxlength: 100, completo: true },
      { nombre: "precio", etiqueta: "Precio (L)", tipo: "number", requerido: true, min: 1, paso: 1 },
      { nombre: "existencia", etiqueta: "Existencia", tipo: "number", requerido: true, min: 0, paso: 1, porDefecto: 0 },
      { nombre: "costo", etiqueta: "Costo del proveedor (L)", tipo: "number", min: 0.01, paso: "any" },
      { nombre: "tanda", etiqueta: "Tanda (lote)", maxlength: 40 },
    ],
  },
  talleres: {
    ruta: "/talleres", singular: "taller",
    grupos: {
      de: (t) => t.ubicacion, claves: ["edificio", "externo"], nombre: (u) => UBICACIONES[u].nombre,
      insignia: (u) => `<span class="insignia ${UBICACIONES[u].clase}">${icono(UBICACIONES[u].icono)}${UBICACIONES[u].nombre}</span>`,
      todas: "Todos los talleres", etiqueta: "Ubicación", singular: "taller", plural: "talleres",
    },
    columnas: [
      { titulo: "Taller", valor: (t) => `<div class="celda-doble"><strong>${esc(t.nombre)}</strong><span>${t.ubicacion === "externo" ? esc(t.direccion) : "En el edificio del taller"}</span></div>` },
      { titulo: "Encargado", valor: (t) => `<div class="celda-doble"><strong>${esc(t.encargado || "Sin encargado")}</strong><span class="mono">${esc(t.telefono || "—")}</span></div>` },
      { titulo: "Horario", valor: (t) => esc(t.horario || "—") },
      { titulo: "Capacidad", clase: "numero", valor: (t) => (t.capacidad ? `${t.capacidad} autos` : "—") },
      { titulo: "Mecánicos", clase: "numero", valor: (t) => t.mecanicos },
      { titulo: "Estado", valor: (t) => (t.activo ? `<span class="insignia insignia-ok">Abierto</span>` : `<span class="insignia insignia-neutra">Cerrado</span>`) },
    ],
    texto: (t) => `${t.nombre} ${t.direccion ?? ""} ${UBICACIONES[t.ubicacion].nombre} ${t.encargado ?? ""} ${t.telefono ?? ""} ${t.horario ?? ""}`,
    nombre: (t) => t.nombre,
    ayudaEliminar: "Si tiene mecánicos no se puede eliminar; cámbielos de taller primero.",
    alAbrir: (raiz) => conectarGrupos(raiz, "ubicacion", { externo: ["externo"], edificio: [] }),
    campos: () => [
      { nombre: "nombre", etiqueta: "Nombre", requerido: true, minlength: 3, maxlength: 80, completo: true },
      {
        nombre: "ubicacion", etiqueta: "¿Dónde está?", tipo: "radios", numerico: false, requerido: true, completo: true, enLinea: true,
        porDefecto: "edificio",
        opciones: [
          { valor: "edificio", texto: "En el edificio", detalle: "Todos están en el mismo lugar: no lleva dirección" },
          { valor: "externo", texto: "Taller de afuera", detalle: "Fuera del edificio: rectificadora, pintura, etc." },
        ],
      },
      { nombre: "direccion", etiqueta: "Dirección", requerido: true, minlength: 5, maxlength: 200, completo: true, grupo: "externo" },
      { nombre: "telefono", etiqueta: "Teléfono", tipo: "tel", maxlength: 20 },
      { nombre: "encargado", etiqueta: "Encargado", maxlength: 100 },
      { nombre: "horario", etiqueta: "Horario", maxlength: 120, completo: true, ayuda: "Ejemplo: lunes a viernes, 8:00 a. m. a 5:00 p. m." },
      { nombre: "capacidad", etiqueta: "Capacidad (vehículos a la vez)", tipo: "number", min: 1, max: 200, paso: 1 },
      { nombre: "activo", etiqueta: "Abierto (atiende vehículos)", tipo: "checkbox", porDefecto: true },
    ],
  },
  usuarios: {
    ruta: "/usuarios", singular: "cuenta", femenino: true, sinEditar: true,
    grupos: {
      de: (u) => u.rol, claves: ["administrador", "recepcion", "mecanico", "auxiliar"], nombre: (r) => NOMBRE_ROL[r],
      insignia: (r) => `<span>${NOMBRE_ROL[r]}</span>`, todas: "Todas", etiqueta: "Rol", singular: "cuenta", plural: "cuentas",
    },
    columnas: [
      { titulo: "Usuario", valor: (u) => `<strong class="mono">${esc(u.username)}</strong>` },
      { titulo: "Nombre", valor: (u) => esc(u.nombre || "—") },
      { titulo: "Rol", valor: (u) => `<span class="insignia ${{ mecanico: "insignia-baja", administrador: "insignia-lujo", auxiliar: "insignia-ok" }[u.rol] ?? "insignia-premium"}">${esc(ROLES[u.rol])}</span>` },
      { titulo: "Mecánico vinculado", valor: (u) => esc(u.mecanico || "—") },
      { titulo: "Correo", valor: (u) => u.correo ? esc(u.correo)
        : u.correo_ficha ? `<div class="celda-doble"><span>${esc(u.correo_ficha)}</span><span>De su ficha</span></div>` : `<span class="texto-tenue">Sin correo</span>` },
    ],
    accionExtra: { icono: "correo", etiqueta: "Correo para recuperar la contraseña", hacer: (u) => abrirFormulario({
      titulo: "Correo de la cuenta", subtitulo: u.username, valores: { correo: u.correo },
      campos: [{ nombre: "correo", etiqueta: "Correo", tipo: "email", maxlength: 100, completo: true, autocompletar: "off",
        ayuda: u.correo_ficha ? `Si queda vacío se usa el de su ficha: ${u.correo_ficha}` : "Ahí llega el código para recuperar la contraseña" }],
      enviar: (datos) => api(`/usuarios/${u.id}/correo`, { metodo: "PUT", datos: { correo: datos.correo || null } }),
      alTerminar: () => aviso("Correo guardado"),
    }) },
    texto: (u) => `${u.username} ${u.nombre ?? ""} ${ROLES[u.rol]} ${u.mecanico ?? ""} ${u.correo ?? u.correo_ficha ?? ""}`,
    nombre: (u) => u.username,
    campos: () => {
      const conCuenta = new Set(estado.datos.usuarios.map((u) => u.mecanico_id));
      return [
        { nombre: "username", etiqueta: "Usuario", requerido: true, minlength: 3, maxlength: 30, patron: "[A-Za-z0-9_]+", autocompletar: "off", ayuda: "Letras, números y guion bajo" },
        { nombre: "password", etiqueta: "Contraseña inicial (8 o más, con letras y números)", tipo: "password", requerido: true, minlength: 8, maxlength: 72, autocompletar: "new-password" },
        {
          nombre: "rol", etiqueta: "Rol", tipo: "select", numerico: false, requerido: true,
          opciones: Object.entries(ROLES).map(([valor, texto]) => ({ valor, texto })),
        },
        { nombre: "nombre", etiqueta: "Nombre para mostrar", maxlength: 100 },
        { nombre: "correo", etiqueta: "Correo", tipo: "email", maxlength: 100, autocompletar: "off", ayuda: "Ahí llega el código para recuperar la contraseña" },
        {
          nombre: "mecanico_id", etiqueta: "Ficha de mecánico", tipo: "select", completo: true, textoVacio: "Ninguna",
          opciones: estado.datos.mecanicos.filter((m) => !conCuenta.has(m.id)).map((m) => ({ valor: m.id, texto: `${m.nombre} · ${m.nivel}` })),
          ayuda: "Solo para cuentas de mecánico: así ve sus propios trabajos",
        },
      ];
    },
  },
};

const nuevoTexto = (modulo) => `${modulo.femenino ? "Nueva" : "Nuevo"} ${modulo.singular}`;

const NOMBRE_ESCALA = (clave) => (clave === "sin" ? "Sin vehículos" : CATEGORIAS[clave].nombre);

/**
 * Estaciones: la fila de neón con que abre cada sección. Cada una muestra una cantidad y, si se puede tocar,
 * también filtra (datos: atributo data-… que ya escucha la sección) o lleva a otra sección (href).
 */
function estaciones(lista, etiqueta) {
  return `<nav class="panel estaciones" aria-label="${esc(etiqueta)}" style="--cuantas:${lista.length}">${lista.map((e) => {
    const cuerpo = `${icono(e.icono)}<strong class="cifra">${e.n}</strong><span class="nombre-estacion">${e.texto}${e.detalle ? `<small>${e.detalle}</small>` : ""}</span>`;
    const atributos = `class="estacion ${e.activa ? "activa" : ""} ${e.n === 0 ? "vacia" : ""}" style="--tono:var(--${e.tono})"`;
    if (e.datos) return `<button type="button" ${atributos} ${e.datos} ${"activa" in e ? `aria-pressed="${e.activa}"` : ""}>${cuerpo}</button>`;
    return e.href ? `<a href="${e.href}" ${atributos}>${cuerpo}</a>` : `<div ${atributos}>${cuerpo}</div>`;
  }).join("")}</nav>`;
}

// Color e ícono de cada grupo en las estaciones de los registros
const ESTILO_GRUPO = {
  todas: ["acento-texto", null], estandar: ["entregado", "vehiculos"], premium: ["recibido", "estrella"], lujo: ["oro", "estrella"], sin: ["peligro", "clientes"],
  mecanica: ["reparacion", "engranaje"], automatica: ["recibido", "vehiculos"], electrica: ["listo", "vehiculos"], hibrida: ["turquesa", "vehiculos"],
  edificio: ["listo", "taller"], externo: ["recibido", "camion"],
  agotado: ["peligro", "alerta"], poca: ["reparacion", "caja"], buena: ["listo", "check"],
  libre: ["listo", "check"], ocupado: ["reparacion", "ordenes"], inactivo: ["entregado", "perfil"],
  administrador: ["oro", "escudo"], recepcion: ["recibido", "perfil"], mecanico: ["reparacion", "mecanicos"], auxiliar: ["listo", "camion"],
};

function pintarModulo(clave) {
  const modulo = MODULOS[clave];
  const termino = estado.busqueda.toLowerCase();
  // Algunas tablas se organizan por grupos: clientes y vehículos por escala de trabajo,
  // talleres por ubicación (en el edificio o afuera)
  const g = typeof modulo.grupos === "function" ? modulo.grupos() : modulo.grupos;
  const escalas = g ? g.claves : [];
  estado.filtroEscala ??= {};
  // Si la tabla se puede clasificar de varias formas, cada forma recuerda su propio filtro
  const claveFiltro = modulo.clasificaciones ? `${clave}:${estado.clasificacion?.[clave] ?? modulo.clasificaciones[0][0]}` : clave;
  const filtroEscala = g ? estado.filtroEscala[claveFiltro] ?? "todas" : "todas";
  let filas = estado.datos[clave].filter((item) => modulo.texto(item).toLowerCase().includes(termino));
  if (g) {
    if (filtroEscala !== "todas") filas = filas.filter((item) => g.de(item) === filtroEscala);
    filas = [...filas].sort((a, b) => escalas.indexOf(g.de(a)) - escalas.indexOf(g.de(b)));
  }
  // Clientes y vehículos: recepción los registra, pero solo la administración los edita o elimina
  const puedeCambiar = !modulo.editaSoloAdmin || estado.yo.rol === "administrador";
  const puedeEliminar = puedeCambiar && (!modulo.eliminaSoloAdmin || estado.yo.rol === "administrador");
  const columnas = modulo.columnas.length + 1;

  const filaHTML = (item) => `
          <tr>
            ${modulo.columnas.map((c) => `<td class="${c.clase ?? ""}">${c.valor(item)}</td>`).join("")}
            <td class="acciones-fila">
              ${modulo.accionExtra ? `<button type="button" class="boton boton-icono" data-extra="${item.id}" aria-label="${esc(modulo.accionExtra.etiqueta)}" title="${esc(modulo.accionExtra.etiqueta)}">${icono(modulo.accionExtra.icono)}</button>` : ""}
              ${modulo.sinEditar || !puedeCambiar ? "" : `<button type="button" class="boton boton-icono" data-editar="${item.id}" aria-label="Editar">${icono("editar")}</button>`}
              ${puedeEliminar ? `<button type="button" class="boton boton-icono peligro" data-eliminar="${item.id}" aria-label="Eliminar">${icono("borrar")}</button>` : ""}
            </td>
          </tr>`;
  const botonesTarjeta = (item) => `
          <div class="acciones-tarjeta">
            ${modulo.sinEditar || !puedeCambiar ? "" : `<button type="button" class="boton boton-secundario boton-chico" data-editar="${item.id}">${icono("editar")} Editar</button>`}
            ${puedeEliminar ? `<button type="button" class="boton boton-icono peligro" data-eliminar="${item.id}" aria-label="Eliminar">${icono("borrar")}</button>` : ""}
          </div>`;
  // Sin buscar, cada tabla (o cada escala) muestra sus primeras filas y «+X …» para ver el resto
  const nombresModulo = [modulo.singular, g?.plural ?? `${modulo.singular}s`];
  const LIMITE_TABLA = 8;
  const filasConMas = (llave, items) => {
    if (termino || items.length <= LIMITE_TABLA + 1) return items.map(filaHTML).join("");
    const completa = listasCompletas.has(llave);
    return `${(completa ? items : items.slice(0, LIMITE_TABLA)).map(filaHTML).join("")}
          <tr class="fila-mas"><td colspan="${columnas}">${botonVerMas(llave, items.length - LIMITE_TABLA, nombresModulo, completa)}</td></tr>`;
  };
  // Con «Todas» se muestra un encabezado por escala; con un filtro, solo esa escala
  const cuerpo = g && filtroEscala === "todas"
    ? escalas.map((e) => {
        const deGrupo = filas.filter((item) => g.de(item) === e);
        if (!deGrupo.length) return "";
        return `<tr class="fila-grupo"><td colspan="${columnas}">${g.insignia(e)}
          <span>${deGrupo.length} ${deGrupo.length === 1 ? g.singular : g.plural}</span></td></tr>${filasConMas(`${claveFiltro}|${e}`, deGrupo)}`;
      }).join("")
    : filasConMas(`${claveFiltro}|${filtroEscala}`, filas);
  const selectorClasificacion = modulo.clasificaciones ? `
        <div class="clasificar-por"><span>Clasificar por</span>
          ${modulo.clasificaciones.map(([valor, texto]) => `<button type="button" class="pestana-filtro ${valor === (estado.clasificacion?.[clave] ?? modulo.clasificaciones[0][0]) ? "activa" : ""}" data-clasificar="${valor}">${texto}</button>`).join("")}
        </div>` : "";
  const registros = estado.datos[clave];
  const tablero = g ? estaciones(["todas", ...escalas].map((e) => ({
    tono: ESTILO_GRUPO[e][0], icono: ESTILO_GRUPO[e][1] ?? estado.vistas[clave].icono, texto: e === "todas" ? g.todas : g.nombre(e),
    n: e === "todas" ? registros.length : registros.filter((item) => g.de(item) === e).length,
    detalle: e === "todas" ? g.detalleTodas?.(registros) : "", datos: `data-escala="${e}"`, activa: e === filtroEscala,
  })), g.etiqueta) : "";

  $("#vista").innerHTML = `
    ${tablero}
    <section class="panel">
      <div class="barra-herramientas">
        <label class="buscador">${icono("buscar")}
          <input id="busqueda" type="search" placeholder="Buscar ${esc(modulo.singular)}…" value="${esc(estado.busqueda)}" aria-label="Buscar" />
        </label>
        ${selectorClasificacion}
        <span class="conteo">${filas.length} de ${estado.datos[clave].length}</span>
      </div>
      ${filas.length && modulo.tarjeta ? `
      ${(termino ? (l, i, n, dibujar) => dibujar(i) : conMas)(`${claveFiltro}|tarjetas`, filas, nombresModulo, (lista) => `<div class="coleccion-tarjetas">${lista.map((item) => `<article class="panel carta">${modulo.tarjeta(item)}${botonesTarjeta(item)}</article>`).join("")}</div>`)}`
      : filas.length ? `
      <div class="tabla-contenedor"><table>
        <thead><tr>${modulo.columnas.map((c) => `<th class="${c.clase ?? ""}">${c.titulo}</th>`).join("")}<th></th></tr></thead>
        <tbody>${cuerpo}
        </tbody>
      </table></div>` : `
      <div class="vacio">${icono(clave)}<strong>${termino || filtroEscala !== "todas" ? "Sin resultados" : `Todavía no hay ${esc(estado.vistas[clave].titulo.toLowerCase())}`}</strong>
        <span>${termino || filtroEscala !== "todas" ? "Pruebe con otra búsqueda u otro filtro." : `Use el botón «${esc(nuevoTexto(modulo))}» para agregar.`}</span></div>`}
    </section>`;

  conectarBusqueda();
  $("#vista").querySelectorAll("[data-escala]").forEach((boton) =>
    boton.addEventListener("click", () => { estado.filtroEscala[claveFiltro] = boton.dataset.escala; pintarModulo(clave); })
  );
  $("#vista").querySelectorAll("[data-clasificar]").forEach((boton) =>
    boton.addEventListener("click", () => { (estado.clasificacion ??= {})[clave] = boton.dataset.clasificar; pintarModulo(clave); })
  );
  $("#vista").querySelectorAll("[data-editar]").forEach((boton) =>
    boton.addEventListener("click", () => formularioModulo(clave, porId(estado.datos[clave], Number(boton.dataset.editar))))
  );
  $("#vista").querySelectorAll("[data-eliminar]").forEach((boton) =>
    boton.addEventListener("click", () => eliminarRegistro(clave, porId(estado.datos[clave], Number(boton.dataset.eliminar))))
  );
  $("#vista").querySelectorAll("[data-extra]").forEach((boton) =>
    boton.addEventListener("click", () => modulo.accionExtra.hacer(porId(estado.datos[clave], Number(boton.dataset.extra))))
  );
}

function formularioModulo(clave, registro) {
  const modulo = MODULOS[clave];
  abrirFormulario({
    titulo: registro ? `Editar ${modulo.singular}` : nuevoTexto(modulo),
    subtitulo: registro ? modulo.nombre(registro) : "",
    campos: modulo.campos(),
    valores: registro ?? {},
    textoBoton: registro ? "Guardar cambios" : `Crear ${modulo.singular}`,
    enviar: async (datos) => {
      await api(registro ? `${modulo.ruta}/${registro.id}` : modulo.ruta, { metodo: registro ? "PUT" : "POST", datos });
      const creado = `${modulo.singular[0].toUpperCase()}${modulo.singular.slice(1)} ${modulo.femenino ? "creada" : "creado"}`;
      aviso(registro ? "Cambios guardados" : creado);
    },
  });
  modulo.alAbrir?.(dialogo);
}

async function eliminarRegistro(clave, registro) {
  const modulo = MODULOS[clave];
  const seguro = await confirmar({
    titulo: `¿Eliminar ${modulo.femenino ? "la" : "el"} ${modulo.singular}?`,
    texto: `Se eliminará «${modulo.nombre(registro)}». Esta acción no se puede deshacer.${modulo.ayudaEliminar ? ` ${modulo.ayudaEliminar}` : ""}`,
  });
  if (!seguro) return;
  const resultado = await intentar(() => api(`${modulo.ruta}/${registro.id}`, { metodo: "DELETE" }));
  if (resultado) {
    aviso(resultado.mensaje);
    await refrescar();
  }
}

function conectarBusqueda() {
  const entrada = $("#busqueda");
  if (!entrada) return;
  entrada.addEventListener("input", () => {
    estado.busqueda = entrada.value;
    const posicion = entrada.selectionStart;
    pintarVista();
    const nueva = $("#busqueda");
    nueva.focus();
    nueva.setSelectionRange(posicion, posicion);
  });
}

// ===================== Personal: órdenes =====================
function textoVehiculo(vehiculo) {
  return vehiculo ? `${vehiculo.marca} ${vehiculo.modelo} ${vehiculo.anio}` : "Vehículo eliminado";
}

function tarjetaOrden(orden) {
  const vehiculo = porId(estado.datos.vehiculos, orden.vehiculo_id);
  const mecanico = porId(estado.datos.mecanicos, orden.mecanico_id);
  const categoria = insigniasAuto(vehiculo);
  return `
    <button type="button" class="tarjeta-orden" data-orden="${orden.id}">
      <div class="arriba"><span class="placa">${esc(vehiculo?.placa ?? "—")}</span>${categoria}<span class="numero-orden">#${orden.id}</span></div>
      <div class="vehiculo">${esc(textoVehiculo(vehiculo))}</div>
      <div class="diagnostico">${esc(orden.diagnostico || "Sin diagnóstico")}</div>
      ${orden.estado !== "entregado" ? `<div class="limite-tarjeta">${insigniaLimite(orden.fecha_limite, orden.estado)}</div>` : ""}
      <div class="abajo">
        <span class="mecanico-mini"><span class="avatar">${esc(iniciales(mecanico?.nombre))}</span><span>${esc(mecanico?.nombre ?? "—")}</span>${orden.equipo.length ? `<span class="mas-equipo" title="Equipo de ${orden.equipo.length + 1}">+${orden.equipo.length}</span>` : ""}</span>
        <span>${orden.calificacion ? esc(nombreCalificacion(orden.calificacion)) : fecha(orden.fecha_ingreso)}</span>
      </div>
    </button>`;
}

function textoOrden(orden) {
  const vehiculo = porId(estado.datos.vehiculos, orden.vehiculo_id);
  const cliente = vehiculo && porId(estado.datos.clientes, vehiculo.cliente_id);
  const mecanico = porId(estado.datos.mecanicos, orden.mecanico_id);
  return `#${orden.id} ${vehiculo?.placa} ${textoVehiculo(vehiculo)} ${cliente?.nombre} ${mecanico?.nombre} ${orden.diagnostico}`.toLowerCase();
}

// ===================== Proyectos: tablero de la semana e historial =====================
const MAXIMO_COLUMNA = 3;
const isoLocal = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
/** Lunes de la semana en curso (AAAA-MM-DD). */
function inicioSemana() {
  const d = new Date(`${hoy()}T00:00:00`);
  d.setDate(d.getDate() - ((d.getDay() + 6) % 7));
  return isoLocal(d);
}
const entregadaEn = (o) => o.fecha_entrega ?? o.fecha_ingreso;
/** En el tablero: lo que sigue en el taller y lo entregado esta semana. Lo demás vive en el historial. */
const enTablero = (o) => o.estado !== "entregado" || entregadaEn(o) >= inicioSemana();
/** Primero lo que hay que entregar antes; sin fecha límite, el que lleva más tiempo esperando. */
function porUrgencia(a, b) {
  if (a.estado === "entregado") return entregadaEn(b).localeCompare(entregadaEn(a)) || b.id - a.id;
  if (a.fecha_limite && b.fecha_limite) return a.fecha_limite.localeCompare(b.fecha_limite) || a.id - b.id;
  if (a.fecha_limite || b.fecha_limite) return a.fecha_limite ? -1 : 1;
  return a.fecha_ingreso.localeCompare(b.fecha_ingreso) || a.id - b.id;
}

function pintarOrdenes() {
  const termino = estado.busqueda.toLowerCase();
  const todas = estado.datos.ordenes.filter((o) => textoOrden(o).includes(termino));
  const tablero = todas.filter(enTablero);
  const historial = todas.filter((o) => !enTablero(o));
  const vista = estado.vistaProyectos === "historial" ? "historial" : "tablero";
  const abierta = vista === "tablero" && ESTADOS.find((e) => e.clave === estado.columnaProyectos);

  const pestanas = `<div class="pestanas-filtro" role="tablist" aria-label="Proyectos">
      <button type="button" class="pestana-filtro ${vista === "tablero" ? "activa" : ""}" data-vista-proyectos="tablero">${icono("calendario")}Esta semana <span class="cuenta-pestana">${tablero.length}</span></button>
      <button type="button" class="pestana-filtro ${vista === "historial" ? "activa" : ""}" data-vista-proyectos="historial">${icono("reloj")}Historial <span class="cuenta-pestana">${historial.length}</span></button>
    </div>`;
  const cuerpo = vista === "historial" ? historialProyectos(historial, Boolean(termino))
    : abierta ? pantallaColumna(abierta, tablero.filter((o) => o.estado === abierta.clave).sort(porUrgencia))
    : `<div class="tablero">${ESTADOS.map((e) => columnaTablero(e, tablero.filter((o) => o.estado === e.clave).sort(porUrgencia), historial.length)).join("")}</div>
      ${seccionUrgentes(tablero)}`;

  $("#vista").innerHTML = `
    <div class="filtros-ordenes">
      ${pestanas}
      <label class="buscador">${icono("buscar")}
        <input id="busqueda" type="search" placeholder="Buscar por placa, cliente, mecánico…" value="${esc(estado.busqueda)}" aria-label="Buscar proyecto" />
      </label>
    </div>
    ${cuerpo}`;

  conectarBusqueda();
  conectarTarjetasOrden();
  const raiz = $("#vista");
  raiz.querySelectorAll("[data-vista-proyectos]").forEach((b) => b.addEventListener("click", () => {
    estado.vistaProyectos = b.dataset.vistaProyectos;
    estado.columnaProyectos = null;
    pintarOrdenes();
  }));
  raiz.querySelectorAll("[data-abrir-columna]").forEach((b) => b.addEventListener("click", () => {
    estado.columnaProyectos = b.dataset.abrirColumna;
    estado.cartaProyectos = 0;
    pintarOrdenes();
    $("#vista").scrollIntoView({ block: "start", behavior: "smooth" });
  }));
  raiz.querySelector("[data-cerrar-columna]")?.addEventListener("click", () => { estado.columnaProyectos = null; pintarOrdenes(); });
  if (abierta) conectarCinta();
}

function cabezaColumna(e, n) {
  return `<header class="cabeza-columna"><span class="icono-columna">${icono(e.icono)}</span><h2>${e.nombre}</h2><span class="cuenta">${n}</span></header>`;
}

function columnaTablero(e, lista, enHistorial) {
  const resto = lista.length - MAXIMO_COLUMNA;
  const paraHistorial = e.clave === "entregado" && enHistorial
    ? `<button type="button" class="ir-historial" data-vista-proyectos="historial">${icono("reloj")}Semanas anteriores <span>${enHistorial}</span></button>` : "";
  return `
    <section class="columna-tablero" style="--tono:${e.color}">
      ${cabezaColumna(e, lista.length)}
      ${!lista.length ? `<p class="vacio-chico">${e.clave === "entregado" ? "Nada entregado esta semana" : "Sin proyectos"}</p>` : lista.slice(0, MAXIMO_COLUMNA).map(tarjetaOrden).join("")}
      ${resto > 0 ? `<button type="button" class="mas-proyectos" data-abrir-columna="${esc(e.clave)}" aria-label="Ver los ${lista.length} proyectos de ${e.nombre}">
          <span class="pila-mas" aria-hidden="true"></span><strong>+${resto} ${resto === 1 ? "proyecto" : "proyectos"}</strong>${icono("flecha")}</button>` : ""}
      ${paraHistorial}
    </section>`;
}

/** Debajo del tablero: lo que ya se pasó de su fecha límite y lo que vence en los próximos dos días. */
function seccionUrgentes(lista) {
  const activos = lista.filter((o) => o.estado !== "entregado" && o.fecha_limite).sort(porUrgencia);
  const retrasados = activos.filter(estaVencido);
  const porVencer = activos.filter((o) => !estaVencido(o) && diasPara(o.fecha_limite) <= 2);
  const grupo = (titulo, icon, tono, items) => !items.length ? "" : `
    <div class="grupo-urgente" style="--tono:${tono}">
      <h3>${icono(icon)}${titulo}<span class="cuenta">${items.length}</span></h3>
      ${conMas(`urgentes|${titulo}`, items, ["proyecto", "proyectos"], (lista) => `<div class="rejilla-urgentes">${lista.map(tarjetaOrden).join("")}</div>`)}
    </div>`;
  return `
    <section class="panel seccion-urgentes ${retrasados.length + porVencer.length ? "" : "sin-urgentes"}">
      <header class="cabeza-urgentes"><span class="icono-columna">${icono("alerta")}</span><h2>Retrasados e importantes</h2>
        <span class="cuenta">${retrasados.length + porVencer.length}</span></header>
      ${retrasados.length + porVencer.length
        ? grupo("Retrasados", "reloj", "var(--peligro)", retrasados) + grupo("Por vencer", "calendario", "var(--oro)", porVencer)
        : `<p class="vacio-chico">${icono("check")}Todo va a tiempo</p>`}
    </section>`;
}

/** Tarjeta grande para la baraja de una columna abierta. */
function tarjetaProyecto(o) {
  const v = porId(estado.datos.vehiculos, o.vehiculo_id);
  const cliente = v && porId(estado.datos.clientes, v.cliente_id);
  const lider = porId(estado.datos.mecanicos, o.mecanico_id);
  const dato = (titulo, valor) => `<div class="dato-proyecto"><small>${titulo}</small>${valor}</div>`;
  return `
    <article class="panel tarjeta-proyecto">
      <div class="arriba"><span class="placa">${esc(v?.placa ?? "—")}</span>${insigniasAuto(v)}<span class="numero-orden">#${o.id}</span></div>
      <strong class="vehiculo">${esc(textoVehiculo(v))}</strong>
      <span class="texto-tenue">${esc(cliente?.nombre ?? "Cliente sin registrar")}</span>
      <p class="diagnostico-proyecto">${esc(o.diagnostico || "Sin diagnóstico")}</p>
      ${o.indicaciones ? `<p class="indicaciones-proyecto">${icono("info")}<span>${esc(o.indicaciones)}</span></p>` : ""}
      <div class="datos-proyecto">
        ${dato("Ingresó", `<strong>${fecha(o.fecha_ingreso)}</strong>`)}
        ${dato(o.estado === "entregado" ? "Entregado" : "Entrega", o.estado === "entregado" ? `<strong>${fecha(entregadaEn(o))}</strong>` : insigniaLimite(o.fecha_limite, o.estado))}
        ${o.calificacion ? dato("Calificación", insigniaCalificacion(o.calificacion)) : ""}
      </div>
      <div class="lider-culminado"><span class="avatar">${esc(iniciales(lider?.nombre))}</span>
        <div class="principal"><small>Líder</small><strong>${esc(lider?.nombre ?? "—")}</strong></div>
        ${o.equipo.length ? `<span class="mas-equipo">+${o.equipo.length}</span>` : ""}</div>
      <button type="button" class="boton boton-primario abrir-proyecto" data-orden="${o.id}">${icono("ordenes")} Abrir proyecto</button>
    </article>`;
}

/** Una columna a pantalla completa: baraja de cartas y, abajo, la cinta para subir cualquiera al frente. */
function pantallaColumna(e, lista) {
  const tono = (o) => {
    if (o.estado === "entregado" || !o.fecha_limite) return "var(--texto-tenue)";
    const dias = diasPara(o.fecha_limite);
    return dias <= 0 ? "var(--peligro)" : dias <= 2 ? "var(--oro)" : "var(--listo)";
  };
  return `
    <section class="pantalla-columna" style="--tono:${e.color}">
      <div class="encabezado-columna">
        <button type="button" class="boton boton-secundario" data-cerrar-columna>${icono("flecha")} Tablero</button>
        ${cabezaColumna(e, lista.length)}
      </div>
      ${!lista.length ? `<p class="vacio-chico">Sin proyectos</p>` : `
      <div class="baraja baraja-proyectos" id="baraja-proyectos" role="group" aria-label="Proyectos de ${e.nombre}">
        <button type="button" class="flecha-baraja anterior" data-mover-baraja="-1" aria-label="Proyecto anterior">${icono("flecha")}</button>
        <div class="cartas-baraja">${lista.map((o, i) => `<div class="carta-baraja" data-carta="${i}" style="--orden:${Math.min(i, 6)}">${tarjetaProyecto(o)}</div>`).join("")}</div>
        <button type="button" class="flecha-baraja siguiente" data-mover-baraja="1" aria-label="Proyecto siguiente">${icono("flecha")}</button>
        <p class="cuenta-baraja" aria-live="polite"></p>
      </div>
      <div class="cinta-proyectos" role="list" aria-label="Subir un proyecto al frente">${lista.map((o, i) => {
        const v = porId(estado.datos.vehiculos, o.vehiculo_id);
        const cuando = o.estado === "entregado" ? fecha(entregadaEn(o)) : o.fecha_limite ? fecha(o.fecha_limite) : "Sin fecha";
        return `<button type="button" role="listitem" class="linea-cinta" data-subir-carta="${i}" style="--linea:${tono(o)}">
          <span class="placa">${esc(v?.placa ?? "—")}</span><span class="numero-orden">#${o.id}</span><span class="cuando">${cuando}</span></button>`;
      }).join("")}</div>`}
    </section>`;
}

function conectarCinta() {
  const baraja = $("#baraja-proyectos");
  if (!baraja) return;
  const lineas = [...$("#vista").querySelectorAll("[data-subir-carta]")];
  const mostrar = conectarBaraja(baraja, {
    clave: "cartaProyectos",
    alCambiar: (desde, frente) => lineas.forEach((l, i) => l.classList.toggle("en-frente", i >= desde && i < desde + frente)),
  });
  lineas.forEach((linea) => linea.addEventListener("click", () => {
    const i = Number(linea.dataset.subirCarta);
    const carta = baraja.querySelector(`[data-carta="${i}"]`);
    if (!carta.classList.contains("activa")) mostrar(i);
    carta.classList.remove("subiendo");
    void carta.offsetWidth;
    carta.classList.add("subiendo");
    carta.querySelector(".abrir-proyecto")?.focus({ preventScroll: true });
  }));
}

/** Historial: los entregados de semanas anteriores, por año y mes (y por década cuando ya hay diez años). */
function historialProyectos(lista, buscando) {
  if (!lista.length) return `<section class="panel vacio">${icono("reloj")}<p>${buscando ? "Nada coincide con la búsqueda" : "Todavía no hay proyectos de semanas anteriores"}</p></section>`;
  const fila = (o) => {
    const v = porId(estado.datos.vehiculos, o.vehiculo_id);
    const lider = porId(estado.datos.mecanicos, o.mecanico_id);
    return `<button type="button" class="fila-historial-proyecto" data-orden="${o.id}">
      <span class="placa">${esc(v?.placa ?? "—")}</span>
      <span class="celda-doble"><strong>${esc(textoVehiculo(v))}</strong><span>${esc(o.diagnostico || "Sin diagnóstico")}</span></span>
      <span class="mecanico-mini"><span class="avatar">${esc(iniciales(lider?.nombre))}</span><span>${esc(lider?.nombre ?? "—")}</span></span>
      ${o.calificacion ? insigniaCalificacion(o.calificacion) : `<span class="insignia insignia-neutra">Sin calificar</span>`}
      <span class="fecha-historial">${fecha(entregadaEn(o))}</span>
      <span class="numero-orden">#${o.id}</span></button>`;
  };
  const ordenada = [...lista].sort(porUrgencia);
  return `<section class="panel historial-proyectos">${porDecadas("historial-proyectos", ordenada, {
    fechaDe: entregadaEn, nombres: ["proyecto", "proyectos"], buscando,
    contenido: (items) => `<div class="lista-historial-proyectos">${items.map(fila).join("")}</div>`,
  })}</section>`;
}

/** Como porAnioYMes, pero cuando ya hay diez años o más los agrupa primero por década. */
function porDecadas(clave, lista, opciones) {
  const fechaDe = opciones.fechaDe ?? ((x) => x.fecha);
  const anios = new Set(lista.map((x) => fechaDe(x).slice(0, 4)));
  if (anios.size < 10) return porAnioYMes(clave, lista, opciones);
  const decadas = new Map();
  for (const item of lista) {
    const decada = Math.floor(Number(fechaDe(item).slice(0, 4)) / 10) * 10;
    if (!decadas.has(decada)) decadas.set(decada, []);
    decadas.get(decada).push(item);
  }
  const nombres = opciones.nombres ?? ["registro", "registros"];
  return `<div class="historial-anios">${[...decadas.entries()].sort(([a], [b]) => b - a).map(([decada, items], i) => {
    const llave = `${clave}|decada-${decada}`;
    const abierta = opciones.buscando || (periodosAbiertos.get(llave) ?? i === 0);
    return `<details class="anio-cobros decada" data-periodo="${esc(llave)}" ${abierta ? "open" : ""}>
      <summary>${icono("flecha")}<strong class="anio">${decada}–${decada + 9}</strong><span class="texto-tenue">${plural(items.length, ...nombres)}</span></summary>
      <div class="meses-cobros">${porAnioYMes(`${clave}|${decada}`, items, opciones)}</div></details>`;
  }).join("")}</div>`;
}

function conectarTarjetasOrden() {
  $("#vista").querySelectorAll("[data-orden]").forEach((elemento) =>
    elemento.addEventListener("click", () => abrirOrden(Number(elemento.dataset.orden)))
  );
}

/** Mecánicos que ya trabajan en un proyecto activo: Map(mecanico_id → orden_id). */
function mecanicosOcupados(excluirOrdenId) {
  const ocupados = new Map();
  for (const o of estado.datos.ordenes) {
    if (!ESTADOS_EDITABLES.includes(o.estado) || o.id === excluirOrdenId) continue;
    for (const id of [o.mecanico_id, ...o.equipo]) if (!ocupados.has(id)) ocupados.set(id, o.id);
  }
  return ocupados;
}

function camposOrden(orden) {
  // De más fama a menos; los que ya están en otro proyecto activo aparecen como no disponibles
  const ocupados = mecanicosOcupados(orden?.id);
  const yaEstan = new Set(orden ? [orden.mecanico_id, ...orden.equipo] : []);
  const porFama = [...estado.datos.mecanicos]
    .filter((m) => m.activo || yaEstan.has(m.id))
    .sort((a, b) => b.creditos - a.creditos);
  const motivo = (m) => {
    if (yaEstan.has(m.id)) return null;
    if (!m.activo) return "Inactivo";
    return ocupados.has(m.id) ? `No disponible · proyecto #${ocupados.get(m.id)}` : null;
  };
  const opcion = (m) => ({
    valor: m.id,
    texto: m.nombre,
    detalle: `${m.solo_ayudante ? "Solo ayudante · " : ""}${m.nivel} · ${m.creditos} créditos · ${m.especialidad || "Sin especialidad"}`,
    bloqueado: motivo(m),
    datos: { creditos: m.creditos, actual: yaEstan.has(m.id) ? "1" : "" },
  });
  // Vehículos agrupados por escala de trabajo; la escala del proyecto es la de su vehículo
  const vehiculos = [...estado.datos.vehiculos].sort((a, b) =>
    ORDEN_ESCALAS.indexOf(a.categoria) - ORDEN_ESCALAS.indexOf(b.categoria) || a.placa.localeCompare(b.placa));
  return [
    {
      nombre: "escala", etiqueta: "Gama del auto", tipo: "radios", numerico: false, soloVista: true, completo: true, enLinea: true,
      opciones: ORDEN_ESCALAS.map((e) => ({
        valor: e, texto: CATEGORIAS[e].nombre,
        detalle: `${cantidad(estado.datos.vehiculos, "categoria", e)} vehículos · líder ${NIVELES.find((n) => n.categoria === e).nombre} o más`,
      })),
    },
    {
      nombre: "vehiculo_id", etiqueta: "Vehículo", tipo: "select", requerido: true, completo: true,
      opciones: vehiculos.map((v) => ({
        valor: v.id, grupo: CATEGORIAS[v.categoria].nombre,
        texto: `${v.placa} · ${v.marca} ${v.modelo} (${transmisionDe(v.transmision).nombre}) — ${porId(estado.datos.clientes, v.cliente_id)?.nombre ?? ""}`,
      })),
    },
    {
      nombre: "mecanico_id", etiqueta: "Líder", tipo: "radios", requerido: true, completo: true, buscable: true,
      textoBuscar: "Buscar al líder…",
      opciones: porFama.filter((m) => !m.solo_ayudante || m.id === orden?.mecanico_id).map(opcion),
      ayuda: "Técnico para gama media, Maestro para gama de lujo",
    },
    {
      nombre: "equipo", etiqueta: "Acompañantes", tipo: "checks", completo: true, buscable: true,
      textoBuscar: "Buscar acompañantes…", opciones: porFama.map(opcion),
    },
    { nombre: "fecha_ingreso", etiqueta: "Fecha de ingreso", tipo: "date", requerido: true, max: hoy(), porDefecto: hoy() },
    { nombre: "mano_obra", etiqueta: "Mano de obra (L)", tipo: "number", min: 0, paso: 1, porDefecto: 0 },
    {
      nombre: "fecha_limite", etiqueta: "Fecha límite de entrega", tipo: "date", requerido: true, min: orden?.fecha_ingreso ?? hoy(),
    },
    { nombre: "sin_fecha_limite", etiqueta: "No especificó (el cliente no dio fecha)", tipo: "checkbox" },
    { nombre: "diagnostico", etiqueta: "Problema", tipo: "textarea", maxlength: 300, completo: true },
    { nombre: "indicaciones", etiqueta: "Indicaciones del cliente", tipo: "textarea", maxlength: 300, completo: true, ayuda: "Los mecánicos también las ven" },
  ];
}

function formularioOrden(orden) {
  if (!estado.datos.vehiculos.length) {
    aviso("Primero registre un vehículo", "error");
    return;
  }
  abrirFormulario({
    titulo: orden ? `Editar proyecto #${orden.id}` : "Nuevo proyecto de trabajo",
    subtitulo: "",
    campos: camposOrden(orden),
    valores: orden
      ? { ...orden, escala: porId(estado.datos.vehiculos, orden.vehiculo_id)?.categoria, sin_fecha_limite: !orden.fecha_limite }
      : {},
    textoBoton: orden ? "Guardar cambios" : "Crear proyecto",
    enviar: async ({ sin_fecha_limite, ...datos }) => {
      datos.mano_obra ??= 0;
      if (sin_fecha_limite) datos.fecha_limite = null;
      // Si el líder quedó marcado también en el equipo, se quita de ahí
      datos.equipo = datos.equipo.filter((id) => id !== datos.mecanico_id);
      const guardada = await api(orden ? `/ordenes/${orden.id}` : "/ordenes", { metodo: orden ? "PUT" : "POST", datos });
      aviso(orden ? "Proyecto actualizado" : `Proyecto #${guardada.id} creado`);
    },
  });

  // Al elegir el auto se bloquea a quien no tiene nivel para su categoría,
  // y el líder elegido no puede marcarse también como acompañante
  const vehiculo = $("#campo-vehiculo_id", dialogo);
  const bloquear = (opcion, motivo) => {
    const casilla = opcion.querySelector("input");
    casilla.disabled = Boolean(motivo);
    if (motivo) casilla.checked = false;
    opcion.classList.toggle("bloqueada", Boolean(motivo));
    opcion.querySelector(".motivo").textContent = motivo;
  };
  const sincronizar = () => {
    const auto = porId(estado.datos.vehiculos, Number(vehiculo.value));
    dialogo.querySelectorAll('input[name="mecanico_id"]').forEach((radio) => {
      const opcion = radio.closest(".opcion");
      if (opcion.dataset.bloqueado || opcion.dataset.actual) return;
      const sinNivel = auto && !puedeTrabajar(Number(opcion.dataset.creditos), auto.categoria);
      bloquear(opcion, sinNivel ? `Le falta nivel para ${CATEGORIAS[auto.categoria].nombre}` : "");
    });
    const lider = dialogo.querySelector('input[name="mecanico_id"]:checked')?.value;
    dialogo.querySelectorAll('input[name="equipo"]').forEach((casilla) => {
      const opcion = casilla.closest(".opcion");
      if (!opcion.dataset.bloqueado) bloquear(opcion, casilla.value === lider ? "Es el líder" : "");
    });
  };
  vehiculo.addEventListener("change", sincronizar);
  dialogo.querySelectorAll('input[name="mecanico_id"]').forEach((radio) => radio.addEventListener("change", sincronizar));
  sincronizar();

  // Escala del trabajo: se marca sola con el vehículo; al tocarla, filtra la lista de vehículos
  const radiosEscala = dialogo.querySelectorAll('input[name="escala"]');
  const marcarEscala = () => {
    const auto = porId(estado.datos.vehiculos, Number(vehiculo.value));
    radiosEscala.forEach((radio) => (radio.checked = radio.value === auto?.categoria));
  };
  vehiculo.addEventListener("change", marcarEscala);
  radiosEscala.forEach((radio) => radio.addEventListener("change", () => {
    const nombre = CATEGORIAS[radio.value].nombre;
    vehiculo.querySelectorAll("optgroup").forEach((grupo) => {
      const otra = grupo.dataset.grupoOpciones !== nombre;
      grupo.hidden = otra;
      grupo.disabled = otra;
    });
    const auto = porId(estado.datos.vehiculos, Number(vehiculo.value));
    if (auto && auto.categoria !== radio.value) {
      vehiculo.value = "";
      sincronizar();
    }
    vehiculo.focus();
  }));
  marcarEscala();

  // Fecha límite: o se pone una fecha, o se marca «No especificó»
  const limite = $("#campo-fecha_limite", dialogo);
  const sinLimite = $("#campo-sin_fecha_limite", dialogo);
  const ingreso = $("#campo-fecha_ingreso", dialogo);
  const sincronizarLimite = () => {
    limite.disabled = sinLimite.checked;
    if (sinLimite.checked) limite.value = "";
    limite.min = ingreso.value || hoy();
  };
  sinLimite.addEventListener("change", sincronizarLimite);
  ingreso.addEventListener("change", sincronizarLimite);
  sincronizarLimite();
}

/** Trabajos terminados (listos o ya entregados) a los que recepción todavía no les puso calificación. */
const porCalificar = () => estado.datos.ordenes.filter((o) => ["listo", "entregado"].includes(o.estado) && !o.calificacion);

async function abrirOrden(id) {
  const resultado = await intentar(() =>
    Promise.all([api(`/ordenes/${id}`), api(`/ordenes/${id}/repuestos`), api(`/ordenes/${id}/total`), api(`/ordenes/${id}/cobro`)])
  );
  if (!resultado) return;
  const [orden, lineas, total, cobro] = resultado;
  const vehiculo = porId(estado.datos.vehiculos, orden.vehiculo_id);
  const cliente = vehiculo && porId(estado.datos.clientes, vehiculo.cliente_id);
  const mecanico = porId(estado.datos.mecanicos, orden.mecanico_id);
  const editable = ESTADOS_EDITABLES.includes(orden.estado);
  const posicion = ESTADOS.findIndex((e) => e.clave === orden.estado);
  const siguiente = ESTADOS[posicion + 1];
  const disponibles = estado.datos.repuestos.filter((r) => r.existencia > 0);

  abrirDialogo(`
    ${encabezadoDialogo(
      `Proyecto #${orden.id} <span class="placa">${esc(vehiculo?.placa ?? "—")}</span>`,
      `Ingresó el ${fecha(orden.fecha_ingreso)} · ${insigniaEstado(orden.estado)}`
    )}
    <div class="dialogo-cuerpo">
      <div class="pasos">${ESTADOS.map((e, i) =>
        `<span class="paso ${i < posicion ? "hecho" : ""} ${i === posicion ? "actual" : ""}">${e.nombre}</span>`).join("")}
      </div>

      <div class="datos-orden">
        <div class="dato"><small>Vehículo</small><strong>${esc(textoVehiculo(vehiculo))}</strong>${insigniasAuto(vehiculo)}</div>
        <div class="dato"><small>Cliente</small><strong>${esc(cliente?.nombre ?? "—")}</strong><span class="mono">${esc(cliente?.telefono ?? "")}</span></div>
        <div class="dato"><small>Líder del trabajo</small><strong>${esc(mecanico?.nombre ?? "—")}</strong>${mecanico ? insigniaNivel(mecanico.creditos) : ""}</div>
        <div class="dato"><small>Mano de obra</small><strong>${dinero(orden.mano_obra)}</strong></div>
        <div class="dato"><small>Gama y clase de auto</small>${vehiculo ? insigniasAuto(vehiculo) : "—"}</div>
        <div class="dato"><small>Fecha límite de entrega</small><strong>${orden.fecha_limite ? fecha(orden.fecha_limite) : "No especificó"}</strong>${orden.fecha_limite ? insigniaLimite(orden.fecha_limite, orden.estado) : ""}</div>
        <div class="dato completo"><small>Equipo</small>${orden.equipo.length
          ? `<div class="chips-equipo">${orden.equipo.map((mid) => {
              const m = porId(estado.datos.mecanicos, mid);
              return `<span class="chip-equipo"><span class="avatar">${esc(iniciales(m?.nombre))}</span>${esc(m?.nombre ?? "—")}</span>`;
            }).join("")}</div>`
          : `<span>Solo el líder</span>`}
          <button type="button" class="boton boton-secundario boton-chico boton-mensaje-equipo" id="mensaje-equipo">${icono("enviar")} Mensaje al equipo</button></div>
        <div class="dato completo"><small>Problema</small><strong>${esc(orden.diagnostico || "Sin descripción")}</strong></div>
        ${orden.indicaciones ? `<div class="dato completo"><small>Indicaciones del cliente</small><strong>${esc(orden.indicaciones)}</strong></div>` : ""}
        ${orden.calificacion ? `<div class="dato completo"><small>Calificación del líder</small>${insigniaCalificacion(orden.calificacion)}</div>` : ""}
      </div>

      ${listaNovedades(estado.datos.notificaciones.filter((n) => n.orden_id === orden.id && n.tipo !== "reporte").reverse())}

      <h3 class="seccion-titulo">Repuestos usados <span class="conteo">${lineas.length}</span></h3>
      ${lineas.length ? `
      <div class="tabla-repuestos tabla-contenedor"><table>
        <thead><tr><th>Repuesto</th><th class="numero">Cant.</th><th class="numero">Precio</th><th class="numero">Subtotal</th>${editable ? "<th></th>" : ""}</tr></thead>
        <tbody>${lineas.map((l) => `
          <tr><td>${esc(l.repuesto)}</td><td class="numero">${l.cantidad}</td><td class="numero">${dinero(l.precio)}</td><td class="numero">${dinero(l.subtotal)}</td>
          ${editable ? `<td class="acciones-fila"><button type="button" class="boton boton-icono peligro" data-quitar="${l.id}" aria-label="Quitar ${esc(l.repuesto)}">${icono("borrar")}</button></td>` : ""}</tr>`).join("")}
        </tbody></table></div>` : `<p class="vacio-chico" style="padding-left:0">Esta orden todavía no usa repuestos.</p>`}

      ${editable ? `
      <form id="formulario-repuesto" class="agregar-repuesto">
        <div class="campo"><label for="repuesto-orden">Agregar repuesto</label>
          <select id="repuesto-orden" required>
            <option value="">Seleccione…</option>
            ${disponibles.map((r) => `<option value="${r.id}">${esc(r.nombre)} · ${dinero(r.precio)} · quedan ${r.existencia}</option>`).join("")}
          </select></div>
        <div class="campo"><label for="cantidad-orden">Cantidad</label><input id="cantidad-orden" type="number" min="1" value="1" required /></div>
        <button type="submit" class="boton boton-secundario">${icono("mas")} Agregar</button>
      </form>` : ""}

      <div class="totales">
        <div><span>Mano de obra</span><span>${dinero(total.mano_obra)}</span></div>
        <div><span>Repuestos</span><span>${dinero(total.repuestos)}</span></div>
        <div class="total"><span>Total</span><span>${dinero(total.total)}</span></div>
        <div><span>Pagado</span><span>${dinero(cobro.pagado)}</span></div>
        <div class="saldo"><span>Saldo</span><span>${dinero(cobro.saldo)} ${insigniaPago(cobro.estado_pago)}</span></div>
        ${cobro.saldo > 0 ? (ESTADOS_EDITABLES.includes(cobro.estado)
          ? `<button type="button" class="boton boton-secundario" id="cobrar-orden" data-tipo="anticipo" title="El trabajo se cobra cuando esté listo">${icono("anticipo")} Registrar anticipo</button>`
          : `<button type="button" class="boton boton-secundario" id="cobrar-orden" data-tipo="pago">${icono("dinero")} Registrar pago</button>`) : ""}
      </div>
    </div>
    <div class="dialogo-pie">
      ${editable ? `
        <button type="button" class="boton boton-peligro separar" id="eliminar-orden">${icono("borrar")} Eliminar</button>
        <button type="button" class="boton boton-secundario" id="editar-orden">${icono("editar")} Editar</button>` : `<span class="texto-tenue separar">${orden.estado === "entregado" ? "Proyecto cerrado" : "Ya no se puede modificar"}</span>`}
      ${siguiente ? `<button type="button" class="boton boton-primario" id="avanzar-orden">${siguiente.clave === "entregado" ? (cobro.saldo > 0 ? `Cobrar ${dinero(cobro.saldo)} y entregar` : "Entregar vehículo") : `Pasar a «${siguiente.nombre}»`} ${icono("flecha")}</button>` : ""}
    </div>`, (raiz) => {
    $("#cobrar-orden", raiz)?.addEventListener("click", (e) => registrarPago(cobro, e.currentTarget.dataset.tipo));
    $("#cobrar-orden", raiz)?.insertAdjacentHTML("beforebegin", botonPdf(`/ordenes/${orden.id}/factura`, "Factura"));
    $("#mensaje-equipo", raiz)?.addEventListener("click", () =>
      nuevoMensaje({ mecanico_ids: [orden.mecanico_id, ...orden.equipo], orden_id: orden.id })
    );
    $("#avanzar-orden", raiz)?.addEventListener("click", async () => {
      if (siguiente.clave === "entregado") return entregarVehiculo(orden, cobro);
      if (await intentar(() => api(`/ordenes/${id}/avanzar`, { metodo: "POST" }))) {
        aviso(`Proyecto #${id}: ${siguiente.nombre}`);
        await refrescar();
        abrirOrden(id);
      }
    });
    $("#editar-orden", raiz)?.addEventListener("click", () => formularioOrden(orden));
    $("#eliminar-orden", raiz)?.addEventListener("click", async () => {
      const seguro = await confirmar({
        titulo: `¿Eliminar el proyecto #${id}?`,
        texto: "Los repuestos que usaba vuelven al inventario. Esta acción no se puede deshacer.",
      });
      if (seguro && (await intentar(() => api(`/ordenes/${id}`, { metodo: "DELETE" })))) {
        dialogo.close();
        aviso("Proyecto eliminado");
        await refrescar();
      }
    });
    raiz.querySelectorAll("[data-quitar]").forEach((boton) =>
      boton.addEventListener("click", async () => {
        if (await intentar(() => api(`/ordenes/${id}/repuestos/${boton.dataset.quitar}`, { metodo: "DELETE" }))) {
          aviso("Repuesto devuelto al inventario");
          await refrescar();
          abrirOrden(id);
        }
      })
    );
    $("#formulario-repuesto", raiz)?.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const datos = { repuesto_id: Number($("#repuesto-orden", raiz).value), cantidad: Number($("#cantidad-orden", raiz).value) };
      if (!datos.repuesto_id) return aviso("Seleccione un repuesto", "error");
      if (await intentar(() => api(`/ordenes/${id}/repuestos`, { metodo: "POST", datos }))) {
        aviso("Repuesto agregado a la orden");
        await refrescar();
        abrirOrden(id);
      }
    });
  });
}

// ===================== Recepción: cobros =====================
const ESTADOS_PAGO = {
  pendiente: { nombre: "Sin pagar", clase: "insignia-peligro" },
  parcial: { nombre: "Pago parcial", clase: "insignia-baja" },
  pagado: { nombre: "Pagado", clase: "insignia-ok" },
};
const METODOS_PAGO = { efectivo: "Efectivo", tarjeta: "Tarjeta", transferencia: "Transferencia" };
const TIPOS_PAGO = { pago: { nombre: "Pago", clase: "insignia-ok" }, anticipo: { nombre: "Anticipo", clase: "insignia-premium" } };
const MARCAS_TARJETA = ["Visa", "Mastercard", "American Express", "Otra"];
const BANCOS = ["Banco Atlántida", "BAC Credomatic", "Banpaís", "Ficohsa", "Banco de Occidente", "Davivienda", "Banrural", "Otro"];
const insigniaPago = (clave) => `<span class="insignia ${ESTADOS_PAGO[clave].clase}">${ESTADOS_PAGO[clave].nombre}</span>`;
const insigniaTipoPago = (clave) => `<span class="insignia ${TIPOS_PAGO[clave].clase}">${TIPOS_PAGO[clave].nombre}</span>`;

/** Separa «Ana María Paz Díaz» en nombres y apellidos para precargar los datos de quien paga. */
function separarNombre(nombre = "") {
  const partes = nombre.trim().split(/\s+/).filter(Boolean);
  const corte = partes.length >= 4 ? 2 : 1;
  return { pagador_nombres: partes.slice(0, corte).join(" "), pagador_apellidos: partes.slice(corte).join(" ") };
}

/** Datos de la persona que paga: se piden en cada pago, anticipo y venta. */
function camposPagador() {
  return [
    { nombre: "pagador_nombres", etiqueta: "Nombres de quien paga", requerido: true, minlength: 2, maxlength: 60, autocompletar: "off" },
    { nombre: "pagador_apellidos", etiqueta: "Apellidos", requerido: true, minlength: 2, maxlength: 60, autocompletar: "off" },
    {
      nombre: "pagador_identidad", etiqueta: "Identidad (ID)", requerido: true, maxlength: 15, patron: "\\d{4}-\\d{4}-\\d{5}", teclado: "numeric",
      autocompletar: "off", ayuda: "13 números, como 0801-1990-12345",
    },
    { nombre: "pagador_correo", etiqueta: "Correo", tipo: "email", maxlength: 100, autocompletar: "off", ayuda: "Opcional, para enviarle la factura" },
  ];
}

/** Para la factura del SAR: el RTN del cliente (opcional) y un código de descuento (se canjea una sola vez). */
function camposFactura() {
  return [
    {
      nombre: "cliente_rtn", etiqueta: "RTN para la factura", maxlength: 16, patron: "\\d{4}-\\d{4}-\\d{6}", teclado: "numeric",
      autocompletar: "off", ayuda: "Opcional, 14 números. Sin RTN: «Consumidor final»",
    },
    { nombre: "codigo_descuento", etiqueta: "¿Trae código de descuento?", maxlength: 20, patron: "[A-Za-z0-9\\-]{4,20}", autocompletar: "off", ayuda: "Se canjea una sola vez" },
  ];
}

/**
 * Botón «Aplicar» junto al código de descuento: pregunta al sistema si sirve y cuánto descuenta.
 * `montos()` da la base (lo que se cobra) y el tope (el saldo); `alAplicar(resultado | null)` ajusta el formulario.
 * Devuelve { revisar, obtener }: `obtener()` da el código ya revisado o lo revisa antes de cobrar.
 */
function conectarCodigo(raiz, montos, alAplicar = () => {}) {
  const campo = $("#campo-codigo_descuento", raiz);
  const caja = campo.closest(".campo");
  const ayuda = caja.querySelector(".ayuda");
  const original = ayuda.textContent;
  let aplicado = null;
  // El campo y el botón «Aplicar» van en la misma fila
  const fila = document.createElement("div");
  fila.className = "fila-codigo";
  campo.replaceWith(fila);
  fila.append(campo);
  fila.insertAdjacentHTML("beforeend", `<button type="button" class="boton boton-secundario aplicar-codigo">${icono("etiqueta")} Aplicar</button>`);
  const boton = $(".aplicar-codigo", fila);
  const decir = (texto, clase = "") => { ayuda.textContent = texto; ayuda.className = `ayuda ${clase}`; caja.dataset.codigo = clase; };
  const revisar = async () => {
    const codigo = campo.value.trim().toUpperCase();
    aplicado = null;
    if (!codigo) { decir(original); alAplicar(null); return null; }
    const { base, tope } = montos();
    if (!base) { decir("Primero elija qué se cobra", "negativo"); throw new Error("Elija primero qué se cobra para aplicar el código"); }
    boton.disabled = true;
    try {
      aplicado = await api(`/descuentos/verificar?codigo=${encodeURIComponent(codigo)}&base=${base}&tope=${tope ?? base}`);
    } catch (e) {
      decir(e.message, "negativo");
      alAplicar(null);
      throw e;
    } finally {
      boton.disabled = false;
    }
    decir(`${aplicado.codigo} aplicado · ${aplicado.texto_valor} de descuento`, "positivo");
    alAplicar(aplicado);
    return aplicado;
  };
  boton.addEventListener("click", () => revisar().catch(() => {}));
  // Enter en el código lo aplica en vez de cobrar
  campo.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); revisar().catch(() => {}); } });
  campo.addEventListener("input", () => { if (aplicado || caja.dataset.codigo) { aplicado = null; decir(original); alAplicar(null); } });
  return { revisar: () => (campo.value.trim() ? revisar() : Promise.resolve(null)), obtener: async () => (campo.value.trim() ? aplicado ?? revisar() : null) };
}

const NOMBRES_PAGADOR = () => [...camposPagador().map((c) => c.nombre), "cliente_rtn"];
const NOMBRES_METODO = () => camposMetodo().map((c) => c.nombre);

/**
 * Ventana de cobro en dos columnas: a la izquierda los pasos (qué se cobra, quién paga, cómo paga) y a la
 * derecha el ticket con el desglose, el código de descuento y lo que se cobra.
 * Devuelve `pintar({ concepto, filas, etiqueta, total, textoBoton })` para tener el ticket al día.
 */
function armarCaja(raiz, pasos) {
  const formulario = $("#formulario-dialogo", raiz);
  const envoltura = (nombre) => formulario.querySelector(`[name="${nombre}"]`)?.closest(".campo, fieldset");
  const original = $(".rejilla-campos", formulario);
  raiz.classList.add("dialogo-caja");
  const caja = document.createElement("div");
  caja.className = "caja";
  caja.innerHTML = `<div class="caja-pasos">${pasos.map(([titulo], i) => `
      <section class="paso-caja"><h3><span class="numero-paso">${i + 1}</span>${esc(titulo)}</h3><div class="rejilla-campos"></div></section>`).join("")}</div>
    <aside class="ticket-caja" aria-label="Resumen del cobro">
      <div class="ticket-concepto"></div>
      <dl class="ticket-filas"></dl>
      <div class="ticket-codigo"></div>
      <div class="ticket-total" aria-live="polite"><span></span><strong></strong></div>
    </aside>`;
  const secciones = caja.querySelectorAll(".paso-caja .rejilla-campos");
  pasos.forEach(([, nombres], i) => nombres.forEach((n) => { const e = envoltura(n); if (e) secciones[i].append(e); }));
  $(".ticket-codigo", caja).append(envoltura("codigo_descuento"));
  secciones[secciones.length - 1].append(...original.children); // lo que no se nombró va al último paso
  original.replaceWith(caja);
  const ticket = $(".ticket-caja", caja);
  const boton = $("[type=submit]", formulario);
  return ({ concepto, filas = [], etiqueta = "Total a cobrar", total, textoBoton }) => {
    $(".ticket-concepto", ticket).innerHTML = concepto;
    $(".ticket-filas", ticket).innerHTML = filas.filter(Boolean)
      .map(([nombre, valor, clase = ""]) => `<div class="${clase}"><dt>${nombre}</dt><dd>${valor}</dd></div>`).join("");
    $(".ticket-total span", ticket).textContent = etiqueta;
    $(".ticket-total strong", ticket).textContent = total;
    if (textoBoton) boton.textContent = textoBoton;
  };
}

const conceptoProyecto = (c, v) => `<small>Proyecto #${c.id} · <span class="placa">${esc(c.placa ?? v?.placa ?? "")}</span></small>
  <strong>${esc(v ? textoVehiculo(v) : `${c.marca} ${c.modelo}`)}</strong><span>${esc(c.cliente)}</span>`;

/** Forma de pago y, según la que se elija, los datos de la tarjeta o de la transferencia. */
function camposMetodo() {
  return [
    {
      nombre: "metodo", etiqueta: "Forma de pago", tipo: "radios", numerico: false, requerido: true, completo: true, enLinea: true, porDefecto: "efectivo",
      opciones: [
        { valor: "efectivo", texto: "Efectivo", detalle: "En caja" },
        { valor: "tarjeta", texto: "Tarjeta", detalle: "Crédito o débito (POS)" },
        { valor: "transferencia", texto: "Transferencia", detalle: "Depósito o banca en línea" },
      ],
    },
    {
      nombre: "tarjeta_marca", etiqueta: "Marca de la tarjeta", tipo: "select", numerico: false, requerido: true, grupo: "tarjeta",
      opciones: MARCAS_TARJETA.map((m) => ({ valor: m, texto: m })),
    },
    {
      nombre: "tarjeta_ultimos4", etiqueta: "Últimos 4 dígitos", requerido: true, minlength: 4, maxlength: 4, patron: "\\d{4}", teclado: "numeric",
      autocompletar: "off", grupo: "tarjeta", ayuda: "Nunca el número completo ni el código de seguridad",
    },
    { nombre: "tarjeta_titular", etiqueta: "Titular de la tarjeta", maxlength: 100, autocompletar: "off", grupo: "tarjeta", ayuda: "Opcional, si no es quien paga" },
    { nombre: "autorizacion", etiqueta: "Número de autorización", requerido: true, maxlength: 20, autocompletar: "off", grupo: "tarjeta", ayuda: "Aparece en el voucher del POS" },
    {
      nombre: "banco", etiqueta: "Banco", tipo: "select", numerico: false, requerido: true, grupo: "transferencia",
      opciones: BANCOS.map((b) => ({ valor: b, texto: b })),
    },
    { nombre: "referencia", etiqueta: "Número de referencia", requerido: true, maxlength: 60, autocompletar: "off", grupo: "transferencia" },
  ];
}

/** Muestra solo los campos de la forma de pago elegida; los ocultos se desactivan y no se envían. */
function conectarMetodoDePago(raiz) {
  const sincronizar = () => {
    const metodo = raiz.querySelector('input[name="metodo"]:checked')?.value;
    raiz.querySelectorAll("[data-grupo]").forEach((caja) => {
      const visible = caja.dataset.grupo === metodo;
      caja.hidden = !visible;
      caja.querySelectorAll("input, select, textarea").forEach((control) => (control.disabled = !visible));
    });
  };
  raiz.querySelectorAll('input[name="metodo"]').forEach((radio) => radio.addEventListener("change", sincronizar));
  sincronizar();
}

/** Texto corto de la forma de pago: «Visa •••• 4821 · aut. 458712», «BAC Credomatic · ref. TRF-55». */
function detalleMetodo(p) {
  if (p.metodo === "tarjeta") {
    return `<div class="celda-doble"><strong>${esc(p.tarjeta_marca ?? "Tarjeta")} <span class="mono">•••• ${esc(p.tarjeta_ultimos4 ?? "")}</span></strong>
      <span>aut. <span class="mono">${esc(p.autorizacion ?? "—")}</span>${p.tarjeta_titular ? ` · ${esc(p.tarjeta_titular)}` : ""}</span></div>`;
  }
  if (p.metodo === "transferencia") {
    return `<div class="celda-doble"><strong>Transferencia</strong><span>${esc(p.banco ?? "")}${p.referencia ? ` · ref. <span class="mono">${esc(p.referencia)}</span>` : ""}</span></div>`;
  }
  return `<div class="celda-doble"><strong>${esc(METODOS_PAGO[p.metodo])}</strong>${p.referencia ? `<span class="mono">${esc(p.referencia)}</span>` : ""}</div>`;
}

const quienPago = (p) => p.pagador_nombres
  ? `<div class="celda-doble"><strong>${esc(p.pagador_nombres)} ${esc(p.pagador_apellidos ?? "")}</strong><span class="mono">${esc(p.pagador_identidad ?? "")}</span>${p.pagador_correo ? `<span>${esc(p.pagador_correo)}</span>` : ""}</div>`
  : `<span class="texto-tenue">—</span>`;

/** Entregar el vehículo: ya pagado, solo se entrega; con abonos, se cobra lo que falta; sin pagos, se cobra todo. */
async function entregarVehiculo(orden, cobro) {
  const v = porId(estado.datos.vehiculos, orden.vehiculo_id);
  const detalle = `${textoVehiculo(v)} · ${cobro.cliente}`;
  const avisoEntregado = () => aviso(`Proyecto #${orden.id} entregado${orden.calificacion ? "" : " · falta calificar al líder"}`);
  if (cobro.saldo <= 0) {
    if (!(await confirmar({
      titulo: `¿Entregar el proyecto #${orden.id}?`,
      texto: `${detalle}. Pagado: ${dinero(cobro.total)}.`,
      boton: "Entregar vehículo", clase: "boton-primario",
    }))) return;
    if (await intentar(() => api(`/ordenes/${orden.id}/entregar`, { metodo: "POST" }))) {
      avisoEntregado();
      await refrescar();
      abrirOrden(orden.id);
    }
    return;
  }
  const abonado = cobro.pagado > 0;
  abrirFormulario({
    titulo: `Cobrar y entregar · proyecto #${orden.id}`,
    subtitulo: detalle,
    campos: [...camposPagador(), ...camposFactura(), ...camposMetodo()],
    valores: separarNombre(cobro.cliente),
    textoBoton: `Cobrar ${dinero(cobro.saldo)} y entregar`,
    enviar: async (datos) => {
      // Con un código, se cobra el saldo que queda después del descuento
      const conCodigo = await codigo.obtener();
      const monto = conCodigo ? conCodigo.queda : cobro.saldo;
      const resultado = await api(`/ordenes/${orden.id}/entregar`, { metodo: "POST", datos: { pago: { ...datos, monto, tipo: "pago" } } });
      const pago = resultado.pagos.reduce((a, b) => (b.id > a.id ? b : a));
      return {
        titulo: "Cobrado y entregado",
        numero: pago.numero_factura ?? `P-${String(pago.id).padStart(6, "0")}`, pdf: `/pagos/${pago.id}/pdf`, monto: pago.monto, saldo: resultado.saldo,
        pagador: `${pago.pagador_nombres} ${pago.pagador_apellidos}`,
        concepto: `Proyecto #${resultado.id} · ${resultado.placa} · ${resultado.marca} ${resultado.modelo}`,
      };
    },
    alTerminar: (resultado) => { avisoEntregado(); ventanaCobrado(resultado); },
  });
  const pintar = armarCaja(dialogo, [["Quién paga", NOMBRES_PAGADOR()], ["Forma de pago", NOMBRES_METODO()]]);
  conectarMetodoDePago(dialogo);
  const dibujar = (r) => {
    const cobrar = r ? r.queda : cobro.saldo;
    pintar({
      concepto: conceptoProyecto({ ...cobro, id: orden.id }, v),
      filas: [["Total del trabajo", dinero(cobro.total)], abonado && ["Ya abonado", `−${dinero(cobro.pagado)}`],
        r && [`Código <span class="mono">${esc(r.codigo)}</span>`, `−${dinero(r.descuento)}`, "descuento"]],
      etiqueta: "Se cobra al entregar", total: dinero(cobrar), textoBoton: `Cobrar ${dinero(cobrar)} y entregar`,
    });
  };
  const codigo = conectarCodigo(dialogo, () => ({ base: cobro.total, tope: cobro.saldo }), dibujar);
  dibujar(null);
  enfocarPrimerVacio($("#formulario-dialogo", dialogo));
}

/** Ventana de cobro: primero se elige si se paga un producto suelto o un trabajo del taller. */
async function elegirTipoDePago() {
  const respuesta = await preguntar(`
    <div class="dialogo-encabezado"><div><h2>¿Qué se va a pagar?</h2></div></div>
    <div class="dialogo-cuerpo"><div class="opciones-cobro">
      <button type="button" class="opcion-cobro" data-respuesta="producto">${icono("repuestos")}<strong>Producto individual</strong><span>Repuesto del almacén</span></button>
      <button type="button" class="opcion-cobro" data-respuesta="trabajo">${icono("ordenes")}<strong>Trabajo de taller</strong><span>Pago, abono o anticipo</span></button>
    </div></div>
    <div class="dialogo-pie"><button type="button" class="boton boton-secundario" data-respuesta="">Cancelar</button></div>`);
  if (respuesta === "producto") formularioVenta();
  else if (respuesta === "trabajo") registrarPago(undefined, "auto");
  else if (respuesta === "anticipo") registrarPago(undefined, "anticipo");
}

/** Pago (tipo «pago») o pago anticipado (tipo «anticipo») de un proyecto. Son dos formularios aparte.
 *  Sin `cobro`, primero se elige el proyecto entre los que pueden recibirlo. */
function registrarPago(cobro, tipo = "pago") {
  // «auto»: el sistema decide si es pago o anticipo según el estado del trabajo (no hay que elegirlo)
  const automatico = tipo === "auto";
  const esAnticipo = tipo === "anticipo";
  // El anticipo es antes de que el trabajo esté listo; el pago, solo cuando ya está listo o entregado
  const activo = (c) => ESTADOS_EDITABLES.includes(c.estado);
  const tipoDe = (c) => (automatico ? (activo(c) ? "anticipo" : "pago") : tipo);
  const candidatos = estado.datos.cobros.filter((c) => c.saldo > 0 && (automatico || (esAnticipo ? activo(c) : !activo(c))));
  if (cobro && esAnticipo && !activo(cobro)) {
    aviso("El trabajo ya está terminado: registre un pago, no un anticipo", "error");
    return;
  }
  if (cobro && !esAnticipo && activo(cobro)) {
    aviso("El trabajo todavía no está listo para cobrarse; puede registrar un pago anticipado", "error");
    return;
  }
  if (!cobro && !candidatos.length) {
    aviso(esAnticipo ? "No hay proyectos activos con saldo para un anticipo" : "No hay trabajos listos con saldo por cobrar", "error");
    return;
  }
  const limiteDe = (c) => porId(estado.datos.ordenes, c.id)?.fecha_limite;
  const resumen = (c) => (!c ? "Elija un proyecto" : automatico
    ? `Se registra como ${tipoDe(c) === "anticipo" ? "anticipo: el trabajo aún no está listo" : "pago"}` : "");
  const campos = [
    ...(cobro ? [] : [{
      nombre: "orden_id", etiqueta: esAnticipo ? "Proyecto que recibe el anticipo" : "Proyecto a cobrar", tipo: "radios",
      requerido: true, completo: true, buscable: true, textoBuscar: "Buscar por número, placa o cliente…",
      textoVacio: "No hay proyectos que puedan recibirlo",
      opciones: candidatos.map((c) => ({
        valor: c.id, texto: `#${c.id} · ${c.placa} · ${c.marca} ${c.modelo}${claseYGamaPorPlaca(c.placa)}`,
        detalle: `${c.cliente} · ${nombreEstado(c.estado)} · saldo ${dinero(c.saldo)}${limiteDe(c) ? ` · entrega ${fecha(limiteDe(c))}` : ""}`,
      })),
    }]),
    {
      // En lempiras enteros; solo si un saldo viejo tiene centavos se aceptan decimales para cerrarlo
      nombre: "monto", etiqueta: esAnticipo ? "Monto del anticipo (L)" : "Monto (L)", tipo: "number", requerido: true, completo: true, min: 1, paso: 1,
      ...(cobro ? { min: Math.min(1, cobro.saldo), max: cobro.saldo, paso: Number.isInteger(cobro.saldo) ? 1 : "any", porDefecto: esAnticipo ? undefined : cobro.saldo } : {}),
      ayuda: resumen(cobro),
    },
    ...camposPagador(),
    ...camposFactura(),
    ...camposMetodo(),
  ];
  const titulo = automatico ? "Cobro de trabajo de taller" : esAnticipo ? "Pago anticipado" : "Pago de trabajo de taller";
  abrirFormulario({
    titulo: cobro ? `${titulo} · proyecto #${cobro.id}` : titulo,
    subtitulo: cobro
      ? `${cobro.cliente} · ${cobro.placa} ${cobro.marca} ${cobro.modelo}`
      : automatico ? "Pague todo o abone lo que quiera: si el trabajo aún no está listo, queda como anticipo"
      : esAnticipo ? "Adelanto antes de que el trabajo esté listo; se descuenta del saldo" : "Pago de un trabajo listo o entregado",
    campos,
    valores: cobro ? separarNombre(cobro.cliente) : {},
    textoBoton: automatico ? "Registrar cobro" : esAnticipo ? "Registrar anticipo" : "Registrar pago",
    enviar: async ({ orden_id, ...datos }) => {
      const tipoFinal = tipoDe(cobro ?? porId(candidatos, orden_id));
      await codigo.obtener(); // si el código no sirve, se avisa aquí y no se cobra
      const resultado = await api(`/ordenes/${orden_id ?? cobro.id}/pagos`, { metodo: "POST", datos: { ...datos, tipo: tipoFinal } });
      const pago = resultado.pagos.reduce((a, b) => (b.id > a.id ? b : a));
      return {
        titulo: tipoFinal === "anticipo" ? "Anticipo registrado" : "Pago registrado",
        numero: pago.numero_factura ?? `P-${String(pago.id).padStart(6, "0")}`, pdf: `/pagos/${pago.id}/pdf`, monto: pago.monto, saldo: resultado.saldo,
        pagador: `${pago.pagador_nombres} ${pago.pagador_apellidos}`,
        concepto: `Proyecto #${resultado.id} · ${resultado.placa} · ${resultado.marca} ${resultado.modelo}`,
      };
    },
    alTerminar: ventanaCobrado,
  });
  const pintar = armarCaja(dialogo, [["Qué se cobra", ["orden_id", "monto"]], ["Quién paga", NOMBRES_PAGADOR()], ["Forma de pago", NOMBRES_METODO()]]);
  conectarMetodoDePago(dialogo);

  // Al elegir el proyecto se ajustan el monto y los datos de quien paga
  const monto = $("#campo-monto", dialogo);
  // Sin texto de ayuda al abrir, la línea se crea para poder escribir en ella después
  const ayudaMonto = monto.parentElement.querySelector(".ayuda")
    ?? monto.parentElement.appendChild(Object.assign(document.createElement("span"), { className: "ayuda" }));
  // Atajos del monto: el saldo completo o la mitad; cualquier otro monto es un abono
  monto.insertAdjacentHTML("afterend", `<div class="atajos-monto">
    <button type="button" class="boton boton-secundario boton-chico" data-atajo="1">Saldo completo</button>
    <button type="button" class="boton boton-secundario boton-chico" data-atajo="0.5">La mitad</button>
    <span class="texto-tenue">o escriba un abono</span></div>`);
  let actual = cobro;
  let conCodigo = null;
  const saldoActual = () => conCodigo?.queda ?? actual.saldo;
  dialogo.querySelectorAll("[data-atajo]").forEach((b) => b.addEventListener("click", () => {
    if (!actual) return aviso("Primero elija el proyecto", "error");
    const valor = saldoActual() * Number(b.dataset.atajo);
    monto.value = Number.isInteger(saldoActual()) ? Math.max(1, Math.round(valor)) : Math.round(valor * 100) / 100;
    dibujar();
  }));
  // El ticket: lo que vale el trabajo, lo ya pagado, el código y cuánto se cobra ahora
  const dibujar = () => {
    if (!actual) return pintar({ concepto: `<span class="texto-tenue">Elija el proyecto que se cobra</span>`, total: "—" });
    const pago = Number(monto.value) || 0;
    const anticipo = tipoDe(actual) === "anticipo";
    pintar({
      concepto: conceptoProyecto(actual, porId(estado.datos.vehiculos, porId(estado.datos.ordenes, actual.id)?.vehiculo_id)),
      filas: [["Total del trabajo", dinero(actual.total)], actual.pagado > 0 && ["Ya pagado", `−${dinero(actual.pagado)}`],
        conCodigo && [`Código <span class="mono">${esc(conCodigo.codigo)}</span>`, `−${dinero(conCodigo.descuento)}`, "descuento"],
        ["Saldo", dinero(saldoActual()), "saldo"], pago > 0 && pago < saldoActual() && ["Queda debiendo", dinero(saldoActual() - pago)]],
      etiqueta: anticipo ? "Anticipo" : pago >= saldoActual() ? "Paga todo" : "Abono", total: dinero(pago),
      textoBoton: pago > 0 ? `${anticipo ? "Registrar anticipo de" : "Cobrar"} ${dinero(pago)}` : "Registrar cobro",
    });
  };
  monto.addEventListener("input", () => dibujar());
  // Con un código, el saldo baja: el monto se ajusta al saldo nuevo
  const codigo = conectarCodigo(dialogo, () => (actual ? { base: actual.total, tope: actual.saldo } : {}), (r) => {
    conCodigo = r;
    if (!actual) return;
    monto.max = saldoActual();
    if (Number(monto.value) > saldoActual() || (r && Number(monto.value) === actual.saldo)) monto.value = saldoActual();
    ayudaMonto.textContent = resumen(actual);
    dibujar();
  });
  let precargado = cobro ? separarNombre(cobro.cliente) : {};
  dialogo.querySelectorAll('input[name="orden_id"]').forEach((radio) => radio.addEventListener("change", () => {
    const elegido = porId(candidatos, Number(radio.value));
    actual = elegido;
    Object.assign(monto, { min: Math.min(1, elegido.saldo), max: elegido.saldo, step: Number.isInteger(elegido.saldo) ? 1 : "any" });
    if (!esAnticipo && tipoDe(elegido) === "pago") monto.value = elegido.saldo;
    ayudaMonto.textContent = resumen(elegido);
    conCodigo = null;
    dibujar();
    codigo.revisar().catch(() => {});
    // El nombre del cliente se precarga, pero no se pisa lo que ya escribió recepción
    const nuevo = separarNombre(elegido.cliente);
    for (const [clave, valor] of Object.entries(nuevo)) {
      const control = dialogo.querySelector(`[name="${clave}"]`);
      if (!control.value || control.value === precargado[clave]) control.value = valor;
    }
    precargado = nuevo;
  }));
  dibujar();
}

/** Venta de un repuesto suelto (producto individual), sin proyecto de taller. */
function formularioVenta() {
  const disponibles = estado.datos.repuestos.filter((r) => r.existencia > 0);
  if (!disponibles.length) {
    aviso("No hay repuestos con existencia para vender", "error");
    return;
  }
  abrirFormulario({
    titulo: "Venta de producto individual",
    subtitulo: "Se descuenta del almacén",
    campos: [
      {
        nombre: "repuesto_id", etiqueta: "Repuesto", tipo: "radios", requerido: true, completo: true, buscable: true, textoBuscar: "Buscar repuesto…",
        opciones: disponibles.map((r) => ({ valor: r.id, texto: r.nombre, detalle: `${dinero(r.precio)} c/u · quedan ${r.existencia}` })),
      },
      { nombre: "cantidad", etiqueta: "Cantidad", tipo: "number", requerido: true, completo: true, min: 1, max: 100, paso: 1, porDefecto: 1, ayuda: "Elija un repuesto" },
      ...camposPagador(),
      ...camposFactura(),
      ...camposMetodo(),
    ],
    textoBoton: "Registrar venta",
    enviar: async (datos) => {
      await codigo.obtener();
      const venta = await api("/ventas", { metodo: "POST", datos });
      return {
        titulo: "Venta registrada", numero: venta.numero_factura ?? `V-${String(venta.id).padStart(6, "0")}`, pdf: `/ventas/${venta.id}/pdf`, monto: venta.total,
        pagador: `${venta.pagador_nombres} ${venta.pagador_apellidos}`, concepto: `${venta.repuesto} × ${venta.cantidad}`,
      };
    },
    alTerminar: ventanaCobrado,
  });
  const pintar = armarCaja(dialogo, [["Qué se vende", ["repuesto_id", "cantidad"]], ["Quién paga", NOMBRES_PAGADOR()], ["Forma de pago", NOMBRES_METODO()]]);
  conectarMetodoDePago(dialogo);

  // Total en vivo y tope de la cantidad según lo que queda en el almacén
  const cantidad = $("#campo-cantidad", dialogo);
  const ayuda = cantidad.parentElement.querySelector(".ayuda");
  const elegido = () => porId(disponibles, Number(dialogo.querySelector('input[name="repuesto_id"]:checked')?.value));
  const bruto = () => (elegido() ? Math.round(elegido().precio * (Number(cantidad.value) || 0) * 100) / 100 : 0);
  let conCodigo = null;
  const actualizar = () => {
    const r = elegido();
    if (!r) return pintar({ concepto: `<span class="texto-tenue">Elija el repuesto que se vende</span>`, total: "—" });
    cantidad.max = Math.min(100, r.existencia);
    ayuda.textContent = `Quedan ${r.existencia} en el almacén`;
    const total = conCodigo ? conCodigo.queda : bruto();
    pintar({
      concepto: `<small>Producto individual</small><strong>${esc(r.nombre)}</strong>`,
      filas: [[`${dinero(r.precio)} × ${Number(cantidad.value) || 0}`, dinero(bruto())],
        conCodigo && [`Código <span class="mono">${esc(conCodigo.codigo)}</span>`, `−${dinero(conCodigo.descuento)}`, "descuento"]],
      total: dinero(total), textoBoton: `Cobrar ${dinero(total)}`,
    });
  };
  const codigo = conectarCodigo(dialogo, () => ({ base: bruto(), tope: bruto() }), (r) => { conCodigo = r; actualizar(); });
  // Si cambia lo que se vende, el descuento se vuelve a calcular
  const recalcular = () => { conCodigo = null; actualizar(); codigo.revisar().catch(() => {}); };
  dialogo.querySelectorAll('input[name="repuesto_id"]').forEach((radio) => radio.addEventListener("change", recalcular));
  cantidad.addEventListener("input", recalcular);
  actualizar();
}

async function verPagos(ordenId) {
  const cobro = await intentar(() => api(`/ordenes/${ordenId}/cobro`));
  if (!cobro) return;
  const puedeAnular = estado.yo.rol === "administrador";
  abrirDialogo(`
    ${encabezadoDialogo(`Pagos del proyecto #${cobro.id}`, `${esc(cobro.cliente)} · <span class="placa">${esc(cobro.placa)}</span>`)}
    <div class="dialogo-cuerpo">
      ${cobro.pagos.length ? `<div class="tabla-repuestos tabla-contenedor"><table>
        <thead><tr><th>Fecha</th><th>Factura</th><th>Tipo</th><th>Pagó</th><th>Forma</th><th>Registró</th><th class="numero">Monto</th><th></th></tr></thead>
        <tbody>${cobro.pagos.map((p) => `<tr><td>${fechaHora(p.fecha)}</td><td class="mono sin-saltos">${esc(p.numero_factura ?? "—")}</td><td>${insigniaTipoPago(p.tipo)}</td><td>${quienPago(p)}</td>
          <td>${detalleMetodo(p)}</td><td>${esc(p.registrado_por || "—")}</td><td class="numero">${dinero(p.monto)}</td>
          <td class="acciones-fila">${botonPdf(`/pagos/${p.id}/pdf`, "Factura")}
            ${puedeAnular ? `<button type="button" class="boton boton-icono peligro" data-anular="${p.id}" aria-label="Anular pago">${icono("borrar")}</button>` : ""}</td></tr>`).join("")}
        </tbody></table></div>` : `<p class="vacio-chico" style="padding-left:0">Todavía no hay pagos.</p>`}
      <div class="totales">
        ${cobro.descuento ? `<div><span>Código de descuento</span><span>−${dinero(cobro.descuento)}</span></div>` : ""}
        <div><span>Total</span><span>${dinero(cobro.total)}</span></div>
        <div><span>Pagado</span><span>${dinero(cobro.pagado)}</span></div>
        <div class="total"><span>Saldo</span><span>${dinero(cobro.saldo)}</span></div>
      </div>
    </div>
    <div class="dialogo-pie">
      <button type="button" class="boton boton-secundario separar" data-cerrar>Cerrar</button>
      ${botonPdf(`/ordenes/${cobro.id}/factura`, "Detalle del proyecto")}
      ${cobro.saldo > 0 ? (ESTADOS_EDITABLES.includes(cobro.estado)
        ? `<button type="button" class="boton boton-primario" id="cobrar-desde-pagos" data-tipo="anticipo">${icono("anticipo")} Registrar anticipo</button>`
        : `<button type="button" class="boton boton-primario" id="cobrar-desde-pagos" data-tipo="pago">${icono("dinero")} Registrar pago</button>`) : ""}
    </div>`, (raiz) => {
    $("#cobrar-desde-pagos", raiz)?.addEventListener("click", (e) => registrarPago(cobro, e.currentTarget.dataset.tipo));
    raiz.querySelectorAll("[data-anular]").forEach((boton) =>
      boton.addEventListener("click", async () => {
        const seguro = await confirmar({ titulo: "¿Anular este pago?", texto: "El monto vuelve al saldo del proyecto.", boton: "Anular" });
        if (seguro && (await intentar(() => api(`/pagos/${boton.dataset.anular}`, { metodo: "DELETE" })))) {
          aviso("Pago anulado");
          await refrescar();
          verPagos(ordenId);
        }
      })
    );
  });
}

/**
 * Lo guardado, en desplegables: primero el año, adentro sus meses y en cada mes sus semanas. Lo usan todas las secciones.
 * `clave` identifica la lista (para recordar qué quedó abierto); `contenido` dibuja los registros de un mes.
 * `total` es el dato de la derecha, `extra(periodo)` agrega botones, `antiguos` pone primero lo más viejo
 * y `buscando` abre todo para que se vean los resultados. Un mes con algo `pendiente` (sin leer o por recibir) se abre y lo dice.
 */
function porAnioYMes(clave, lista, { fechaDe = (x) => x.fecha, contenido, nombres = ["registro", "registros"], resumen, total, extra, pendiente = () => false, antiguos = false, buscando = false, mas = true }) {
  const anios = new Map();
  for (const item of lista) {
    const mes = fechaDe(item).slice(0, 7);
    const anio = mes.slice(0, 4);
    if (!anios.has(anio)) anios.set(anio, new Map());
    if (!anios.get(anio).has(mes)) anios.get(anio).set(mes, []);
    anios.get(anio).get(mes).push(item);
  }
  const ordenar = (mapa) => [...mapa.entries()].sort(([a], [b]) => (antiguos ? a.localeCompare(b) : b.localeCompare(a)));
  const texto = resumen ?? ((items) => plural(items.length, ...nombres));
  const mesActual = hoy().slice(0, 7);
  // Al entrar se ve abierto el primer mes; después, lo que cada quien haya dejado abierto
  const atributos = (periodo, primero) => {
    const llave = `${clave}|${periodo}`;
    return buscando ? "open" : `data-periodo="${esc(llave)}" ${(periodosAbiertos.get(llave) ?? primero) ? "open" : ""}`;
  };
  const avisoPendientes = (items) => {
    const n = items.filter(pendiente).length;
    return n ? `<span class="insignia insignia-peligro">${plural(n, "pendiente", "pendientes")}</span>` : "";
  };
  const derecha = (items, periodo, clase) => `${total ? `<strong class="${clase}">${total(items)}</strong>` : ""}${extra ? `<span class="acciones-periodo">${extra(periodo)}</span>` : ""}`;
  return `<div class="historial-anios">${ordenar(anios).map(([anio, meses], i) => {
    const delAnio = [...meses.values()].flat();
    return `
    <details class="anio-cobros" ${atributos(anio, i === 0 || delAnio.some(pendiente))}>
      <summary>${icono("flecha")}<strong class="anio">${anio}</strong>${avisoPendientes(delAnio)}
        <span class="texto-tenue">${texto(delAnio)}</span>${derecha(delAnio, anio, "monto-anio")}</summary>
      <div class="meses-cobros">${ordenar(meses).map(([mes, items], j) => `
        <details class="mes-cobros" ${atributos(mes, (i === 0 && j === 0) || items.some(pendiente))}>
          <summary>${icono("flecha")}<span class="nombre-mes">${MESES[Number(mes.slice(5)) - 1]}</span>
            ${mes === mesActual ? `<span class="insignia insignia-premium">Mes en curso</span>` : ""}${avisoPendientes(items)}
            <span class="texto-tenue">${texto(items)}</span>${derecha(items, mes, "monto-mes")}</summary>
          <div class="semanas-mes">${ordenar(porSemana(items, fechaDe)).map(([semana, deLaSemana], k) => `
            <details class="semana-cobros" ${atributos(`${mes}|${semana}`, (i === 0 && j === 0 && k === 0) || deLaSemana.some(pendiente))}>
              <summary>${icono("flecha")}<span class="nombre-semana">${nombreSemana(semana, mes)}</span>
                ${semana === lunesDe(hoy()) ? `<span class="insignia insignia-premium">Esta semana</span>` : ""}${avisoPendientes(deLaSemana)}
                <span class="texto-tenue">${texto(deLaSemana)}</span>${total ? `<strong class="monto-semana">${total(deLaSemana)}</strong>` : ""}</summary>
              <div class="cuerpo-mes">${mas && !buscando ? conMas(`${clave}|${mes}|${semana}`, deLaSemana, nombres, contenido) : contenido(deLaSemana)}</div>
            </details>`).join("")}</div>
        </details>`).join("")}</div>
    </details>`;
  }).join("")}</div>`;
}

/** Lunes (AAAA-MM-DD) de la semana de esa fecha: las semanas van de lunes a domingo. */
function lunesDe(texto) {
  const [a, m, d] = texto.slice(0, 10).split("-").map(Number);
  const dia = new Date(Date.UTC(a, m - 1, d));
  dia.setUTCDate(dia.getUTCDate() - ((dia.getUTCDay() + 6) % 7));
  return dia.toISOString().slice(0, 10);
}
/** Los registros de un mes, separados por semana (la llave es el lunes de cada semana). */
function porSemana(items, fechaDe) {
  const semanas = new Map();
  for (const item of items) {
    const lunes = lunesDe(fechaDe(item));
    if (!semanas.has(lunes)) semanas.set(lunes, []);
    semanas.get(lunes).push(item);
  }
  return semanas;
}
/** «Del 1 al 6»: la semana recortada al mes, porque una semana puede empezar en el mes anterior. */
function nombreSemana(lunes, mes) {
  const inicio = new Date(`${lunes}T00:00:00Z`);
  const fin = new Date(inicio); fin.setUTCDate(fin.getUTCDate() + 6);
  const [a, m] = mes.split("-").map(Number);
  const ultimo = new Date(Date.UTC(a, m, 0)).getUTCDate();
  const desde = inicio.toISOString().slice(0, 7) === mes ? inicio.getUTCDate() : 1;
  const hasta = fin.toISOString().slice(0, 7) === mes ? fin.getUTCDate() : ultimo;
  return desde === hasta ? `Día ${desde}` : `Del ${desde} al ${hasta}`;
}
const periodosAbiertos = new Map();

/**
 * Una lista larga muestra sus primeros registros y un botón «+X …» para ver el resto (y «Ver menos» para volver).
 * `dibujar(items)` arma la lista y `nombres` son el singular y el plural; recuerda qué listas quedaron completas.
 */
const listasCompletas = new Set();
const LIMITE_LISTA = 6;
const botonVerMas = (clave, resto, nombres, completa) => `
    <button type="button" class="ver-mas-lista ${completa ? "abierta" : ""}" data-ver-mas="${esc(clave)}" aria-expanded="${completa}">
      ${completa ? "<span>Ver menos</span>" : `<span class="pila-mas" aria-hidden="true"></span><strong>+${resto} ${resto === 1 ? nombres[0] : nombres[1]}</strong>`}${icono("flecha")}</button>`;
function conMas(clave, items, nombres, dibujar, limite = LIMITE_LISTA) {
  if (items.length <= limite + 1) return dibujar(items); // por uno solo no vale la pena esconderlo
  const completa = listasCompletas.has(clave);
  return `${dibujar(completa ? items : items.slice(0, limite))}${botonVerMas(clave, items.length - limite, nombres, completa)}`;
}
document.addEventListener("click", (evento) => {
  const boton = evento.target.closest("[data-ver-mas]");
  if (!boton) return;
  const clave = boton.dataset.verMas;
  const cerrando = listasCompletas.delete(clave);
  if (!cerrando) listasCompletas.add(clave);
  pintarVista();
  // Al cerrar, que el botón quede a la vista para no perder el lugar
  if (cerrando) document.querySelector(`[data-ver-mas="${CSS.escape(clave)}"]`)?.scrollIntoView({ block: "nearest" });
});
/** Un registro en una línea corta que se abre al tocarla; recuerda si quedó abierto. */
function plegable(clave, clase, cabeza, cuerpo) {
  return `<details class="panel plegable ${clase}" data-periodo="${esc(clave)}" ${periodosAbiertos.get(clave) ? "open" : ""}>
    <summary class="cabeza-plegable">${icono("flecha")}${cabeza}</summary>
    <div class="cuerpo-plegable">${cuerpo}</div></details>`;
}
document.addEventListener("click", (evento) => {
  const titulo = evento.target.closest("summary");
  const periodo = titulo?.parentElement;
  if (!periodo?.dataset.periodo || evento.target.closest("button")) return;
  periodosAbiertos.set(periodo.dataset.periodo, !periodo.open); // el clic todavía no lo ha abierto o cerrado
});
// Al abrir un mes de mensajes se ve lo más nuevo, que va abajo
document.addEventListener("toggle", (evento) => {
  if (evento.target.open && evento.target.matches?.(".mes-cobros, .semana-cobros")) bajarHilos(evento.target);
}, true);

/** Historial de créditos de un mecánico, por año y mes. */
const historialCreditos = (clave, lista) => porAnioYMes(clave, lista, {
  nombres: ["cambio", "cambios"], total: (items) => conSigno(items.reduce((n, h) => n + h.puntos, 0)),
  contenido: (items) => `<ul class="lista">${items.map((h) => `
    <li><div class="fila-lista"><span class="principal"><strong>${esc(h.motivo)}</strong><span>${fechaHora(h.fecha)}</span></span>
      <strong class="${h.puntos > 0 ? "positivo" : h.puntos < 0 ? "negativo" : "texto-tenue"}">${conSigno(h.puntos)}</strong></div></li>`).join("")}</ul>`,
});

/** Fecha arriba y, al par, la hora si se guardó. */
const celdaFechaHora = (texto, nota = "") => `<div class="celda-doble"><strong class="sin-saltos">${texto.length > 10 ? `${fecha(texto.slice(0, 10))} · ${hora(new Date(texto.replace(" ", "T")))}` : fecha(texto)}</strong>${nota ? `<span>${nota}</span>` : ""}</div>`;

function tablaVentas(ventas) {
  return ventas.length ? porAnioYMes("ventas", ventas, {
    nombres: ["venta", "ventas"], total: (items) => dinero(items.reduce((n, v) => n + v.total, 0)), buscando: Boolean(estado.buscarCobros?.trim()),
    contenido: (items) => `<div class="tabla-contenedor"><table>
    <thead><tr><th>Fecha</th><th>Repuesto</th><th class="numero">Cantidad</th><th>Pagó</th><th>Forma</th><th>Registró</th><th class="numero">Total</th><th></th></tr></thead>
    <tbody>${items.map((v) => `<tr>
      <td>${celdaFechaHora(v.fecha)}</td>
      <td><div class="celda-doble"><strong>${esc(v.repuesto)}</strong><span>${dinero(v.precio_unitario)} c/u</span></div></td>
      <td class="numero">${v.cantidad}</td><td>${quienPago(v)}</td><td>${detalleMetodo(v)}</td>
      <td>${esc(v.registrado_por || "—")}</td><td class="numero"><strong>${dinero(v.total)}</strong></td>
      <td class="acciones-fila">${botonPdf(`/ventas/${v.id}/pdf`, "Factura")}</td></tr>`).join("")}
    </tbody></table></div>` })
    : `<div class="vacio">${icono("repuestos")}<strong>Sin ventas todavía</strong></div>`;
}

const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;
const MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"];

/** «1 mes de retraso» desde que se cumple un mes sin pagar un trabajo listo; antes, cuántos días debe. */
function textoRetraso(c) {
  if (c.meses_retraso >= 1) return `${plural(c.meses_retraso, "mes", "meses")} de retraso`;
  if (c.deuda_desde) return c.dias_retraso ? `Debe hace ${plural(c.dias_retraso, "día", "días")}` : "Debe desde hoy";
  return "";
}
function insigniaRetraso(c) {
  const texto = textoRetraso(c);
  if (!texto) return `<span class="texto-tenue">—</span>`;
  const atrasado = c.meses_retraso >= 1;
  return `<span class="insignia ${atrasado ? "insignia-peligro retraso" : "insignia-baja"}" title="Debe desde el ${fecha(c.deuda_desde)}">${icono(atrasado ? "alerta" : "reloj")}${texto}</span>`;
}

function tablaCobros(lista, filtro) {
  // Cada proyecto va en el mes de su último pago (o en el que ingresó, si no ha pagado); los retrasados, en el que empezó la deuda
  const retrasados = filtro === "retrasados";
  const fechaDe = (c) => (retrasados ? c.deuda_desde : c.ultimo_pago ?? c.fecha_ingreso);
  const notaFecha = (c) => (retrasados ? "Debe desde" : c.ultimo_pago ? "Último pago" : "Ingresó");
  const sumar = (items, campo) => dinero(items.reduce((total, c) => total + c[campo], 0));
  if (!lista.length) {
    return `<div class="vacio">${icono("dinero")}<strong>Nada por aquí</strong><span>${estado.buscarCobros ? "Pruebe con otras letras en el buscador." : filtro === "retrasados" ? "Ningún cliente lleva un mes o más sin pagar." : "No hay proyectos en este filtro."}</span></div>`;
  }
  const ordenada = ["todos", "pagado"].includes(filtro) ? lista.toSorted((a, b) => fechaDe(b).localeCompare(fechaDe(a))) : lista;
  return porAnioYMes(`cobros-${filtro}`, ordenada, {
    nombres: ["proyecto", "proyectos"], fechaDe, antiguos: retrasados, buscando: Boolean(estado.buscarCobros?.trim()),
    resumen: (items) => `${plural(items.length, "proyecto", "proyectos")} · pagado ${sumar(items, "pagado")}`,
    total: (items) => `Saldo ${sumar(items, "saldo")}`,
    contenido: (items) => `<div class="tabla-contenedor"><table>
    <thead><tr><th>Fecha</th><th>Proyecto</th><th>Cliente</th><th>Estado</th><th class="numero">Total</th><th class="numero">Pagado</th><th class="numero">Saldo</th><th>Pago</th><th>Retraso</th><th></th></tr></thead>
    <tbody>${items.map((c) => `<tr class="${c.meses_retraso >= 1 ? "fila-retrasada" : ""}">
      <td>${celdaFechaHora(fechaDe(c), notaFecha(c))}</td>
      <td><div class="celda-doble"><strong>#${c.id} <span class="placa">${esc(c.placa)}</span></strong><span>${esc(c.marca)} ${esc(c.modelo)}${claseYGamaPorPlaca(c.placa)}</span></div></td>
      <td><div class="celda-doble"><strong>${esc(c.cliente)}</strong><span class="mono">${esc(c.telefono)}</span></div></td>
      <td>${insigniaEstado(c.estado)}</td>
      <td class="numero">${dinero(c.total)}</td><td class="numero">${dinero(c.pagado)}</td><td class="numero"><strong>${dinero(c.saldo)}</strong></td>
      <td>${insigniaPago(c.estado_pago)}</td>
      <td>${insigniaRetraso(c)}</td>
      <td class="acciones-fila">
        <button type="button" class="boton boton-icono" data-pagos="${c.id}" aria-label="Ver pagos" title="Ver pagos">${icono("reloj")}</button>
        <button type="button" class="boton boton-icono" data-pdf="/ordenes/${c.id}/factura" aria-label="Factura del proyecto" title="Factura: todo lo que se hizo y se gastó">${icono("factura")}</button>
        ${c.saldo > 0 && ESTADOS_EDITABLES.includes(c.estado) ? `<button type="button" class="boton boton-secundario boton-chico" data-anticipo="${c.id}" title="Pago anticipado">${icono("anticipo")} Anticipo</button>` : ""}
        ${c.saldo > 0 && !ESTADOS_EDITABLES.includes(c.estado) ? `<button type="button" class="boton boton-secundario boton-chico" data-cobrar="${c.id}">${icono("dinero")} Cobrar</button>` : ""}
      </td></tr>`).join("")}
    </tbody></table></div>` });
}

/** Todos los cobros por año y mes, con su factura. `conArchivo` agrega el PDF y el Excel de cada período. */
function htmlHistorialMensual(lista, buscando, conArchivo = false) {
  if (!lista.length) return `<div class="vacio">${icono(buscando ? "buscar" : "factura")}<strong>${buscando ? "Ningún cobro coincide" : "Todavía no hay cobros"}</strong>${buscando ? "<span>Pruebe con menos palabras.</span>" : ""}</div>`;
  const archivados = new Set(estado.datos.archivoCobros.map((a) => a.periodo));
  return porAnioYMes(conArchivo ? "historial" : "mensual", lista, {
    nombres: ["cobro", "cobros"], total: (items) => dinero(sumarMontos(items)), buscando, contenido: tablaHistorial,
    extra: conArchivo && !buscando ? (periodo) => `${archivados.has(periodo) ? `<span class="insignia insignia-ok">${icono("candado")}Archivado</span>` : ""}${botonesPeriodo(periodo)}` : undefined,
  });
}

const FILTROS_COBROS = [
  ["saldo", "Con saldo"], ["retrasados", "Pagos retrasados"], ["pagado", "Pagados"], ["todos", "Todos"],
  ["anticipos", "Anticipos"], ["ventas", "Ventas de repuestos"], ["mensual", "Historial por mes"],
];

function pintarCobros() {
  const { cobros, ventas, anticipos, historialCobros } = estado.datos;
  const filtro = estado.filtroCobros ?? "saldo";
  // El buscador filtra mientras se escribe, en cualquier pestaña
  const termino = (estado.buscarCobros ?? "").trim().toLowerCase();
  const coincide = (texto) => !termino || texto.toLowerCase().includes(termino);
  // Los que llevan más tiempo sin pagar van primero
  const porRetraso = (a, b) => b.dias_retraso - a.dias_retraso || b.id - a.id;
  const conSaldo = cobros.filter((c) => c.saldo > 0);
  const retrasados = conSaldo.filter((c) => c.meses_retraso >= 1).sort(porRetraso);
  const suma = (lista, campo) => lista.reduce((total, c) => total + c[campo], 0);
  const textoCobro = (c) => `#${c.id} ${c.placa} ${c.marca} ${c.modelo} ${c.cliente} ${c.telefono} ${nombreEstado(c.estado)} ${ESTADOS_PAGO[c.estado_pago].nombre} ${textoRetraso(c)}`;
  const listas = { saldo: [...conSaldo].sort(porRetraso), retrasados, pagado: cobros.filter((c) => c.estado_pago === "pagado"), todos: cobros };

  let contenido;
  let conteo;
  if (filtro === "anticipos") {
    const lista = anticipos.filter((a) => coincide(`#${a.orden_id} ${a.placa} ${a.marca} ${a.modelo} ${a.cliente} ${a.pagador_nombres ?? ""} ${a.pagador_apellidos ?? ""} ${a.pagador_identidad ?? ""}`));
    contenido = htmlAnticipos(lista);
    conteo = plural(lista.length, "anticipo", "anticipos");
  } else if (filtro === "ventas") {
    const lista = ventas.filter((v) => coincide(`${v.repuesto} ${v.pagador_nombres} ${v.pagador_apellidos} ${v.pagador_identidad} ${v.metodo}`));
    contenido = tablaVentas(lista);
    conteo = plural(lista.length, "venta", "ventas");
  } else if (filtro === "mensual") {
    const lista = historialCobros.filter((h) => coincide(`${h.numero} ${h.concepto} ${h.pagador ?? ""} ${h.identidad ?? ""} ${h.nota} ${h.metodo} ${h.tipo} ${MESES[Number(h.fecha.slice(5, 7)) - 1]} ${h.fecha.slice(0, 4)}`));
    contenido = htmlHistorialMensual(lista, Boolean(termino));
    conteo = plural(lista.length, "cobro", "cobros");
  } else {
    const lista = listas[filtro].filter((c) => coincide(textoCobro(c)));
    contenido = tablaCobros(lista, filtro);
    conteo = plural(lista.length, "proyecto", "proyectos");
  }

  $("#vista").innerHTML = `
    <div class="estadisticas">
      <div class="panel estadistica"><span class="etiqueta">${icono("dinero")} Por cobrar</span><span class="valor">${dinero(suma(conSaldo, "saldo"))}</span><span class="detalle">${plural(conSaldo.length, "proyecto", "proyectos")} con saldo</span></div>
      <div class="panel estadistica"><span class="etiqueta">${icono("check")} Cobrado en trabajos</span><span class="valor">${dinero(suma(cobros, "pagado"))}</span><span class="detalle">pagos y anticipos de proyectos</span></div>
      <div class="panel estadistica"><span class="etiqueta">${icono("repuestos")} Ventas de repuestos</span><span class="valor">${dinero(suma(ventas, "total"))}</span><span class="detalle">${plural(ventas.length, "venta", "ventas")} de producto individual</span></div>
      <div class="panel estadistica ${retrasados.length ? "alerta" : ""}"><span class="etiqueta">${icono("alerta")} Pagos retrasados</span><span class="valor">${retrasados.length}</span>
        <span class="detalle">${retrasados.length ? `el más antiguo: ${plural(retrasados[0].meses_retraso, "mes", "meses")} · ${dinero(suma(retrasados, "saldo"))}` : "ninguno con un mes o más"}</span></div>
    </div>
    <section class="panel">
      <div class="barra-herramientas">
        <div class="pestanas-filtro" role="tablist">
          ${FILTROS_COBROS.map(([clave, texto]) => {
            const n = clave === "retrasados" ? retrasados.length : clave === "anticipos" ? anticipos.length : null;
            const cuenta = n === null ? "" : ` <span class="${clave === "retrasados" && n ? "contador-pestana" : "cuenta-pestana"}">${n}</span>`;
            return `<button type="button" class="pestana-filtro ${clave === filtro ? "activa" : ""}" data-filtro="${clave}">${texto}${cuenta}</button>`;
          }).join("")}
        </div>
      </div>
      <div class="barra-herramientas barra-buscar-cobros">
        <label class="buscador">${icono("buscar")}
          <input id="buscar-cobros" type="search" placeholder="Buscar por cliente, placa, número, factura, ID…" value="${esc(estado.buscarCobros ?? "")}" aria-label="Buscar cobros" autocomplete="off" />
        </label>
        ${filtro === "anticipos" ? `<button type="button" class="boton boton-primario boton-chico" id="nuevo-anticipo">${icono("anticipo")} Registrar anticipo</button>` : ""}
        <span class="conteo">${conteo}</span>
      </div>
      ${contenido}
    </section>`;

  $("#vista").querySelectorAll("[data-filtro]").forEach((boton) =>
    boton.addEventListener("click", () => { estado.filtroCobros = boton.dataset.filtro; pintarCobros(); })
  );
  const buscador = $("#buscar-cobros");
  buscador.addEventListener("input", () => {
    estado.buscarCobros = buscador.value;
    const posicion = buscador.selectionStart;
    pintarCobros();
    const nuevo = $("#buscar-cobros");
    nuevo.focus();
    nuevo.setSelectionRange(posicion, posicion);
  });
  $("#nuevo-anticipo")?.addEventListener("click", () => registrarPago(undefined, "anticipo"));
  $("#vista").querySelectorAll("[data-cobrar]").forEach((boton) =>
    boton.addEventListener("click", () => registrarPago(porId(cobros, Number(boton.dataset.cobrar))))
  );
  $("#vista").querySelectorAll("[data-anticipo]").forEach((boton) =>
    boton.addEventListener("click", () => registrarPago(porId(cobros, Number(boton.dataset.anticipo)), "anticipo"))
  );
  $("#vista").querySelectorAll("[data-pagos]").forEach((boton) =>
    boton.addEventListener("click", () => verPagos(Number(boton.dataset.pagos)))
  );
}

/** Pestaña «Anticipos» de Cobros: los adelantos registrados y los proyectos que todavía pueden recibir uno. */
function htmlAnticipos(lista = estado.datos.anticipos) {
  const { anticipos, cobros } = estado.datos;
  const conAnticipo = new Set(anticipos.map((a) => a.orden_id));
  // Proyectos activos con saldo: son los que todavía pueden recibir un anticipo
  const pueden = cobros.filter((c) => c.saldo > 0 && ESTADOS_EDITABLES.includes(c.estado));
  const sinAnticipo = pueden.filter((c) => !conAnticipo.has(c.id)).length;
  const total = anticipos.reduce((suma, a) => suma + a.monto, 0);
  return `
    <div class="resumen-anticipos">
      <div><span>Total anticipado</span><strong>${dinero(total)}</strong></div>
      <div><span>Proyectos con anticipo</span><strong>${conAnticipo.size}</strong></div>
      <div><span>Pueden recibir anticipo</span><strong>${pueden.length}</strong></div>
      <div><span>Activos sin anticipo</span><strong class="${sinAnticipo ? "negativo" : ""}">${sinAnticipo}</strong></div>
    </div>
    ${lista.length ? porAnioYMes("anticipos", lista, {
      nombres: ["anticipo", "anticipos"], total: (items) => dinero(sumarMontos(items)), buscando: Boolean(estado.buscarCobros?.trim()),
      contenido: (items) => `<div class="tabla-contenedor"><table>
      <thead><tr><th>Fecha</th><th>Proyecto</th><th>Cliente</th><th>Entrega</th><th>Pagó</th><th>Forma</th><th>Registró</th><th class="numero">Monto</th><th></th></tr></thead>
      <tbody>${items.map((a) => `<tr>
        <td>${celdaFechaHora(a.fecha)}</td>
        <td><div class="celda-doble"><strong>#${a.orden_id} <span class="placa">${esc(a.placa)}</span></strong><span>${esc(a.marca)} ${esc(a.modelo)}${claseYGamaPorPlaca(a.placa)} · ${esc(nombreEstado(a.estado))}</span></div></td>
        <td>${esc(a.cliente)}</td>
        <td>${insigniaLimite(a.fecha_limite, a.estado)}</td>
        <td>${quienPago(a)}</td><td>${detalleMetodo(a)}</td><td>${esc(a.registrado_por || "—")}</td>
        <td class="numero"><strong>${dinero(a.monto)}</strong></td>
        <td class="acciones-fila">${botonPdf(`/pagos/${a.id}/pdf`, "Factura")}
          <button type="button" class="boton boton-icono" data-pagos="${a.orden_id}" aria-label="Ver pagos del proyecto" title="Ver pagos del proyecto">${icono("reloj")}</button></td>
      </tr>`).join("")}
      </tbody></table></div>` })
      : `<div class="vacio">${icono("anticipo")}<strong>Todavía no hay anticipos</strong></div>`}
    <h3 class="subtitulo-panel">Proyectos que pueden recibir anticipo <span class="conteo">${pueden.length}</span></h3>
    ${pueden.length ? `<ul class="lista">${pueden.map((c) => `
      <li><div class="fila-lista">
        <span class="principal"><strong>#${c.id} · ${esc(c.placa)} · ${esc(c.marca)} ${esc(c.modelo)}${claseYGamaPorPlaca(c.placa)}</strong>
          <span>${esc(c.cliente)} · ${esc(nombreEstado(c.estado))} · saldo ${dinero(c.saldo)}${conAnticipo.has(c.id) ? " · ya tiene anticipo" : ""}</span></span>
        ${insigniaLimite(porId(estado.datos.ordenes, c.id)?.fecha_limite, c.estado)}
        <button type="button" class="boton boton-secundario boton-chico" data-anticipo="${c.id}">${icono("anticipo")} Anticipo</button>
      </div></li>`).join("")}</ul>`
      : `<p class="vacio-chico">No hay proyectos activos con saldo.</p>`}`;
}

// ===================== Recepción: almacén e historial de vehículos =====================
function enviarMaterial(repuesto) {
  const activos = estado.datos.ordenes.filter((o) => ESTADOS_EDITABLES.includes(o.estado));
  if (!activos.length) {
    aviso("No hay proyectos activos a los que enviar material", "error");
    return;
  }
  abrirFormulario({
    titulo: `Enviar ${repuesto.nombre}`,
    subtitulo: `Quedan ${repuesto.existencia} en el almacén`,
    campos: [
      {
        nombre: "orden_id", etiqueta: "Proyecto", tipo: "select", requerido: true, completo: true,
        opciones: activos.map((o) => {
          const v = porId(estado.datos.vehiculos, o.vehiculo_id);
          const lider = porId(estado.datos.mecanicos, o.mecanico_id);
          return { valor: o.id, texto: `#${o.id} · ${v?.placa ?? ""} ${v?.marca ?? ""} ${v?.modelo ?? ""} — líder ${lider?.nombre ?? ""}` };
        }),
      },
      { nombre: "cantidad", etiqueta: "Cantidad", tipo: "number", requerido: true, min: 1, max: repuesto.existencia, paso: 1, porDefecto: 1 },
    ],
    textoBoton: "Enviar al equipo",
    enviar: async (datos) => {
      await api(`/ordenes/${datos.orden_id}/repuestos`, { metodo: "POST", datos: { repuesto_id: repuesto.id, cantidad: datos.cantidad } });
      aviso(`Material enviado al proyecto #${datos.orden_id}`);
    },
  });
}

async function abrirHistorialVehiculo(vehiculo) {
  const historial = await intentar(() => api(`/vehiculos/${vehiculo.id}/historial`));
  if (!historial) return;
  const dueno = porId(estado.datos.clientes, vehiculo.cliente_id);
  const gastado = historial.reduce((total, p) => total + p.total, 0);
  const debe = historial.reduce((total, p) => total + Math.max(0, p.total - p.pagado), 0);
  abrirDialogo(`
    ${encabezadoDialogo(
      `<span class="placa">${esc(vehiculo.placa)}</span> ${esc(vehiculo.marca)} ${esc(vehiculo.modelo)} ${vehiculo.anio}`,
      `${esc(dueno?.nombre ?? "—")} · ${insigniasAuto(vehiculo)}`
    )}
    <div class="dialogo-cuerpo">
      <div class="leyenda leyenda-tres">
        <div><strong>${historial.length}</strong><span>Proyectos</span></div>
        <div><strong>${dinero(gastado)}</strong><span>Total en el taller</span></div>
        <div><strong class="${debe > 0 ? "negativo" : ""}">${dinero(debe)}</strong><span>Saldo pendiente</span></div>
      </div>
      <h3 class="seccion-titulo">Historial</h3>
      ${historial.length ? porAnioYMes(`vehiculo-${vehiculo.id}`, historial, {
        fechaDe: (p) => p.fecha_ingreso, nombres: ["proyecto", "proyectos"], total: (items) => dinero(items.reduce((n, p) => n + p.total, 0)),
        contenido: (items) => `<ul class="lista">${items.map((p) => `
        <li><button type="button" class="fila-lista" data-proyecto="${p.id}">
          <span class="principal"><strong>#${p.id} · ${esc(p.diagnostico || "Sin descripción")}</strong>
            <span>${fecha(p.fecha_ingreso)} · líder ${esc(p.lider)}${p.calificacion ? ` · ${esc(nombreCalificacion(p.calificacion))}` : ""}</span></span>
          <span class="historial-montos"><strong>${dinero(p.total)}</strong>${p.total - p.pagado > 0 ? `<span class="negativo">debe ${dinero(p.total - p.pagado)}</span>` : `<span class="positivo">pagado</span>`}</span>
          ${insigniaEstado(p.estado)}
        </button></li>`).join("")}</ul>` }) : `<p class="vacio-chico" style="padding-left:0">Este vehículo todavía no ha tenido proyectos.</p>`}
    </div>
    <div class="dialogo-pie"><button type="button" class="boton boton-secundario" data-cerrar>Cerrar</button></div>`, (raiz) => {
    raiz.querySelectorAll("[data-proyecto]").forEach((boton) =>
      boton.addEventListener("click", () => abrirOrden(Number(boton.dataset.proyecto)))
    );
  });
}

/** «Problemas que surgieron»: avisos del equipo durante el trabajo y la nota final al terminar. */
function listaNovedades(novedades) {
  return `<h3 class="seccion-titulo">Problemas que surgieron <span class="conteo">${novedades.length}</span></h3>
    ${novedades.length ? `<ul class="lista-novedades">${novedades.map((n) => `
      <li class="${n.tipo === "listo" ? "final" : ""}"><span class="punto-novedad"></span>
        <div><strong>${esc(n.mensaje)}</strong><span>${esc(n.mecanico ?? "—")} · ${fechaHora(n.fecha)}${n.tipo === "listo" ? " · al terminar" : ""}</span></div></li>`).join("")}</ul>`
      : `<p class="vacio-chico" style="padding-left:0">El equipo no ha reportado problemas en este trabajo.</p>`}`;
}

// ===================== Recepción: mensajes a los mecánicos =====================
function nuevoMensaje(valores = {}) {
  const activos = estado.datos.mecanicos.filter((m) => m.activo).sort((a, b) => a.nombre.localeCompare(b.nombre));
  const ocupados = mecanicosOcupados();
  abrirFormulario({
    titulo: "Mensaje a los mecánicos",
    subtitulo: "",
    valores,
    campos: [
      {
        nombre: "mecanico_ids", etiqueta: "Para", tipo: "checks", completo: true, buscable: true, textoBuscar: "Buscar mecánico…",
        opciones: activos.map((m) => ({
          valor: m.id, texto: m.nombre,
          detalle: `${m.nivel}${ocupados.has(m.id) ? ` · en el proyecto #${ocupados.get(m.id)}` : " · sin proyecto activo"}`,
        })),
      },
      { nombre: "asunto", etiqueta: "Asunto", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "texto", etiqueta: "Mensaje", tipo: "textarea", requerido: true, minlength: 3, maxlength: 1000, completo: true },
      {
        nombre: "orden_id", etiqueta: "Proyecto relacionado", tipo: "select", textoVacio: "Ninguno", completo: true,
        opciones: estado.datos.ordenes.filter((o) => o.estado !== "entregado").map((o) => ({
          valor: o.id, texto: `#${o.id} · ${porId(estado.datos.vehiculos, o.vehiculo_id)?.placa ?? ""} · ${nombreEstado(o.estado)}`,
        })),
      },
    ],
    textoBoton: "Enviar mensaje",
    enviar: async (datos) => {
      if (!datos.mecanico_ids.length) throw new Error("Elija al menos un mecánico");
      const enviados = await api("/mensajes", { metodo: "POST", datos });
      aviso(enviados.length === 1 ? `Mensaje enviado a ${enviados[0].mecanico}` : `Mensaje enviado a ${enviados.length} mecánicos`);
    },
  });
}

// ===================== Historial de mensajes (compartido) =====================
/** Un mensaje como burbuja de conversación. `propio`: lo envió quien está mirando (va a la derecha). */
function burbujaMensaje(m, { propio, quien, nota = "", nuevo = false, extra = "" }) {
  return `<li class="burbuja ${propio ? "propia" : ""} ${nuevo ? "nueva" : ""}">
      <strong>${esc(m.asunto)}</strong>
      <p>${esc(m.texto)}</p>
      <span class="burbuja-pie">${esc(quien)} · ${fechaHora(m.fecha)}${m.orden_id ? ` · proyecto #${m.orden_id}` : ""}${nota ? ` · ${nota}` : ""}</span>
      ${extra ? `<div class="burbuja-acciones">${extra}</div>` : ""}
    </li>`;
}

/** Filtro del historial: todos, solo los recibidos o solo los enviados por quien mira. */
const FILTROS_HISTORIAL = [["todos", "Todos"], ["recibidos", "Recibidos"], ["enviados", "Enviados"]];
const pestanasHistorial = (actual) => `<div class="pestanas-filtro" role="tablist" aria-label="Filtrar historial">
    ${FILTROS_HISTORIAL.map(([clave, texto]) => `<button type="button" class="pestana-filtro ${clave === actual ? "activa" : ""}" data-historial="${clave}">${texto}</button>`).join("")}
  </div>`;

/** Deja cada hilo mostrando lo más reciente (abajo), como en un chat. */
const bajarHilos = (raiz) => raiz.querySelectorAll(".hilo").forEach((hilo) => (hilo.scrollTop = hilo.scrollHeight));

// ===================== Recepción: bandeja =====================
const PESTANAS_BANDEJA = [
  { clave: "peticiones", icono: "repuestos", tono: "reparacion", titulo: "Peticiones de material", cuenta: () => estado.datos.peticiones.filter((p) => p.estado === "pendiente").length },
  { clave: "reportes", icono: "reporte", tono: "peligro", titulo: "Reportes y avisos",
    cuenta: () => estado.datos.reportesTaller.filter((r) => r.estado === "abierto").length + mensajesSinLeer().length + avisosBandeja().filter((n) => !n.leida).length + mensajesAyudantesSinLeer().length },
];
const TIPO_AVISO = { listo: ["Trabajo listo", "insignia-ok"], avance: ["Avance", "insignia-premium"], reporte: ["Reporte", "insignia-peligro"] };
const avisosBandeja = () => estado.datos.notificaciones.filter((n) => n.tipo !== "reporte");
const mensajesSinLeer = () => estado.datos.mensajes.filter((m) => m.direccion === "a_recepcion" && !m.leido);
const pendientesBandeja = () => PESTANAS_BANDEJA.reduce((total, p) => total + p.cuenta(), 0);

function pintarBandeja() {
  // Dos estaciones: Peticiones de material y Reportes y avisos (reportes, avisos y mensajes)
  const pestana = estado.pestanaBandeja === "peticiones" || !estado.pestanaBandeja ? "peticiones" : "reportes";
  let contenido = "";

  // Cada apartado tiene dos partes: «Por atender» y su «Historial», donde solo queda lo ya procesado.
  // Nada aparece dos veces: los reportes viven solo en Reportes y el material enviado solo en Peticiones.
  const seccion = (titulo, simbolo, n, cuerpo, extra = "") => {
    const llave = `bandeja|${pestana}|${titulo}`;
    return `
    <details class="panel seccion-bandeja seccion-plegable" data-periodo="${esc(llave)}" ${(periodosAbiertos.get(llave) ?? true) ? "open" : ""}>
      <summary class="panel-encabezado"><h2><span class="flecha-plegable">${icono("flecha")}</span>${icono(simbolo)}${titulo}${n === null ? "" : ` <span class="conteo">${n}</span>`}</h2>${extra}</summary>
      ${cuerpo}
    </details>`;
  };
  const historial = (clave, items, opciones) => items.length
    ? porAnioYMes(clave, items, opciones) : `<p class="vacio-chico">Todavía no hay nada procesado.</p>`;

  if (pestana === "peticiones") {
    const pendientes = estado.datos.peticiones.filter((p) => p.estado === "pendiente");
    const respondidas = estado.datos.peticiones.filter((p) => p.estado !== "pendiente");
    const resultado = (p) => p.estado === "rechazada" ? `<span class="insignia insignia-peligro">Rechazada</span>`
      : p.recibida_en ? `<span class="insignia insignia-ok">${icono("check")}Recibido</span>`
      : `<span class="insignia insignia-premium">${icono("camion")}En camino</span>`;
    contenido = seccion("Por atender", "bandeja", pendientes.length, pendientes.length ? conMas("bandeja-peticiones", pendientes, ["petición", "peticiones"], (lista) => `<div class="rejilla-tarjetas rejilla-bandeja">${lista.map((p) => `
        <article class="panel tarjeta-bandeja">
          <div class="arriba"><span class="placa">${esc(p.placa)}</span><span class="numero-orden">Proyecto #${p.orden_id}</span></div>
          <strong class="pide">${esc(p.repuesto)} × ${p.cantidad}</strong>
          <span class="${p.existencia >= p.cantidad ? "texto-tenue" : "negativo"}">Quedan ${p.existencia} en el almacén</span>
          ${p.motivo ? `<p>«${esc(p.motivo)}»</p>` : ""}
          <span class="texto-tenue de-quien">${esc(p.mecanico)} · ${fechaHora(p.fecha)}</span>
          <div class="acciones-tarjeta">
            <button type="button" class="boton boton-secundario boton-chico" data-rechazar="${p.id}">Rechazar</button>
            <button type="button" class="boton boton-primario boton-chico" data-enviar="${p.id}" ${p.existencia < p.cantidad ? "disabled" : ""} title="Se descuenta del almacén y llega al proyecto">${icono("enviar")} Aceptar y enviar</button>
          </div>
        </article>`).join("")}</div>`) : `<p class="vacio-chico">${icono("check")}Sin peticiones pendientes</p>`)
      + seccion("Historial", "reloj", respondidas.length, historial("peticiones", respondidas, {
        fechaDe: (p) => p.fecha_respuesta ?? p.fecha, nombres: ["petición", "peticiones"],
        contenido: (items) => `<ul class="lista">${items.map((p) => `
        <li><div class="fila-lista"><span class="principal"><strong>${esc(p.repuesto)} × ${p.cantidad} · proyecto #${p.orden_id}</strong>
          <span>${esc(p.mecanico)} · ${fechaHora(p.fecha_respuesta ?? p.fecha)}${p.respuesta ? ` · «${esc(p.respuesta)}»` : ""}</span></span>
          ${resultado(p)}</div></li>`).join("")}</ul>`,
      }));
  } else {
    // «Reportes y avisos»: todo lo que llega de los mecánicos y ayudantes que no es una petición de material
    const abiertos = estado.datos.reportesTaller.filter((r) => r.estado === "abierto");
    const resueltos = estado.datos.reportesTaller.filter((r) => r.estado !== "abierto");
    const etiqueta = (r) => `<span class="insignia ${r.tipo === "desempeno" ? "insignia-lujo" : "insignia-peligro"}">${r.tipo === "desempeno" ? `${icono("estrella")}Reporte del líder` : `Reporte · ${esc(TIPOS_REPORTE[r.tipo])}`}</span>`;
    const resultado = (r) => r.sobre_mecanico ? `<span class="resultado-reporte">${r.penalizacion ? `Se le bajaron <strong class="negativo">${r.penalizacion} créditos</strong>` : "Sin bajar créditos"}${r.comentario ? ` · «${esc(r.comentario)}»` : ""}</span>` : "";
    const avisos = avisosBandeja();
    const ayudantes = estado.datos.mensajesAuxiliares ?? [];
    const insignia = (clase, texto) => `<span class="insignia ${clase}">${texto}</span>`;
    const botonProyecto = (id) => id ? `<button type="button" class="boton boton-icono" data-ver-proyecto="${id}" aria-label="Ver proyecto" title="Ver proyecto">${icono("ordenes")}</button>` : "";
    const botonLeido = (atributo, id) => `<button type="button" class="boton boton-icono" ${atributo}="${id}" aria-label="Marcar como leído" title="Marcar como leído">${icono("check")}</button>`;

    // Por atender: reportes abiertos (tarjetas) y, debajo, avisos y mensajes sin leer
    const nuevos = [
      ...avisos.filter((n) => !n.leida).map((n) => ({ fecha: n.fecha, html: `
        <li class="no-leida"><div class="fila-lista fila-mensaje">${insignia(TIPO_AVISO[n.tipo][1], TIPO_AVISO[n.tipo][0])}
          <span class="principal"><strong>${esc(n.mensaje)}</strong><span>${esc(n.mecanico ?? "—")} · ${fechaHora(n.fecha)}</span></span>
          <span class="acciones-mensaje">${botonProyecto(n.orden_id)}${botonLeido("data-leida", n.id)}</span></div></li>` })),
      ...mensajesSinLeer().map((m) => ({ fecha: m.fecha, html: `
        <li class="no-leida"><div class="fila-lista fila-mensaje">${insignia("insignia-premium", "Mensaje")}
          <span class="principal"><strong>${esc(m.asunto)}</strong><span>De ${esc(m.mecanico)} · ${fechaHora(m.fecha)}${m.orden_id ? ` · proyecto #${m.orden_id}` : ""}</span>
            <span class="texto-mensaje">${esc(m.texto)}</span></span>
          <span class="acciones-mensaje">${botonProyecto(m.orden_id)}
            <button type="button" class="boton boton-icono" data-responder="${m.id}" aria-label="Responder" title="Responder">${icono("enviar")}</button>
            ${botonLeido("data-mensaje-leido", m.id)}</span></div></li>` })),
      ...mensajesAyudantesSinLeer().map((m) => ({ fecha: m.fecha, html: `
        <li class="no-leida"><div class="fila-lista fila-mensaje">${insignia("insignia-neutra", `${icono("camion")}Ayudante`)}
          <span class="principal"><strong>${esc(m.asunto)}</strong><span>De ${esc(m.auxiliar)} · ${fechaHora(m.fecha)}</span><span class="texto-mensaje">${esc(m.texto)}</span></span>
          <span class="acciones-mensaje">
            <button type="button" class="boton boton-icono" data-responder-ayudante="${m.id}" aria-label="Responder" title="Responder">${icono("enviar")}</button>
            ${botonLeido("data-leido-ayudante", m.id)}</span></div></li>` })),
    ].sort((a, b) => b.fecha.localeCompare(a.fecha));
    const porAtender = abiertos.length + nuevos.length;
    const tarjetas = abiertos.length ? conMas("bandeja-reportes", abiertos, ["reporte", "reportes"], (lista) => `<div class="rejilla-tarjetas rejilla-bandeja">${lista.map((r) => `
        <article class="panel tarjeta-bandeja ${r.tipo === "desempeno" ? "de-lider" : ""}">
          <div class="arriba">${etiqueta(r)}</div>
          <strong>${esc(r.titulo)}</strong>
          ${r.sobre_mecanico ? `<span class="sobre">Sobre <strong>${esc(r.sobre_mecanico)}</strong></span>` : ""}
          <p>${esc(r.descripcion)}</p>
          <span class="texto-tenue de-quien">${esc(r.mecanico)} · ${fechaHora(r.fecha)}${r.orden_id ? ` · proyecto #${r.orden_id}` : ""}</span>
          <div class="acciones-tarjeta">${r.tiene_pdf ? botonPdf(`/reportes/${r.id}/pdf`) : ""}
            <button type="button" class="boton boton-primario boton-chico" data-resolver="${r.id}">${icono("check")} ${r.sobre_mecanico ? "Resolver y decidir créditos" : "Marcar resuelto"}</button></div>
        </article>`).join("")}</div>`) : "";

    // Historial: solo lo ya resuelto o leído, todo junto por año y mes
    const hechos = [
      ...resueltos.map((r) => ({ tipo: "reportes", clave: `r${r.id}`, fecha: r.fecha, texto: `${r.titulo} ${r.descripcion} ${r.mecanico} ${r.sobre_mecanico ?? ""}`,
        cabeza: `${etiqueta(r)}<span class="titulo-plegable">${esc(r.titulo)}</span><span class="texto-tenue">${esc(r.mecanico)}</span>`,
        cuerpo: `${r.sobre_mecanico ? `<span class="sobre">Sobre <strong>${esc(r.sobre_mecanico)}</strong></span>` : ""}<p>${esc(r.descripcion)}</p>${resultado(r)}
          ${r.orden_id ? `<span class="texto-tenue">Proyecto #${r.orden_id}</span>` : ""}${r.tiene_pdf ? `<div class="acciones-tarjeta">${botonPdf(`/reportes/${r.id}/pdf`)}</div>` : ""}` })),
      ...avisos.filter((n) => n.leida).map((n) => ({ tipo: "avisos", clave: `a${n.id}`, fecha: n.fecha, texto: `${n.mensaje} ${n.mecanico ?? ""}`,
        cabeza: `${insignia(TIPO_AVISO[n.tipo][1], TIPO_AVISO[n.tipo][0])}<span class="titulo-plegable">${esc(n.mensaje)}</span><span class="texto-tenue">${esc(n.mecanico ?? "—")}</span>`,
        cuerpo: `<p>${esc(n.mensaje)}</p>${n.orden_id ? `<div class="acciones-tarjeta"><button type="button" class="boton boton-secundario boton-chico" data-ver-proyecto="${n.orden_id}">${icono("ordenes")} Ver proyecto #${n.orden_id}</button></div>` : ""}` })),
      ...estado.datos.mensajes.filter((m) => !m.peticion_id && (m.direccion === "a_mecanico" || m.leido)).map((m) => {
        const enviado = m.direccion === "a_mecanico";
        return { tipo: "mensajes", clave: `m${m.id}`, fecha: m.fecha, texto: `${m.asunto} ${m.texto} ${m.mecanico}`,
          cabeza: `${insignia(enviado ? "insignia-ok" : "insignia-premium", enviado ? "Enviado" : "Mensaje")}<span class="titulo-plegable">${esc(m.asunto)}</span><span class="texto-tenue">${enviado ? `Para ${esc(m.mecanico)}` : esc(m.mecanico)}</span>`,
          cuerpo: `<p>${esc(m.texto)}</p><span class="texto-tenue">${enviado ? `${esc(m.remitente)} → ${esc(m.mecanico)} · ${m.leido ? "Leído" : "Sin leer"}` : `De ${esc(m.mecanico)}`}${m.orden_id ? ` · proyecto #${m.orden_id}` : ""}</span>
            <div class="acciones-tarjeta"><button type="button" class="boton boton-secundario boton-chico" data-responder-a="${m.mecanico_id}">${icono("enviar")} Escribir a ${esc(m.mecanico)}</button></div>` };
      }),
      ...ayudantes.filter((m) => m.direccion === "a_auxiliar" || m.leido).map((m) => {
        const enviado = m.direccion === "a_auxiliar";
        return { tipo: "mensajes", clave: `x${m.id}`, fecha: m.fecha, texto: `${m.asunto} ${m.texto} ${m.auxiliar}`,
          cabeza: `${insignia(enviado ? "insignia-ok" : "insignia-neutra", enviado ? "Enviado" : `${icono("camion")}Ayudante`)}<span class="titulo-plegable">${esc(m.asunto)}</span><span class="texto-tenue">${enviado ? `Para ${esc(m.auxiliar)}` : esc(m.auxiliar)}</span>`,
          cuerpo: `<p>${esc(m.texto)}</p><span class="texto-tenue">${enviado ? `${esc(m.remitente)} → ${esc(m.auxiliar)} · ${m.leido ? "Leído" : "Sin leer"}` : `De ${esc(m.auxiliar)}`}</span>
            <div class="acciones-tarjeta"><button type="button" class="boton boton-secundario boton-chico" data-escribir-ayudante="${m.usuario_id}">${icono("enviar")} Escribir a ${esc(m.auxiliar)}</button></div>` };
      }),
    ].sort((a, b) => b.fecha.localeCompare(a.fecha));
    const filtro = estado.filtroBandeja ?? "todos";
    const termino = (estado.buscarHistorial ?? "").trim().toLowerCase();
    const visibles = hechos.filter((h) => (filtro === "todos" || h.tipo === filtro) && (!termino || h.texto.toLowerCase().includes(termino)));
    const cuenta = (tipo) => hechos.filter((h) => tipo === "todos" || h.tipo === tipo).length;
    const filtros = [["todos", "Todo"], ["reportes", "Reportes"], ["avisos", "Avisos"], ["mensajes", "Mensajes"]];

    contenido = seccion("Por atender", "reporte", porAtender,
        porAtender ? `${tarjetas}${nuevos.length ? conMas("bandeja-avisos", nuevos, ["aviso o mensaje", "avisos y mensajes"], (lista) => `<ul class="lista">${lista.map((n) => n.html).join("")}</ul>`) : ""}` : `<p class="vacio-chico">${icono("check")}Nada pendiente</p>`,
        `<span class="acciones-periodo">
          ${avisos.some((n) => !n.leida) ? `<button type="button" class="boton boton-secundario boton-chico" id="leer-todas">Marcar avisos como leídos</button>` : ""}
          <button type="button" class="boton boton-secundario boton-chico" id="nuevo-mensaje-ayudante">${icono("camion")} A ayudantes</button>
          <button type="button" class="boton boton-primario boton-chico" id="nuevo-mensaje">${icono("mas")} Mensaje a mecánicos</button></span>`)
      + seccion("Historial", "reloj", hechos.length, `
        <div class="barra-herramientas">
          <label class="buscador">${icono("buscar")}
            <input id="buscar-historial" type="search" placeholder="Buscar mecánico, ayudante, asunto o texto…" value="${esc(estado.buscarHistorial ?? "")}" aria-label="Buscar en el historial" />
          </label>
          <div class="pestanas-filtro" role="tablist" aria-label="Filtrar historial">${filtros.map(([clave, texto]) =>
            `<button type="button" class="pestana-filtro ${clave === filtro ? "activa" : ""}" data-filtro-bandeja="${clave}">${texto} <span class="cuenta-pestana">${cuenta(clave)}</span></button>`).join("")}</div>
        </div>
        ${visibles.length ? porAnioYMes("historial-bandeja", visibles, {
          nombres: ["registro", "registros"], buscando: Boolean(termino),
          contenido: (items) => `<div class="lista-plegables">${items.map((h) => plegable(`hist|${h.clave}`, "",
            `${h.cabeza}<span class="fecha-plegable">${fechaHora(h.fecha)}</span>`, h.cuerpo)).join("")}</div>`,
        }) : `<p class="vacio-chico">${hechos.length ? "Nada coincide." : "Todavía no hay nada resuelto."}</p>`}`);
  }

  $("#vista").innerHTML = `
    ${estaciones(PESTANAS_BANDEJA.map((p) => ({ tono: p.tono, icono: p.icono, texto: p.titulo, n: p.cuenta(), datos: `data-pestana="${p.clave}"`, activa: p.clave === pestana })), "Bandeja")}
    <div class="cuerpo-bandeja">${contenido}</div>`;

  const vista = $("#vista");
  vista.querySelectorAll("[data-pestana]").forEach((b) => b.addEventListener("click", () => { estado.pestanaBandeja = b.dataset.pestana; pintarBandeja(); }));
  const accion = (selector, hacer) => vista.querySelectorAll(selector).forEach((b) => b.addEventListener("click", () => hacer(b)));
  accion("[data-enviar]", async (b) => {
    if (await intentar(() => api(`/peticiones/${b.dataset.enviar}/enviar`, { metodo: "POST" }))) {
      aviso("Material enviado al equipo");
      await refrescar();
    }
  });
  accion("[data-rechazar]", async (b) => {
    const respuesta = await pedirTexto("Rechazar la petición", "Explique al mecánico por qué (lo verá en su trabajo).", "Rechazar");
    if (respuesta && (await intentar(() => api(`/peticiones/${b.dataset.rechazar}/rechazar`, { metodo: "POST", datos: { respuesta } })))) {
      aviso("Petición rechazada");
      await refrescar();
    }
  });
  accion("[data-resolver]", async (b) => {
    const reporte = porId(estado.datos.reportesTaller, Number(b.dataset.resolver));
    if (!reporte.sobre_mecanico) {
      if (await intentar(() => api(`/reportes/${reporte.id}/resolver`, { metodo: "POST" }))) {
        aviso("Reporte resuelto");
        await refrescar();
      }
      return;
    }
    // Reporte del líder: recepción decide cuánto bajarle la fama al reportado, y se lo envía
    abrirFormulario({
      titulo: `Reporte sobre ${reporte.sobre_mecanico}`,
      subtitulo: `«${reporte.titulo}»: ${reporte.descripcion}`,
      campos: [
        {
          nombre: "penalizacion", etiqueta: "Créditos a bajar", tipo: "number", requerido: true, min: 0, max: 100, paso: 1, porDefecto: 0,
          ayuda: "Números enteros de 0 a 100, según la gravedad de lo que describe el líder. 0 para no bajar.",
        },
        { nombre: "comentario", etiqueta: "Comentario para el mecánico", tipo: "textarea", maxlength: 300, completo: true },
      ],
      textoBoton: "Resolver y enviarle el reporte",
      enviar: async (datos) => {
        datos.penalizacion ??= 0;
        await api(`/reportes/${reporte.id}/resolver`, { metodo: "POST", datos });
        aviso(datos.penalizacion
          ? `${reporte.sobre_mecanico} pierde ${datos.penalizacion} créditos; el reporte le llegó a su bandeja`
          : `Reporte resuelto; le llegó a la bandeja de ${reporte.sobre_mecanico}`);
      },
    });
  });
  $("#nuevo-mensaje")?.addEventListener("click", () => nuevoMensaje());
  accion("[data-filtro-bandeja]", (b) => { estado.filtroBandeja = b.dataset.filtroBandeja; pintarBandeja(); });
  accion("[data-escribir-ayudante]", (b) => mensajeAAyudantes({ usuario_ids: [Number(b.dataset.escribirAyudante)] }));
  $("#nuevo-mensaje-ayudante")?.addEventListener("click", () => mensajeAAyudantes());
  accion("[data-leido-ayudante]", async (b) => {
    if (await intentar(() => api(`/mensajes-auxiliares/${b.dataset.leidoAyudante}/leido`, { metodo: "POST" }))) await refrescar();
  });
  accion("[data-responder-ayudante]", async (b) => {
    const m = porId(estado.datos.mensajesAuxiliares, Number(b.dataset.responderAyudante));
    await intentar(() => api(`/mensajes-auxiliares/${m.id}/leido`, { metodo: "POST" }));
    mensajeAAyudantes({ usuario_ids: [m.usuario_id], asunto: (m.asunto.startsWith("Re: ") ? m.asunto : `Re: ${m.asunto}`).slice(0, 100) });
  });
  accion("[data-responder-a]", (b) => {
    const id = Number(b.dataset.responderA);
    const ultimo = estado.datos.mensajes.find((m) => m.mecanico_id === id);
    nuevoMensaje({ mecanico_ids: [id], orden_id: ultimo?.orden_id ?? null });
  });
  $("#buscar-historial")?.addEventListener("input", (e) => {
    // Se vuelve a pintar el historial filtrado y el cursor sigue donde estaba
    estado.buscarHistorial = e.target.value;
    const posicion = e.target.selectionStart;
    pintarBandeja();
    const nueva = $("#buscar-historial");
    nueva.focus();
    nueva.setSelectionRange(posicion, posicion);
  });
  bajarHilos(vista);
  accion("[data-mensaje-leido]", async (b) => {
    if (await intentar(() => api(`/mensajes/${b.dataset.mensajeLeido}/leido`, { metodo: "POST" }))) await refrescar();
  });
  accion("[data-responder]", async (b) => {
    const m = porId(estado.datos.mensajes, Number(b.dataset.responder));
    if (!m.leido) await intentar(() => api(`/mensajes/${m.id}/leido`, { metodo: "POST" }));
    const asunto = m.asunto.startsWith("Re: ") ? m.asunto : `Re: ${m.asunto}`;
    nuevoMensaje({ mecanico_ids: [m.mecanico_id], asunto: asunto.slice(0, 100), orden_id: m.orden_id });
  });
  accion("[data-leida]", async (b) => {
    if (await intentar(() => api(`/notificaciones/${b.dataset.leida}/leida`, { metodo: "POST" }))) await refrescar();
  });
  accion("[data-ver-proyecto]", (b) => abrirOrden(Number(b.dataset.verProyecto)));
  $("#leer-todas")?.addEventListener("click", async () => {
    if (await intentar(() => api("/notificaciones/leer-todas", { metodo: "POST" }))) await refrescar();
  });
}

/** Pide un texto corto en el diálogo chico. Resuelve con el texto o "" si se canceló. */
async function pedirTexto(titulo, texto, boton) {
  const respuesta = await preguntar(`
    <div class="dialogo-encabezado"><div><h2>${esc(titulo)}</h2><p>${esc(texto)}</p></div></div>
    <div class="dialogo-cuerpo"><div class="campo"><textarea id="texto-pedido" maxlength="200" aria-label="${esc(titulo)}"></textarea></div></div>
    <div class="dialogo-pie">
      <button type="button" class="boton boton-secundario" data-respuesta="">Cancelar</button>
      <button type="button" class="boton boton-primario" id="aceptar-texto">${esc(boton)}</button>
    </div>`);
  return respuesta;
}

// El botón del diálogo de texto devuelve lo escrito (mínimo 3 letras)
confirmacion.addEventListener("click", (evento) => {
  if (evento.target.closest("#aceptar-texto")) {
    const texto = $("#texto-pedido", confirmacion).value.trim();
    if (texto.length < 3) {
      aviso("Escriba al menos 3 letras", "error");
      return;
    }
    confirmacion.close(texto);
  }
});

// ===================== Recepción: historial de movimientos =====================
const TIPOS_MOVIMIENTO = {
  pago: ["Pago", "insignia-ok"],
  anticipo: ["Anticipo", "insignia-premium"],
  pago_anulado: ["Pago anulado", "insignia-peligro"],
  venta: ["Venta", "insignia-lujo"],
  solicitud_aceptada: ["Solicitud aceptada", "insignia-ok"],
  repuesto_usado: ["Repuesto usado", "insignia-baja"],
  repuesto_devuelto: ["Repuesto devuelto", "insignia-neutra"],
};
const FILTROS_MOVIMIENTO = [
  { clave: "todos", texto: "Todos", tipos: null },
  { clave: "pagos", texto: "Pagos", tipos: ["pago", "anticipo", "pago_anulado", "venta"] },
  { clave: "solicitudes", texto: "Solicitudes aceptadas", tipos: ["solicitud_aceptada"] },
  { clave: "repuestos", texto: "Repuestos vendidos o usados", tipos: ["venta", "repuesto_usado", "repuesto_devuelto"] },
];

function pintarMovimientos() {
  const todos = estado.datos.movimientos;
  const filtro = FILTROS_MOVIMIENTO.find((f) => f.clave === (estado.filtroMovimientos ?? "todos"));
  const termino = estado.busqueda.toLowerCase();
  const lista = todos.filter((m) => (!filtro.tipos || filtro.tipos.includes(m.tipo))
    && `${m.descripcion} ${m.repuesto ?? ""} ${m.usuario ?? ""} ${m.orden_id ?? ""} ${TIPOS_MOVIMIENTO[m.tipo][0]}`.toLowerCase().includes(termino));
  const de = (...tipos) => todos.filter((m) => tipos.includes(m.tipo));
  const sumar = (movs, campo) => movs.reduce((total, m) => total + (m[campo] ?? 0), 0);
  // Las devoluciones restan de lo usado
  const usados = sumar(de("repuesto_usado"), "cantidad") - sumar(de("repuesto_devuelto"), "cantidad");

  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "acento-texto", icono: "reloj", texto: "Todos", n: todos.length },
      { tono: "listo", icono: "dinero", texto: "Cobrado", n: dinero(sumar(de("pago", "anticipo", "pago_anulado", "venta"), "monto")) },
      { tono: "recibido", icono: "enviar", texto: "Solicitudes aceptadas", n: de("solicitud_aceptada").length },
      { tono: "reparacion", icono: "repuestos", texto: "Repuestos", n: usados + sumar(de("venta"), "cantidad"), detalle: `${usados} usados · ${sumar(de("venta"), "cantidad")} vendidos` },
    ].map((e, i) => ({ ...e, datos: `data-filtro="${FILTROS_MOVIMIENTO[i].clave}"`, activa: FILTROS_MOVIMIENTO[i] === filtro })), "Filtrar movimientos")}
    <section class="panel">
      <div class="barra-herramientas">
        <label class="buscador">${icono("buscar")}
          <input id="busqueda" type="search" placeholder="Buscar movimiento…" value="${esc(estado.busqueda)}" aria-label="Buscar" />
        </label>
        <span class="conteo">${lista.length} de ${todos.length}</span>
      </div>
      ${lista.length ? porAnioYMes("movimientos", lista, {
        nombres: ["movimiento", "movimientos"], total: (items) => dinero(sumar(items, "monto")), buscando: Boolean(termino),
        contenido: (items) => `<div class="tabla-contenedor"><table>
        <thead><tr><th>Fecha</th><th>Tipo</th><th class="col-descripcion">Descripción</th><th>Proyecto</th><th class="numero">Cantidad</th><th class="numero">Monto</th><th>Usuario</th><th>Factura</th></tr></thead>
        <tbody>${items.map((m) => `<tr>
          <td class="sin-saltos">${fechaHora(m.fecha)}</td>
          <td><span class="insignia ${TIPOS_MOVIMIENTO[m.tipo][1]}">${TIPOS_MOVIMIENTO[m.tipo][0]}</span></td>
          <td class="col-descripcion">${esc(m.descripcion)}</td>
          <td>${m.orden_id ? `<button type="button" class="enlace" data-ver-proyecto="${m.orden_id}">#${m.orden_id}</button>` : `<span class="texto-tenue">—</span>`}</td>
          <td class="numero">${m.cantidad ?? "—"}</td>
          <td class="numero ${m.monto < 0 ? "negativo" : ""}">${m.monto == null ? "—" : dinero(m.monto)}</td>
          <td>${esc(m.usuario || "—")}</td>
          <td>${m.pago_id ? botonPdf(`/pagos/${m.pago_id}/pdf`) : m.venta_id ? botonPdf(`/ventas/${m.venta_id}/pdf`) : `<span class="texto-tenue">—</span>`}</td></tr>`).join("")}
        </tbody></table></div>` })
        : `<div class="vacio">${icono("reloj")}<strong>${termino ? "Sin resultados" : "Sin movimientos"}</strong>${termino ? "<span>Pruebe con otra búsqueda.</span>" : ""}</div>`}
    </section>`;

  conectarBusqueda();
  $("#vista").querySelectorAll("[data-filtro]").forEach((b) =>
    b.addEventListener("click", () => { estado.filtroMovimientos = b.dataset.filtro; pintarMovimientos(); })
  );
  $("#vista").querySelectorAll("[data-ver-proyecto]").forEach((b) =>
    b.addEventListener("click", () => abrirOrden(Number(b.dataset.verProyecto)))
  );
}

// ===================== Recepción: puntuaciones =====================
/** Tarjeta de un proyecto culminado: lo que el líder dio a su equipo y los botones para calificar al líder. */
function tarjetaCulminado(o) {
  const v = porId(estado.datos.vehiculos, o.vehiculo_id);
  const lider = porId(estado.datos.mecanicos, o.mecanico_id);
  const categoria = v?.categoria ?? "estandar";
  const cobro = porId(estado.datos.cobros, o.id);
  return `
    <article class="panel tarjeta-culminado">
      <div class="arriba"><span class="placa">${esc(v?.placa ?? "—")}</span>${insigniaCategoria(categoria)} ${insigniaTransmision(v?.transmision)} ${insigniaEstado(o.estado)}<span class="numero-orden">#${o.id}</span></div>
      <strong class="vehiculo">${esc(textoVehiculo(v))}</strong>
      <span class="texto-tenue">${esc(o.diagnostico || "Sin descripción")}</span>
      <div class="lider-culminado"><span class="avatar">${esc(iniciales(lider?.nombre))}</span>
        <div class="principal"><small>Líder</small><strong>${esc(lider?.nombre ?? "—")}</strong></div>
        ${lider ? insigniaNivel(lider.creditos) : ""}</div>
      <h3 class="seccion-titulo">Resultados que dio el líder</h3>
      <div id="resultados-${o.id}"><p class="vacio-chico" style="padding-left:0">Cargando…</p></div>
      ${cobro?.saldo > 0 ? `<p class="aviso-saldo">${icono("alerta")} El cliente todavía debe ${dinero(cobro.saldo)}.</p>` : ""}
      <h3 class="seccion-titulo">Calificar al líder</h3>
      <div class="botones-calificar">${CALIFICACIONES.map((c) => {
        const puntos = puntosPor(c.clave, categoria);
        return `<button type="button" class="boton-calificar ${puntos > 0 ? "positivo" : "negativo"}" data-calificar-lider="${o.id}" data-calificacion="${esc(c.clave)}">
          <strong>${esc(c.nombre)}</strong><span>${conSigno(puntos)} créditos</span></button>`;
      }).join("")}</div>
    </article>`;
}

async function pintarResultadosLider(orden) {
  const equipo = await intentar(() => api(`/ordenes/${orden.id}/equipo`));
  const caja = $(`#resultados-${orden.id}`);
  if (!equipo || !caja) return;
  const acompanantes = equipo.filter((m) => !m.es_lider);
  caja.innerHTML = acompanantes.length
    ? `<ul class="resultados-lider">${acompanantes.map((m) => `
        <li><span class="avatar">${esc(iniciales(m.nombre))}</span>
          <span class="principal"><strong>${esc(m.nombre)}</strong><span>${m.tarea ? `Tarea: ${esc(m.tarea)}` : "Sin tarea asignada"}</span></span>
          ${m.calificacion ? insigniaCalificacion(m.calificacion) : `<span class="insignia insignia-neutra">Sin calificar</span>`}</li>`).join("")}</ul>`
    : `<p class="vacio-chico" style="padding-left:0">Trabajó solo, sin acompañantes.</p>`;
}

/** Baraja de líderes por calificar: tres cartas al frente y las demás asomadas a los lados. */
function barajaLideres(culminados) {
  return `<div class="baraja" id="baraja" role="group" aria-label="Líderes por calificar">
    <button type="button" class="flecha-baraja anterior" data-mover-baraja="-1" aria-label="Ver el líder anterior">${icono("flecha")}</button>
    <div class="cartas-baraja">${culminados.map((o, i) => `<div class="carta-baraja" data-carta="${i}" style="--orden:${i}">${tarjetaCulminado(o)}</div>`).join("")}</div>
    <button type="button" class="flecha-baraja siguiente" data-mover-baraja="1" aria-label="Ver el líder siguiente">${icono("flecha")}</button>
    <p class="cuenta-baraja" aria-live="polite"></p>
  </div>`;
}

function conectarBaraja(baraja = $("#baraja"), { clave = "cartaBaraja", alCambiar } = {}) {
  if (!baraja) return;
  const mesa = baraja.querySelector(".cartas-baraja");
  const cartas = [...baraja.querySelectorAll(".carta-baraja")];
  const [anterior, siguiente] = baraja.querySelectorAll(".flecha-baraja");
  const n = cartas.length;
  const SEPARACION = 16;
  baraja.classList.toggle("una", n === 1);
  const cuantasCaben = () => Math.min(n, mesa.clientWidth >= 1000 ? 3 : mesa.clientWidth >= 660 ? 2 : 1);

  /** Deja al frente las cartas desde «primera»: esas se califican; las demás se asoman inclinadas a su lado. */
  const mostrar = (primera) => {
    const frente = cuantasCaben();
    const desde = Math.max(0, Math.min(n - frente, primera));
    estado[clave] = desde;
    const total = mesa.clientWidth;
    const antes = desde, despues = n - frente - desde;
    // El espacio de las asomadas se reparte entre los lados que tienen cartas: nunca queda un hueco
    const asomo = n > frente ? (frente === 1 ? 32 : 144) : 0;
    const izquierda = !antes ? 0 : despues ? asomo / 2 : asomo;
    const derecha = asomo - izquierda;
    const ancho = (total - asomo - SEPARACION * (frente - 1)) / frente;
    mesa.style.setProperty("--ancho", `${ancho}px`);
    cartas.forEach((carta, i) => {
      const lugar = i - desde;
      const lado = lugar < 0 ? -1 : lugar >= frente ? 1 : 0;
      const fondo = lado < 0 ? -lugar : lado > 0 ? lugar - frente + 1 : 0;
      const parte = Math.min(fondo, 2) / Math.min(2, (lado < 0 ? antes : despues) || 1);
      const x = lado === 0 ? izquierda + lugar * (ancho + SEPARACION)
        : lado < 0 ? izquierda * (1 - parte) : total - ancho - derecha * (1 - parte);
      carta.style.setProperty("--x", `${x}px`);
      carta.style.setProperty("--lado", lado);
      carta.style.setProperty("--lejos", Math.min(fondo, 3));
      carta.classList.toggle("activa", lado === 0);
      carta.classList.toggle("oculta", fondo > 2);
      carta.firstElementChild.inert = lado !== 0;
    });
    // En cada extremo desaparece la flecha que ya no lleva a ningún lado
    const enfocada = [anterior, siguiente].find((flecha) => flecha === document.activeElement);
    anterior.hidden = !antes;
    siguiente.hidden = !despues;
    if (enfocada?.hidden) (enfocada === siguiente ? anterior : siguiente).focus();
    baraja.querySelector(".cuenta-baraja").textContent = n <= frente ? "" : frente === 1 ? `${desde + 1} de ${n}` : `${desde + 1} a ${desde + frente} de ${n}`;
    baraja.classList.toggle("sin-flechas", n <= frente);
    alCambiar?.(desde, frente);
  };
  const mover = (paso) => mostrar(estado[clave] + paso);
  baraja.addEventListener("click", (evento) => {
    const flecha = evento.target.closest("[data-mover-baraja]");
    if (flecha) return mover(Number(flecha.dataset.moverBaraja));
    // Tocar una carta asomada la trae al frente
    const carta = evento.target.closest(".carta-baraja:not(.activa)");
    if (!carta) return;
    const indice = Number(carta.dataset.carta);
    mostrar(indice < estado[clave] ? indice : indice - cuantasCaben() + 1);
  });
  baraja.addEventListener("keydown", (evento) => {
    const paso = { ArrowLeft: -1, ArrowRight: 1 }[evento.key];
    if (paso) { evento.preventDefault(); mover(paso); }
  });
  // En el celular también se pasan con el dedo
  let inicio = null;
  baraja.addEventListener("touchstart", (e) => { inicio = [e.touches[0].clientX, e.touches[0].clientY]; }, { passive: true });
  baraja.addEventListener("touchend", (e) => {
    if (!inicio) return;
    const x = e.changedTouches[0].clientX - inicio[0], y = e.changedTouches[0].clientY - inicio[1];
    inicio = null;
    if (Math.abs(x) > 50 && Math.abs(x) > Math.abs(y) * 1.5) mover(x < 0 ? 1 : -1);
  }, { passive: true });
  // La primera vez se colocan en su lugar sin deslizarse
  baraja.classList.add("quieta");
  mostrar(estado[clave] ?? 0);
  void baraja.offsetWidth;
  baraja.classList.remove("quieta");
  new ResizeObserver((_, observador) => {
    if (!mesa.isConnected) return observador.disconnect(); // la pantalla ya se volvió a pintar
    mostrar(estado[clave]);
  }).observe(mesa);
  return mostrar;
}

const TIPOS_PUNTUACION = {
  calificacion: ["Calificación", "insignia-ok"],
  ajuste: ["Ajuste", "insignia-premium"],
  reporte: ["Reporte", "insignia-peligro"],
  inicial: ["Inicial", "insignia-neutra"],
};
const FILTROS_PUNTUACION = [["todos", "Todas"], ["calificacion", "Calificaciones"], ["ajuste", "Ajustes"], ["reporte", "Reportes"]];

/** Historial general de puntuaciones: a quién, en qué proyecto, por qué y cuántos créditos. */
function historialPuntuaciones() {
  const todas = estado.datos.puntuaciones;
  const filtro = estado.filtroPuntuaciones ?? "todos";
  const termino = estado.busqueda.trim().toLowerCase();
  const lista = todas.filter((p) => (filtro === "todos" || p.tipo === filtro)
    && `${p.mecanico} ${p.motivo} ${p.placa ?? ""} ${p.vehiculo ?? ""} ${p.orden_id ? `#${p.orden_id}` : ""}`.toLowerCase().includes(termino));
  return `<section class="panel">
    <div class="barra-herramientas">
      <div class="pestanas-filtro" role="tablist" aria-label="Filtrar historial">
        ${FILTROS_PUNTUACION.map(([clave, texto]) => `<button type="button" class="pestana-filtro ${clave === filtro ? "activa" : ""}" data-filtro-puntos="${clave}">${texto}</button>`).join("")}
      </div>
      <label class="buscador">${icono("buscar")}
        <input id="busqueda" type="search" placeholder="Buscar mecánico, placa o motivo" value="${esc(estado.busqueda)}" aria-label="Buscar en el historial" /></label>
      <span class="conteo">${lista.length} de ${todas.length}</span>
    </div>
    ${lista.length ? porAnioYMes("puntuaciones", lista, {
      nombres: ["puntuación", "puntuaciones"], total: (items) => `${conSigno(items.reduce((n, p) => n + p.puntos, 0))} créditos`, buscando: Boolean(termino),
      contenido: (items) => `<div class="tabla-contenedor tabla-historial"><table>
      <thead><tr><th>Fecha</th><th>Mecánico</th><th>Proyecto</th><th>Tipo</th><th class="col-descripcion">Detalle</th><th class="numero">Créditos</th></tr></thead>
      <tbody>${items.map((p) => `<tr>
        <td class="sin-saltos">${fechaHora(p.fecha)}</td>
        <td><div class="mecanico-mini"><span class="avatar">${esc(iniciales(p.mecanico))}</span><strong class="sin-saltos">${esc(p.mecanico)}</strong></div></td>
        <td>${p.placa ? `<div class="celda-doble"><button type="button" class="enlace" data-ver-proyecto="${p.orden_id}">#${p.orden_id}</button><span class="placa">${esc(p.placa)}</span><span>${esc(p.vehiculo)}</span></div>` : `<span class="texto-tenue">—</span>`}</td>
        <td><span class="insignia ${TIPOS_PUNTUACION[p.tipo][1]}">${TIPOS_PUNTUACION[p.tipo][0]}</span></td>
        <td class="col-descripcion">${esc(p.motivo)}</td>
        <td class="numero"><strong class="${p.puntos > 0 ? "positivo" : p.puntos < 0 ? "negativo" : "texto-tenue"}">${conSigno(p.puntos)}</strong></td></tr>`).join("")}
      </tbody></table></div>` })
      : `<div class="vacio">${icono("reloj")}<strong>${termino || filtro !== "todos" ? "Sin resultados" : "Sin puntuaciones"}</strong></div>`}
  </section>`;
}

function pintarPuntuaciones() {
  const { mecanicos, ordenes } = estado.datos;
  const enHistorial = estado.pestanaPuntuaciones === "historial";
  const culminados = porCalificar();
  const ranking = mecanicos.filter((m) => m.activo).sort((a, b) => b.creditos - a.creditos);
  const entregadosDe = (m) => ordenes.filter((o) => o.estado === "entregado" && (o.mecanico_id === m.id || o.equipo.includes(m.id))).length;
  const accionesRanking = (m) => `
    <button type="button" class="boton boton-icono" data-historial="${m.id}" aria-label="Historial de créditos de ${esc(m.nombre)}" title="Historial de créditos">${icono("reloj")}</button>
    <button type="button" class="boton boton-secundario boton-chico" data-ajustar="${m.id}">${icono("estrella")} Ajustar</button>`;

  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "estrella", texto: "Líderes por calificar", n: culminados.length, datos: `data-ver-puntos="calificar"`, activa: !enHistorial },
      { tono: "recibido", icono: "reloj", texto: "Historial", n: estado.datos.puntuaciones.length, datos: `data-ver-puntos="historial"`, activa: enHistorial },
    ], "Puntuaciones")}
    <section class="seccion-culminados">
      ${enHistorial ? historialPuntuaciones() : culminados.length ? barajaLideres(culminados)
        : `<div class="panel vacio">${icono("estrella")}<strong>Nada por calificar</strong></div>`}
    </section>
    <section class="panel">
      <div class="panel-encabezado"><h2>Ranking de mecánicos</h2></div>
      <div class="podio">${ranking.slice(0, 3).map((m, i) => `
        <article class="puesto puesto-${i + 1}">
          <span class="medalla" aria-label="Puesto ${i + 1}">${i + 1}</span>
          <span class="avatar avatar-grande">${esc(iniciales(m.nombre))}</span>
          <strong>${esc(m.nombre)}</strong>${insigniaNivel(m.creditos)}
          <span class="creditos-puesto"><b class="cifra">${m.creditos}</b> créditos · ${plural(entregadosDe(m), "entregado", "entregados")}</span>
          <span class="acciones-puesto">${accionesRanking(m)}</span>
        </article>`).join("")}</div>
      ${ranking.length > 3 ? `<ol class="resto-ranking" start="4">${ranking.slice(3).map((m, i) => `
        <li><span class="lugar">${i + 4}</span><span class="avatar">${esc(iniciales(m.nombre))}</span>
          <span class="celda-doble"><strong>${esc(m.nombre)}</strong><span>${esc(m.especialidad || "Sin especialidad")} · ${plural(entregadosDe(m), "entregado", "entregados")}</span></span>
          ${insigniaNivel(m.creditos)}
          <span class="barra-ranking" style="--nivel:${m.creditos / Math.max(1, ranking[0].creditos)}"></span><strong class="creditos-fila">${m.creditos}</strong>
          <span class="acciones-puesto">${accionesRanking(m)}</span></li>`).join("")}</ol>` : ""}
    </section>`;

  const vista = $("#vista");
  if (enHistorial) conectarBusqueda();
  else {
    conectarBaraja();
    culminados.forEach(pintarResultadosLider);
  }
  vista.querySelectorAll("[data-ver-puntos]").forEach((b) => b.addEventListener("click", () => {
    estado.pestanaPuntuaciones = b.dataset.verPuntos;
    estado.busqueda = "";
    pintarPuntuaciones();
  }));
  vista.querySelectorAll("[data-filtro-puntos]").forEach((b) => b.addEventListener("click", () => {
    estado.filtroPuntuaciones = b.dataset.filtroPuntos;
    pintarPuntuaciones();
  }));
  vista.querySelectorAll("[data-ver-proyecto]").forEach((b) => b.addEventListener("click", () => abrirOrden(Number(b.dataset.verProyecto))));
  vista.querySelectorAll("[data-calificar-lider]").forEach((b) => b.addEventListener("click", async () => {
    const orden = porId(ordenes, Number(b.dataset.calificarLider));
    const lider = porId(mecanicos, orden.mecanico_id);
    const calificacion = CALIFICACIONES.find((c) => c.clave === b.dataset.calificacion);
    const categoria = porId(estado.datos.vehiculos, orden.vehiculo_id)?.categoria ?? "estandar";
    const puntos = puntosPor(calificacion.clave, categoria);
    const seguro = await confirmar({
      titulo: `¿Calificar «${calificacion.nombre}» a ${lider?.nombre ?? "el líder"}?`,
      texto: `${conSigno(puntos)} créditos para el líder en el proyecto #${orden.id}. La calificación no se podrá cambiar.`,
      boton: "Calificar", clase: "boton-primario",
    });
    if (seguro && (await intentar(() => api(`/ordenes/${orden.id}/calificar`, { metodo: "POST", datos: { calificacion: calificacion.clave } })))) {
      aviso(`Proyecto #${orden.id} calificado: ${lider?.nombre ?? "el líder"} ${conSigno(puntos)} créditos`);
      await refrescar();
    }
  }));
  vista.querySelectorAll("[data-ajustar]").forEach((b) => b.addEventListener("click", () => {
    const m = porId(mecanicos, Number(b.dataset.ajustar));
    const proyectos = ordenes.filter((o) => participa(m, o)).sort((a, c) => c.id - a.id);
    abrirFormulario({
      titulo: `Ajustar créditos de ${m.nombre}`,
      subtitulo: `Tiene ${m.creditos} créditos (${m.nivel}). Nunca bajan de 0.`,
      campos: [
        { nombre: "puntos", etiqueta: "Puntos", tipo: "number", requerido: true, min: -100, max: 100, paso: 1, ayuda: "Positivo para subir, negativo para bajar (de -100 a 100)" },
        {
          nombre: "orden_id", etiqueta: "Proyecto relacionado", tipo: "select", textoVacio: "Ninguno",
          opciones: proyectos.map((o) => ({ valor: o.id, texto: `#${o.id} · ${porId(estado.datos.vehiculos, o.vehiculo_id)?.placa ?? ""} · ${nombreEstado(o.estado)}` })),
        },
        { nombre: "motivo", etiqueta: "Motivo", requerido: true, minlength: 5, maxlength: 200, completo: true, ayuda: "El mecánico lo verá en su historial de créditos" },
      ],
      textoBoton: "Aplicar ajuste",
      enviar: async (datos) => {
        const resultado = await api(`/mecanicos/${m.id}/creditos`, { metodo: "POST", datos });
        aviso(`${m.nombre} ahora tiene ${resultado.creditos} créditos`);
      },
    });
  }));
  vista.querySelectorAll("[data-historial]").forEach((b) => b.addEventListener("click", async () => {
    const m = porId(mecanicos, Number(b.dataset.historial));
    const historial = await intentar(() => api(`/mecanicos/${m.id}/creditos`));
    if (!historial) return;
    abrirDialogo(`
      ${encabezadoDialogo(`Créditos de ${esc(m.nombre)}`, `${m.creditos} créditos · ${esc(m.nivel)}`)}
      <div class="dialogo-cuerpo">${historial.length ? historialCreditos(`creditos-${m.id}`, historial)
        : `<p class="vacio-chico">Sin movimientos.</p>`}</div>
      <div class="dialogo-pie"><button type="button" class="boton boton-secundario" data-cerrar>Cerrar</button></div>`);
  }));
}

// ===================== Gráficas por mes =====================
// Cada gráfica muestra un mes; con las flechas se pasa al mes anterior o al siguiente
const mesesGrafica = new Map();
const mesDeGrafica = (clave) => mesesGrafica.get(clave) ?? hoy().slice(0, 7);
function moverMes(periodo, pasos) {
  const [a, m] = periodo.split("-").map(Number);
  const fecha = new Date(Date.UTC(a, m - 1 + pasos, 1));
  return fecha.toISOString().slice(0, 7);
}
function selectorMesGrafica(clave) {
  const periodo = mesDeGrafica(clave);
  const actual = hoy().slice(0, 7);
  return `<div class="selector-mes" role="group" aria-label="Mes de la gráfica">
    <button type="button" class="boton boton-icono" data-mes-grafica="${clave}" data-pasos="-1" aria-label="Mes anterior">${icono("flecha")}</button>
    <span class="mes-grafica">${MESES[Number(periodo.slice(5)) - 1]} ${periodo.slice(0, 4)}</span>
    <button type="button" class="boton boton-icono siguiente" data-mes-grafica="${clave}" data-pasos="1" aria-label="Mes siguiente" ${periodo >= actual ? "disabled" : ""}>${icono("flecha")}</button>
  </div>`;
}
document.addEventListener("click", (evento) => {
  const boton = evento.target.closest("[data-mes-grafica]");
  if (!boton || boton.disabled) return;
  const clave = boton.dataset.mesGrafica;
  mesesGrafica.set(clave, moverMes(mesDeGrafica(clave), Number(boton.dataset.pasos)));
  pintarVista();
});

// ===================== Personal: resumen =====================
/**
 * Gráfica «Órdenes por estado»: una curva por estado que se levanta al entrar. La altura es la cantidad.
 * Debajo de la línea, en rojo y a la misma escala, las órdenes que pasaron su fecha límite.
 */
function graficaEstados(ordenes) {
  const ANCHO = 800, ALTO = 200, MARGEN = 12;
  const datos = ESTADOS.map((e) => {
    const suyas = ordenes.filter((o) => o.estado === e.clave);
    const vencidas = e.clave === "entregado" ? 0 : suyas.filter((o) => o.fecha_limite && diasPara(o.fecha_limite) < 0).length;
    return { ...e, n: suyas.length, vencidas };
  });
  const maximo = Math.max(1, ...datos.map((d) => d.n));
  const maximoVencidas = Math.max(0, ...datos.map((d) => d.vencidas));
  const unidad = (ALTO - MARGEN * 2) / (maximo + maximoVencidas);
  const linea = MARGEN + maximo * unidad; // altura de la línea del cero
  const centro = (i) => ANCHO / 8 + (i * ANCHO) / 4;
  // Colina suave: sale de cero, llega a su valor justo sobre el nombre del estado y vuelve a cero
  const colina = (i, valor) => {
    const c = centro(i), y = linea - valor * unidad;
    const izq = Math.max(0, c - 180), der = Math.min(ANCHO, c + 180);
    return `M${izq} ${linea}C${(izq + c) / 2} ${linea} ${(izq + c) / 2} ${y} ${c} ${y}S${(c + der) / 2} ${linea} ${der} ${linea}`;
  };
  const salto = Math.max(1, Math.ceil(maximo / 4));
  const guias = Array.from({ length: Math.floor(maximo / salto) }, (_, i) => linea - (i + 1) * salto * unidad);
  const origen = `style="transform-origin:0 ${linea}px"`;
  const total = ordenes.length || 1;
  return `<div class="grafica-estados">
    <svg viewBox="0 0 ${ANCHO} ${ALTO}" preserveAspectRatio="none" aria-hidden="true">
      <defs>${datos.map((d, i) => `<linearGradient id="relleno-estado-${i}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" style="stop-color:${d.color};stop-opacity:.55"/><stop offset="1" style="stop-color:${d.color};stop-opacity:.06"/></linearGradient>`).join("")}</defs>
      ${guias.map((y) => `<line class="guia" x1="0" x2="${ANCHO}" y1="${y}" y2="${y}"/>`).join("")}
      ${datos.map((d, i) => `<g class="colina colina-${i}" ${origen}>
        ${d.n ? `<path d="${colina(i, d.n)}Z" fill="url(#relleno-estado-${i})"/><path class="trazo" d="${colina(i, d.n)}" style="stroke:${d.color}"/>` : ""}
        ${d.vencidas ? `<path class="vencidas" d="${colina(i, -d.vencidas)}Z"/><path class="trazo trazo-vencidas" d="${colina(i, -d.vencidas)}"/>` : ""}</g>`).join("")}
      <line class="cero" x1="0" x2="${ANCHO}" y1="${linea}" y2="${linea}"/>
    </svg>
    <div class="columnas-estado">${datos.map((d, i) => {
      const atrasadas = d.vencidas ? plural(d.vencidas, "vencida", "vencidas") : "";
      const parte = `${Math.round((d.n / total) * 100)} % del total`;
      return `<a href="#/ordenes" class="columna-estado" aria-label="${d.nombre}: ${d.n}, ${parte}${atrasadas ? `, ${atrasadas}` : ""}">
        ${d.n ? `<i class="cima" style="top:${linea - d.n * unidad}px;background:${d.color}"></i>` : ""}
        <span class="detalle-estado" style="top:${linea + 8}px"><b>${plural(d.n, "orden", "órdenes")}</b> · ${parte}${atrasadas ? `<br>${atrasadas}` : ""}</span>
        <strong>${d.n}</strong><span class="nombre-estado"><span class="punto" style="background:${d.color}"></span>${d.nombre}</span>
        ${atrasadas ? `<small>${atrasadas}</small>` : ""}</a>`;
    }).join("")}</div>
  </div>`;
}

const SILUETA_AUTO = `<svg class="auto-silueta" viewBox="0 0 120 46" aria-hidden="true">
  <path class="carroceria" d="M5 35V26q0-6 7-7l16-3L42 6q3-2 7-2h25q5 0 8 3l13 10 14 3q7 2 7 8v7q0 2-3 2H8q-3 0-3-2Z"/>
  <path class="ventana" d="M37 16 46 9q1-1 3-1h11v8ZM64 8h10q3 0 5 2l8 6H64Z"/>
  <path class="faro" d="M109 23h6v4h-6z"/><path class="puerta" d="M62 20v13M67 23h6"/>
  <g class="rueda"><circle cx="29" cy="36" r="8"/><path d="M29 31v10M24 36h10"/></g>
  <g class="rueda"><circle cx="93" cy="36" r="8"/><path d="M93 31v10M88 36h10"/></g>
</svg>`;

/** Auto de una bahía: su color es el de la etapa, rojo si ya pasó la fecha límite. Al tocarlo se abre el proyecto. */
function autoBahia(o) {
  const vehiculo = porId(estado.datos.vehiculos, o.vehiculo_id);
  const vencido = estaVencido(o);
  const titulo = `${textoVehiculo(vehiculo)} · Proyecto #${o.id}${vencido ? " · Vencido" : ""}`;
  return `<button type="button" class="auto-bahia ${vencido ? "vencido" : ""}" data-orden="${o.id}" title="${esc(titulo)}" aria-label="${esc(`${vehiculo?.placa ?? ""} ${titulo}`)}">
    <span class="auto-elevado">
      ${SILUETA_AUTO}
    </span>
    <span class="placa">${esc(vehiculo?.placa ?? "—")}</span></button>`;
}

const estaVencido = (o) => o.estado !== "entregado" && !!o.fecha_limite && diasPara(o.fecha_limite) < 0;

/** Una bahía del taller: cuántos autos hay en la etapa y hasta seis de ellos, primero los más urgentes. */
function bahiaTaller(etapa, ordenes) {
  const CABEN = 6;
  const visibles = ordenes.length > CABEN ? ordenes.slice(0, CABEN - 1) : ordenes;
  return `<section class="bahia bahia-${etapa.clave.replace(" ", "-")}" style="--tono:${etapa.color}">
    <a href="#/ordenes" class="letrero-bahia"><span>${etapa.nombre}</span><strong class="cifra">${ordenes.length}</strong></a>
    <div class="piso-bahia">${visibles.map(autoBahia).join("") || `<span class="bahia-libre">Bahía libre</span>`}
      ${ordenes.length > CABEN ? `<a href="#/ordenes" class="mas-autos">+${ordenes.length - visibles.length}</a>` : ""}</div>
  </section>`;
}

function pintarResumen() {
  const { repuestos, ordenes, caja, cobros } = estado.datos;
  const activas = ordenesActivas();
  // Primero lo que vence antes; al final, lo que no tiene fecha límite
  const urgencia = (a, b) => (a.fecha_limite ?? "9999").localeCompare(b.fecha_limite ?? "9999") || a.id - b.id;
  const enEtapa = (clave) => activas.filter((o) => o.estado === clave).sort(urgencia);
  const proximas = [...activas].sort(urgencia).slice(0, 5);
  const almacen = [...repuestos].sort((a, b) => a.existencia - b.existencia).slice(0, 6);
  const conSaldo = cobros.filter((c) => c.saldo > 0);
  const ocupados = mecanicosOcupados();
  const equipo = estado.datos.mecanicos.filter((m) => m.activo)
    .sort((a, b) => ocupados.has(b.id) - ocupados.has(a.id) || b.creditos - a.creditos);
  const hora = new Date().getHours();
  const saludo = hora < 12 ? "Buenos días" : hora < 19 ? "Buenas tardes" : "Buenas noches";
  const nombre = (estado.yo.nombre || estado.yo.username).split(" ")[0];

  const pendientes = [
    ["ordenes", "reloj", "peligro", "Vencidos", activas.filter(estaVencido).length],
    ["ordenes", "check", "listo", "Por entregar", enEtapa("listo").length],
    ["cobros", "dinero", "oro", "Por cobrar", conSaldo.length, dinero(conSaldo.reduce((t, c) => t + c.saldo, 0))],
    ["bandeja", "bandeja", "recibido", "En la bandeja", pendientesBandeja()],
    ["puntuaciones", "estrella", "reparacion", "Por calificar", porCalificar().length],
    ["repuestos", "caja", "turquesa", "Poca existencia", repuestos.filter((r) => r.existencia <= POCA_EXISTENCIA).length],
  ];

  /** Cuenta regresiva de un proyecto: el número de días es lo que más se ve. */
  const filaEntrega = (o) => {
    const vehiculo = porId(estado.datos.vehiculos, o.vehiculo_id);
    const dias = o.fecha_limite ? diasPara(o.fecha_limite) : null;
    const tono = dias === null ? "entregado" : dias <= 0 ? "peligro" : dias <= 2 ? "reparacion" : "listo";
    const palabra = dias === null ? "sin fecha" : dias === 0 ? "hoy" : `${Math.abs(dias) === 1 ? "día" : "días"}${dias < 0 ? " tarde" : ""}`;
    return `<li><button type="button" class="fila-lista fila-entrega" data-orden="${o.id}" style="--tono:var(--${tono})">
      <span class="cuenta-dias"><strong>${dias === null ? "—" : dias === 0 ? icono("alerta") : Math.abs(dias)}</strong><small>${palabra}</small></span>
      <span class="principal"><strong>${esc(textoVehiculo(vehiculo))}</strong><span>${esc(o.diagnostico || "Sin diagnóstico")}</span></span>
      ${insigniaEstado(o.estado)}</button></li>`;
  };

  $("#vista").innerHTML = `
    <section class="panel patio">
      <header class="patio-encabezado">
        <h2>${saludo}, ${esc(nombre)}</h2>
        <a href="#/caja" class="cobrado-hoy">${icono("registradora")}<span>Cobrado hoy</span><strong class="cifra">${dinero(caja.total)}</strong></a>
      </header>
      <div class="bahias">${ESTADOS.slice(0, 3).map((e) => bahiaTaller(e, enEtapa(e.clave))).join("")}</div>
    </section>

    <div class="rejilla-resumen dos">
      <section class="panel">
        <div class="panel-encabezado"><h2>Para atender</h2></div>
        <div class="pendientes">${pendientes.map(([ruta, dibujo, tono, texto, n, detalle]) => `
          <a href="#/${ruta}" class="pendiente ${n ? "" : "al-dia"}" style="--tono:var(--${tono})">
            ${icono(n ? dibujo : "check")}<strong class="cifra">${n}</strong><span>${texto}${n && detalle ? `<small>${detalle}</small>` : ""}</span></a>`).join("")}</div>
      </section>

      <section class="panel">
        <div class="panel-encabezado"><h2>Próximas entregas</h2><a href="#/ordenes" class="conteo">Ver tablero</a></div>
        ${proximas.length ? `<ul class="lista">${proximas.map(filaEntrega).join("")}</ul>` : `<p class="vacio-chico centrado">${icono("check")} No hay vehículos en el taller.</p>`}
      </section>
    </div>

    <div class="rejilla-resumen tres">
      <section class="panel">
        <div class="panel-encabezado"><h2>Proyectos por estado</h2>${selectorMesGrafica("estados")}</div>
        <div class="panel-cuerpo">${graficaEstados(ordenes.filter((o) => o.fecha_ingreso.startsWith(mesDeGrafica("estados"))))}</div>
      </section>

      <section class="panel">
        <div class="panel-encabezado"><h2>Mecánicos</h2><a href="#/mecanicos" class="conteo">${equipo.filter((m) => !ocupados.has(m.id)).length} libres de ${equipo.length}</a></div>
        <ul class="lista">${equipo.slice(0, 6).map((m) => {
          const orden = porId(ordenes, ocupados.get(m.id));
          const placa = orden && porId(estado.datos.vehiculos, orden.vehiculo_id)?.placa;
          return `<li><div class="fila-lista"><span class="avatar ${orden ? "ocupado" : "libre"}">${esc(iniciales(m.nombre))}</span>
            <span class="principal"><strong>${esc(m.nombre)}</strong><span>${esc(m.nivel)}</span></span>
            ${orden ? `<button type="button" class="placa placa-boton" data-orden="${orden.id}" title="Abrir el proyecto #${orden.id}">${esc(placa ?? `#${orden.id}`)}</button>` : `<span class="insignia insignia-ok">Libre</span>`}</div></li>`;
        }).join("") || `<li class="vacio-chico">No hay mecánicos activos.</li>`}</ul>
      </section>

      <section class="panel">
        <div class="panel-encabezado"><h2>Almacén</h2><a href="#/repuestos" class="conteo">Ver repuestos</a></div>
        ${almacen.length ? `<ul class="niveles">${almacen.map((r) => {
          return `<li style="--tono:var(--${tonoExistencia(r.existencia)});--nivel:${Math.min(1, r.existencia / (POCA_EXISTENCIA * 4))}"><span>${esc(r.nombre)}</span><strong>${r.existencia || "Agotado"}</strong><i></i></li>`;
        }).join("")}</ul>` : `<p class="vacio-chico centrado">No hay repuestos registrados.</p>`}
      </section>
    </div>`;

  conectarTarjetasOrden();
}

// ===================== Área del mecánico: trabajos =====================
const GRUPOS_TRABAJO = [
  { estado: "en reparacion", titulo: "En reparación", vacio: "No tiene vehículos en reparación." },
  { estado: "recibido", titulo: "Por empezar", vacio: "No tiene trabajos nuevos." },
  { estado: "listo", titulo: "Listos, esperando entrega", vacio: "Ninguno espera entrega." },
  { estado: "entregado", titulo: "Entregados", vacio: "Todavía no ha entregado trabajos." },
];

function tarjetaTrabajo(t) {
  const categoria = insigniasAuto(t);
  return `
    <button type="button" class="tarjeta-orden" data-trabajo="${t.id}">
      <div class="arriba"><span class="placa">${esc(t.placa)}</span>${categoria}<span class="numero-orden">#${t.id}</span></div>
      <div class="vehiculo">${esc(t.marca)} ${esc(t.modelo)} ${t.anio}</div>
      <div class="diagnostico">${esc(t.diagnostico || "Sin diagnóstico")}</div>
      ${t.estado !== "entregado" ? `<div class="limite-tarjeta">${insigniaLimite(t.fecha_limite, t.estado)}</div>` : ""}
      <div class="abajo">${t.soy_lider
        ? `<span class="insignia insignia-lujo">${icono("estrella")}Líder</span>`
        : `<span>Equipo de ${esc(t.lider)}</span>`}
        ${t.calificacion ? insigniaCalificacion(t.calificacion) : `<span>${fecha(t.fecha_ingreso)}</span>`}</div>
    </button>`;
}

function pintarTrabajos() {
  const { trabajos, perfil } = estado.datos;
  const cuantos = (clave) => trabajos.filter((t) => t.estado === clave).length;

  // Lo más importante arriba: el trabajo que tiene ahora, con lo que sigue por hacer
  const actual = trabajos.find((t) => t.estado === "en reparacion") ?? trabajos.find((t) => t.estado === "recibido");
  const siguientePaso = !actual ? "" : actual.estado === "recibido"
    ? (actual.soy_lider ? "Siguiente paso: empiece la reparación" : `Espere a que ${actual.lider} empiece la reparación`)
    : (actual.soy_lider ? "Siguiente paso: califique a su equipo y márquelo como listo" : "Siguiente paso: haga su tarea y avise si surge algo");
  $("#vista").innerHTML = `
    ${actual ? `<section class="panel trabajo-actual">
      <div class="trabajo-actual-texto">
        <span class="area-vista">Su trabajo de ahora</span>
        <h2><span class="placa">${esc(actual.placa)}</span> ${esc(actual.marca)} ${esc(actual.modelo)} ${actual.anio}</h2>
        <p>${esc(actual.diagnostico || "Sin diagnóstico")}</p>
        <div class="fila-insignias">${insigniaEstado(actual.estado)} ${insigniaCategoria(actual.categoria)} ${insigniaTransmision(actual.transmision)} ${insigniaLimite(actual.fecha_limite, actual.estado)}
          ${actual.soy_lider ? `<span class="insignia insignia-lujo">${icono("estrella")}Usted es el líder</span>` : ""}</div>
        <strong class="siguiente-paso">${icono("flecha")} ${esc(siguientePaso)}</strong>
      </div>
      <span class="auto-trabajo" style="--tono:${ESTADOS.find((e) => e.clave === actual.estado).color}">${SILUETA_AUTO}</span>
      <button type="button" class="boton boton-primario boton-grande" data-trabajo="${actual.id}">${icono("ordenes")} Abrir el trabajo</button>
    </section>` : `<section class="panel trabajo-actual vacio-actual">${icono("check")}<div><strong>No tiene un trabajo activo</strong></div></section>`}
    ${estaciones([
      { tono: "reparacion", icono: "mecanicos", texto: "En reparación", n: cuantos("en reparacion"), datos: `data-ir-grupo="en reparacion"` },
      { tono: "recibido", icono: "ordenes", texto: "Por empezar", n: cuantos("recibido"), datos: `data-ir-grupo="recibido"` },
      { tono: "listo", icono: "check", texto: "Listos", n: cuantos("listo"), datos: `data-ir-grupo="listo"` },
      { tono: "oro", icono: "estrella", texto: "Créditos", n: perfil.creditos, detalle: esc(nivelDe(perfil.creditos).nombre), href: "#/perfil" },
    ], "Mis trabajos")}
    ${GRUPOS_TRABAJO.map((g) => {
      const grupo = trabajos.filter((t) => t.estado === g.estado);
      const rejilla = (items) => `<div class="rejilla-trabajos">${items.map(tarjetaTrabajo).join("")}</div>`;
      return `
      <section class="grupo-trabajos" data-grupo-trabajos="${g.estado}">
        <h2><span>${esc(g.titulo)}</span> <span class="conteo">${grupo.length}</span></h2>
        ${!grupo.length ? `<p class="vacio-chico">${esc(g.vacio)}</p>`
          : g.estado === "entregado" ? `<div class="panel">${porAnioYMes("trabajos", grupo, { fechaDe: (t) => t.fecha_ingreso, nombres: ["trabajo", "trabajos"], contenido: rejilla })}</div>` : conMas(`trabajos|${g.estado}`, grupo, ["trabajo", "trabajos"], rejilla)}
      </section>`;
    }).join("")}`;

  $("#vista").querySelectorAll("[data-ir-grupo]").forEach((b) => b.addEventListener("click", () =>
    $(`[data-grupo-trabajos="${b.dataset.irGrupo}"]`).scrollIntoView({ behavior: "smooth", block: "center" })));
  $("#vista").querySelectorAll("[data-trabajo]").forEach((elemento) =>
    elemento.addEventListener("click", () => abrirTrabajo(Number(elemento.dataset.trabajo)))
  );
}

const ESTADO_PETICION = { pendiente: ["Pendiente", "insignia-baja"], enviada: ["Enviada", "insignia-ok"], rechazada: ["Rechazada", "insignia-peligro"] };

/** Material pedido al almacén para este trabajo, y el formulario para pedir más. */
function seccionMaterial(t) {
  const activo = ESTADOS_EDITABLES.includes(t.estado);
  const lista = t.peticiones.length
    ? `<ul class="lista-peticiones">${t.peticiones.map((p) => `
        <li><span class="principal"><strong>${esc(p.repuesto)} × ${p.cantidad}</strong>
          <span>${esc(p.mecanico)} · ${fechaHora(p.fecha)}${p.respuesta ? ` · «${esc(p.respuesta)}»` : ""}</span></span>
          ${p.estado === "enviada" && p.recibida_en ? `<span class="insignia insignia-ok">${icono("check")}Recibido</span>`
            : p.estado === "enviada" && p.mecanico_id === estado.yo.mecanico_id ? botonRecibido(p.id, t.id)
            : `<span class="insignia ${ESTADO_PETICION[p.estado][1]}">${ESTADO_PETICION[p.estado][0]}</span>`}</li>`).join("")}</ul>`
    : `<p class="vacio-chico" style="padding-left:0">No se ha pedido material para este trabajo.</p>`;
  const formulario = activo ? `
    <form id="formulario-material" class="pedir-material" novalidate>
      <div class="campo"><label for="material-repuesto">Repuesto</label>
        <select id="material-repuesto" required><option value="">Seleccione…</option>
          ${estado.datos.almacen.map((r) => `<option value="${r.id}">${esc(r.nombre)} · quedan ${r.existencia}</option>`).join("")}</select></div>
      <div class="campo"><label for="material-cantidad">Cantidad</label><input id="material-cantidad" type="number" min="1" max="50" value="1" required /></div>
      <div class="campo completo"><label for="material-motivo">Para qué (opcional)</label><input id="material-motivo" maxlength="200" placeholder="Ejemplo: el empaque viejo se rompió" /></div>
      <p class="mensaje-error completo" id="error-material" aria-live="polite"></p>
      <button type="submit" class="boton boton-secundario">${icono("enviar")} Pedir al almacén</button>
    </form>` : "";
  return `<h3 class="seccion-titulo">Material pedido <span class="conteo">${t.peticiones.length}</span></h3>${lista}${formulario}`;
}

/** Sección «Equipo» del trabajo. El líder, mientras dura el trabajo, asigna tareas, califica y reporta. */
function seccionEquipo(t) {
  const dirige = t.puedo_dirigir;
  const miembros = t.equipo.filter((m) => !m.es_lider);
  let nota = "";
  if (dirige) {
    nota = `<p class="nota-lider">${icono("estrella")}<span>Usted es el <strong>líder de este trabajo</strong></span></p>`;
  } else if (t.soy_lider) {
    nota = `<p class="nota-neutra">${icono("check")}<span>Usted lideró este trabajo</span></p>`;
  } else if (ESTADOS_EDITABLES.includes(t.estado)) {
    nota = `<p class="nota-neutra">${icono("perfil")}<span>Líder: <strong>${esc(t.lider)}</strong></span></p>`;
  }

  const filas = t.equipo.map((m) => {
    const estadoMiembro = m.es_lider
      ? `<span class="insignia insignia-lujo">${icono("estrella")}Líder</span>`
      : m.calificacion ? insigniaCalificacion(m.calificacion) : `<span class="insignia insignia-neutra">Sin calificar</span>`;
    const cabecera = `<div class="miembro-cabecera"><span class="avatar">${esc(iniciales(m.nombre))}</span>
      <div class="principal"><strong>${esc(m.nombre)}</strong><span>${esc(m.especialidad || "Sin especialidad")} · ${esc(m.nivel)}</span></div>
      ${estadoMiembro}</div>`;
    if (m.es_lider) return `<li class="miembro">${cabecera}</li>`;
    if (!dirige) return `<li class="miembro">${cabecera}<p class="tarea">${m.tarea ? `Tarea: ${esc(m.tarea)}` : "Sin tarea asignada"}</p></li>`;
    return `<li class="miembro">${cabecera}
      <form class="form-miembro" data-miembro="${m.mecanico_id}">
        <input name="tarea" maxlength="200" placeholder="Tarea que le asigna" value="${esc(m.tarea)}" aria-label="Tarea de ${esc(m.nombre)}" />
        <select name="calificacion" aria-label="Calificación de ${esc(m.nombre)}">
          <option value="">Sin calificar</option>
          ${CALIFICACIONES.map((c) => `<option value="${esc(c.clave)}" ${c.clave === m.calificacion ? "selected" : ""}>${esc(c.nombre)}</option>`).join("")}
        </select>
        <button type="submit" class="boton boton-secundario">Guardar</button>
      </form></li>`;
  }).join("");

  let reportes = "";
  if (t.soy_lider) {
    reportes = `
      <h3 class="seccion-titulo">Reportes del equipo <span class="conteo">${t.reportes_equipo.length}</span></h3>
      ${t.reportes_equipo.length
        ? `<ul class="lista-reportes-equipo">${t.reportes_equipo.map((r) => `
            <li><strong>${esc(r.sobre_mecanico)} · ${esc(r.titulo)}</strong><p>${esc(r.descripcion)}</p>
              <span class="texto-tenue">${fechaHora(r.fecha)}</span></li>`).join("")}</ul>`
        : `<p class="vacio-chico" style="padding-left:0">No ha reportado a ningún miembro.</p>`}
      ${dirige && miembros.length ? `
      <form id="formulario-reporte-equipo" class="reporte-equipo" novalidate>
        <div class="rejilla-campos">
          <div class="campo"><label for="reporte-miembro">Miembro</label>
            <select id="reporte-miembro" required><option value="">Seleccione…</option>
              ${miembros.map((m) => `<option value="${m.mecanico_id}">${esc(m.nombre)}</option>`).join("")}</select></div>
          <div class="campo"><label for="reporte-titulo">Título</label><input id="reporte-titulo" required minlength="3" maxlength="100" /></div>
          <div class="campo completo"><label for="reporte-descripcion">¿Qué pasó?</label>
            <textarea id="reporte-descripcion" required minlength="5" maxlength="1000"></textarea></div>
        </div>
        <p class="mensaje-error" id="error-reporte-equipo" aria-live="polite"></p>
        <button type="submit" class="boton boton-secundario">${icono("reporte")} Reportar a recepción</button>
      </form>` : ""}`;
  }

  return `${nota}
    <h3 class="seccion-titulo">Equipo <span class="conteo">${t.equipo.length}</span></h3>
    <ul class="lista-equipo">${filas}</ul>
    ${reportes}`;
}

async function abrirTrabajo(id) {
  const trabajo = await intentar(() => api(`/mecanico/trabajos/${id}`));
  if (!trabajo) return;
  const posicion = ESTADOS.findIndex((e) => e.clave === trabajo.estado);
  const activo = ESTADOS_EDITABLES.includes(trabajo.estado);

  let final = "";
  if (trabajo.estado === "listo") {
    final = `<p class="nota-info">${icono("check")} Listo · esperando entrega al cliente</p>`;
  } else if (trabajo.estado === "entregado") {
    final = `<div class="resultado-trabajo">
      <div><small>Calificación de recepción</small>${trabajo.calificacion ? insigniaCalificacion(trabajo.calificacion) : "—"}</div>
      <div><small>Créditos por este trabajo</small><strong class="${trabajo.creditos > 0 ? "positivo" : trabajo.creditos < 0 ? "negativo" : ""}">${trabajo.creditos == null ? "—" : conSigno(trabajo.creditos)}</strong></div>
    </div>`;
  }

  abrirDialogo(`
    ${encabezadoDialogo(
      `Proyecto #${trabajo.id} <span class="placa">${esc(trabajo.placa)}</span>`,
      `Ingresó el ${fecha(trabajo.fecha_ingreso)} · ${insigniaEstado(trabajo.estado)}`
    )}
    <div class="dialogo-cuerpo">
      <div class="pasos">${ESTADOS.map((e, i) =>
        `<span class="paso ${i < posicion ? "hecho" : ""} ${i === posicion ? "actual" : ""}">${e.nombre}</span>`).join("")}
      </div>
      <h3 class="seccion-titulo">Descripción del proyecto</h3>
      <div class="datos-orden">
        <div class="dato"><small>Vehículo</small><strong>${esc(trabajo.marca)} ${esc(trabajo.modelo)} ${trabajo.anio}</strong>
          <span class="mono">${esc(trabajo.placa)}</span> ${insigniaCategoria(trabajo.categoria)} ${insigniaTransmision(trabajo.transmision)}</div>
        <div class="dato"><small>Cliente</small><strong>${esc(trabajo.cliente)}</strong><span>Líder: ${esc(trabajo.lider)}</span></div>
        <div class="dato completo"><small>Fecha límite de entrega</small><strong>${trabajo.fecha_limite ? fecha(trabajo.fecha_limite) : "El cliente no especificó"}</strong>${trabajo.fecha_limite ? insigniaLimite(trabajo.fecha_limite, trabajo.estado) : ""}</div>
        <div class="dato completo"><small>Lo que tiene el auto</small><strong>${esc(trabajo.diagnostico || "Sin descripción")}</strong></div>
        ${trabajo.indicaciones ? `<div class="dato completo dato-indicaciones"><small>Indicaciones del cliente</small><strong>${esc(trabajo.indicaciones)}</strong></div>` : ""}
      </div>

      ${listaNovedades(trabajo.novedades)}

      <h3 class="seccion-titulo">Repuestos asignados <span class="conteo">${trabajo.repuestos.length}</span></h3>
      ${trabajo.repuestos.length
        ? `<ul class="lista-repuestos">${trabajo.repuestos.map((r) => `<li><span>${esc(r.repuesto)}</span><strong>× ${r.cantidad}</strong></li>`).join("")}</ul>`
        : `<p class="vacio-chico" style="padding-left:0">Recepción todavía no asignó repuestos.</p>`}

      ${seccionMaterial(trabajo)}

      ${seccionEquipo(trabajo)}

      ${activo ? `
      <div class="campo mensaje-recepcion">
        <label for="mensaje-recepcion">Mensaje para recepción</label>
        <textarea id="mensaje-recepcion" maxlength="300" placeholder="Ejemplo: falta la bomba de agua, llega mañana"></textarea>
      </div>` : final}
    </div>
    <div class="dialogo-pie">
      ${activo ? `<button type="button" class="boton boton-secundario separar" id="enviar-aviso">${icono("enviar")} Enviar aviso</button>` : `<button type="button" class="boton boton-secundario" data-cerrar>Cerrar</button>`}
      ${trabajo.soy_lider && trabajo.estado === "recibido" ? `<button type="button" class="boton boton-primario" id="empezar-trabajo">${icono("mecanicos")} Empezar reparación</button>` : ""}
      ${trabajo.soy_lider && trabajo.estado === "en reparacion" ? `<button type="button" class="boton boton-primario" id="marcar-listo">${icono("check")} Marcar como listo</button>` : ""}
    </div>`, (raiz) => {
    const mensaje = () => $("#mensaje-recepcion", raiz)?.value.trim() ?? "";
    $("#empezar-trabajo", raiz)?.addEventListener("click", async () => {
      if (await intentar(() => api(`/mecanico/trabajos/${id}/empezar`, { metodo: "POST" }))) {
        aviso(`Proyecto #${id}: en reparación`);
        await refrescar();
        abrirTrabajo(id);
      }
    });
    $("#marcar-listo", raiz)?.addEventListener("click", async () => {
      const nota = mensaje();
      if (await intentar(() => api(`/mecanico/trabajos/${id}/listo`, { metodo: "POST", datos: { nota: nota || null } }))) {
        aviso("Trabajo listo: recepción fue notificada");
        await refrescar();
        abrirTrabajo(id);
      }
    });
    $("#enviar-aviso", raiz)?.addEventListener("click", async () => {
      const texto = mensaje();
      if (texto.length < 3) {
        aviso("Escriba el mensaje para recepción", "error");
        $("#mensaje-recepcion", raiz).focus();
        return;
      }
      if (await intentar(() => api(`/mecanico/trabajos/${id}/aviso`, { metodo: "POST", datos: { mensaje: texto } }))) {
        aviso("Aviso enviado a recepción");
        $("#mensaje-recepcion", raiz).value = "";
      }
    });

    $("#formulario-material", raiz)?.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const formulario = evento.currentTarget;
      const error = $("#error-material", raiz);
      error.textContent = "";
      if (!formularioValido(formulario, error)) return;
      const datos = {
        repuesto_id: Number($("#material-repuesto", raiz).value),
        cantidad: Number($("#material-cantidad", raiz).value),
        motivo: $("#material-motivo", raiz).value.trim() || null,
      };
      if (await intentar(() => api(`/mecanico/trabajos/${id}/peticiones`, { metodo: "POST", datos }))) {
        aviso("Petición enviada a recepción");
        abrirTrabajo(id);
      }
    });

    // Solo aparecen para el líder mientras dura el trabajo
    raiz.querySelectorAll(".form-miembro").forEach((formulario) =>
      formulario.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        const datos = {
          tarea: formulario.elements.tarea.value.trim() || null,
          calificacion: formulario.elements.calificacion.value || null,
        };
        const ruta = `/mecanico/trabajos/${id}/equipo/${formulario.dataset.miembro}`;
        if (await intentar(() => api(ruta, { metodo: "PUT", datos }))) {
          aviso("Equipo actualizado");
          abrirTrabajo(id);
        }
      })
    );
    $("#formulario-reporte-equipo", raiz)?.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const formulario = evento.currentTarget;
      const error = $("#error-reporte-equipo", raiz);
      error.textContent = "";
      if (!formularioValido(formulario, error)) return;
      const datos = {
        sobre_mecanico_id: Number($("#reporte-miembro", raiz).value),
        titulo: $("#reporte-titulo", raiz).value.trim(),
        descripcion: $("#reporte-descripcion", raiz).value.trim(),
      };
      if (await intentar(() => api(`/mecanico/trabajos/${id}/reportes-equipo`, { metodo: "POST", datos }))) {
        aviso("Reporte enviado a recepción");
        abrirTrabajo(id);
      }
    });
  });
}

// ===================== Área del mecánico: bandeja =====================
const trabajosActivos = () => estado.datos.trabajos.filter((t) => ESTADOS_EDITABLES.includes(t.estado));

function pintarBandejaMecanico() {
  const { mensajes } = estado.datos;
  const nuevos = mensajes.filter((m) => m.direccion === "a_mecanico" && !m.leido);
  const puedeEscribir = trabajosActivos().length > 0;
  const filtro = estado.filtroHistorial ?? "todos";
  // Historial: toda la conversación con recepción, de la más vieja (arriba) a la más nueva (abajo)
  const historial = [...mensajes].sort((a, b) => a.id - b.id)
    .filter((m) => filtro === "todos" || (filtro === "recibidos") === (m.direccion === "a_mecanico"));
  const botonProyecto = (m) => (m.orden_id && porId(estado.datos.trabajos, m.orden_id)
    ? `<button type="button" class="boton boton-icono" data-abrir-trabajo="${m.orden_id}" aria-label="Ver proyecto" title="Ver proyecto">${icono("ordenes")}</button>` : "");

  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "acento-texto", icono: "correo", texto: "Mensajes nuevos", n: nuevos.length },
      { tono: "reparacion", icono: "repuestos", texto: "Material por recibir", n: mensajes.filter((m) => m.peticion_id && !m.recibida_en).length },
      { tono: "recibido", icono: "bandeja", texto: "En el historial", n: mensajes.length },
    ], "Bandeja")}
    <section class="panel">
      <div class="panel-encabezado"><h2>Mensajes nuevos <span class="conteo">${nuevos.length}</span></h2>
        <div class="acciones-encabezado">
          ${nuevos.length ? `<button type="button" class="boton boton-secundario boton-chico" id="leer-mensajes">Marcar todo como leído</button>` : ""}
          <button type="button" class="boton boton-primario boton-chico" id="escribir-recepcion" ${puedeEscribir ? "" : "disabled"}
            title="${puedeEscribir ? "Pida material, herramientas o avise algo" : "Solo con un proyecto activo"}">${icono("enviar")} Escribir a recepción</button>
        </div></div>
      ${nuevos.length ? conMas("bandeja-mecanico", nuevos, ["mensaje", "mensajes"], (lista) => `<ul class="lista">${lista.map((m) => `
        <li class="no-leida"><div class="fila-lista fila-mensaje">
          <span class="avatar">${icono("bandeja")}</span>
          <span class="principal"><strong>${esc(m.asunto)}</strong>
            <span>De ${esc(m.remitente)} · ${fechaHora(m.fecha)}${m.orden_id ? ` · proyecto #${m.orden_id}` : ""}</span>
            <span class="texto-mensaje">${esc(m.texto)}</span></span>
          <span class="acciones-mensaje">
            ${botonProyecto(m)}
            ${m.peticion_id && !m.recibida_en ? botonRecibido(m.peticion_id)
              : `<button type="button" class="boton boton-icono" data-leido="${m.id}" aria-label="Marcar como leído (pasa al historial)" title="Marcar como leído (pasa al historial)">${icono("check")}</button>`}
          </span></div></li>`).join("")}</ul>`)
        : `<p class="vacio-chico">No tiene mensajes nuevos.</p>`}
    </section>
    <section class="panel">
      <div class="panel-encabezado"><h2>Historial con recepción</h2><span class="conteo">${mensajes.length} en total</span></div>
      <div class="barra-herramientas">${pestanasHistorial(filtro)}</div>
      ${historial.length ? porAnioYMes("mis-mensajes", historial, { mas: false, nombres: ["mensaje", "mensajes"], pendiente: (m) => m.peticion_id ? !m.recibida_en : m.direccion !== "a_recepcion" && !m.leido, contenido: (items) => `<ul class="hilo hilo-alto">${items.map((m) => {
        const propio = m.direccion === "a_recepcion";
        return burbujaMensaje(m, {
          propio,
          quien: propio ? "Usted → Recepción" : m.remitente,
          nota: propio ? (m.leido ? "Leído por recepción" : "Enviado")
            : m.peticion_id ? (m.recibida_en ? `Recibido ${fechaHora(m.recibida_en)}` : "Por recibir") : m.leido ? "" : "Nuevo",
          nuevo: !propio && !m.leido,
          extra: m.peticion_id && !m.recibida_en ? botonRecibido(m.peticion_id) : "",
        });
      }).join("")}</ul>` })
        : `<div class="vacio">${icono("bandeja")}<strong>${filtro === "todos" ? "Sin mensajes" : "Nada en este filtro"}</strong></div>`}
    </section>`;

  $("#vista").querySelectorAll("[data-leido]").forEach((b) => b.addEventListener("click", async () => {
    if (await intentar(() => api(`/mecanico/mensajes/${b.dataset.leido}/leido`, { metodo: "POST" }))) await refrescar();
  }));
  $("#vista").querySelectorAll("[data-abrir-trabajo]").forEach((b) =>
    b.addEventListener("click", () => abrirTrabajo(Number(b.dataset.abrirTrabajo)))
  );
  $("#vista").querySelectorAll("[data-historial]").forEach((b) =>
    b.addEventListener("click", () => { estado.filtroHistorial = b.dataset.historial; pintarBandejaMecanico(); })
  );
  $("#leer-mensajes")?.addEventListener("click", async () => {
    if (await intentar(() => api("/mecanico/mensajes/leer-todos", { metodo: "POST" }))) await refrescar();
  });
  $("#escribir-recepcion")?.addEventListener("click", () => escribirARecepcion());
  bajarHilos($("#vista"));
}

/** El mecánico con un proyecto activo le escribe a recepción (pedir cosas, avisar algo). */
function escribirARecepcion() {
  const activos = trabajosActivos();
  abrirFormulario({
    titulo: "Escribir a recepción",
    subtitulo: "",
    campos: [
      {
        nombre: "orden_id", etiqueta: "Proyecto", tipo: "select", completo: true, textoVacio: activos.length > 1 ? "Ninguno en especial" : "",
        opciones: activos.map((t) => ({ valor: t.id, texto: `#${t.id} · ${t.placa} ${t.marca} ${t.modelo} (${claseYGama(t)})` })),
        porDefecto: activos.length === 1 ? activos[0].id : undefined,
      },
      { nombre: "asunto", etiqueta: "Asunto", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "texto", etiqueta: "Mensaje", tipo: "textarea", requerido: true, minlength: 3, maxlength: 1000, completo: true },
    ],
    textoBoton: "Enviar a recepción",
    enviar: async (datos) => {
      await api("/mecanico/mensajes", { metodo: "POST", datos });
      aviso("Mensaje enviado a recepción");
    },
  });
}

// ===================== Área del mecánico: reportes =====================
function camposReporte() {
  const activos = estado.datos.trabajos.filter((t) => t.estado !== "entregado");
  return [
    {
      nombre: "tipo", etiqueta: "Tipo de reporte", tipo: "select", numerico: false, requerido: true,
      opciones: Object.entries(TIPOS_REPORTE).map(([valor, texto]) => ({ valor, texto })),
    },
    {
      nombre: "orden_id", etiqueta: "Proyecto relacionado", tipo: "select", textoVacio: "Ninguno",
      opciones: activos.map((t) => ({ valor: t.id, texto: `#${t.id} · ${t.placa} ${t.marca} ${t.modelo} (${claseYGama(t)})` })),
    },
    { nombre: "titulo", etiqueta: "Título", requerido: true, minlength: 3, maxlength: 100, completo: true },
    { nombre: "descripcion", etiqueta: "¿Qué pasó?", tipo: "textarea", requerido: true, minlength: 5, maxlength: 1000, completo: true },
  ];
}

function pintarReportes() {
  const { reportes } = estado.datos;
  const campos = camposReporte();
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "reporte", texto: "Abiertos", n: reportes.filter((r) => r.estado === "abierto").length },
      { tono: "listo", icono: "check", texto: "Resueltos", n: reportes.filter((r) => r.estado === "resuelto").length },
    ], "Mis reportes")}
    <div class="rejilla-dos">
      <section class="panel">
        <div class="panel-encabezado"><h2>Nuevo reporte</h2></div>
        <form id="formulario-reporte" class="panel-cuerpo" novalidate>
          <div class="rejilla-campos">${campos.map((c) => campoHTML(c, c.porDefecto)).join("")}</div>
          <p class="mensaje-error" id="error-reporte" aria-live="polite"></p>
          <button type="submit" class="boton boton-primario">${icono("enviar")} Enviar a recepción</button>
        </form>
      </section>
      <section class="panel">
        <div class="panel-encabezado"><h2>Mis reportes</h2><span class="conteo">${reportes.length}</span></div>
        ${reportes.length ? porAnioYMes("mis-reportes", reportes, { nombres: ["reporte", "reportes"], contenido: (items) => `<ul class="lista">${items.map((r) => `
          <li class="reporte">
            <div class="reporte-arriba">
              <span class="insignia insignia-neutra">${esc(TIPOS_REPORTE[r.tipo])}</span>
              <span class="insignia ${r.estado === "resuelto" ? "insignia-ok" : "insignia-baja"}">${r.estado === "resuelto" ? "Resuelto" : "Abierto"}</span>
            </div>
            <strong>${esc(r.titulo)}</strong>
            <p>${esc(r.descripcion)}</p>
            <div class="pie-reporte"><span class="texto-tenue">${fechaHora(r.fecha)}${r.orden_id ? ` · Proyecto #${r.orden_id}` : ""}</span>
              ${r.tiene_pdf ? botonPdf(`/mecanico/reportes/${r.id}/pdf`) : ""}</div>
          </li>`).join("")}</ul>` })
          : `<div class="vacio">${icono("reporte")}<strong>Sin reportes</strong></div>`}
      </section>
    </div>`;

  const formulario = $("#formulario-reporte");
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const error = $("#error-reporte");
    error.textContent = "";
    if (!formularioValido(formulario, error)) return;
    const boton = formulario.querySelector("[type=submit]");
    boton.disabled = true;
    try {
      await api("/mecanico/reportes", { metodo: "POST", datos: leerFormulario(formulario, campos) });
      aviso("Reporte enviado a recepción. Se guardó una copia en PDF.");
      await refrescar();
    } catch (e) {
      if (!(e instanceof ErrorSilencioso)) error.textContent = e.message;
    } finally {
      boton.disabled = false;
    }
  });
}

// ===================== Área del mecánico: perfil =====================
function pintarPerfil() {
  const p = estado.datos.perfil;
  const nivel = p.nivel;
  const progreso = nivel.siguiente
    ? Math.min(100, ((p.creditos - nivel.minimo) / (nivel.siguiente.minimo - nivel.minimo)) * 100)
    : 100;
  // «Mis números» es del mes elegido: los trabajos que entraron ese mes
  const delMes = estado.datos.trabajos.filter((t) => String(t.fecha_ingreso).startsWith(mesDeGrafica("mis-numeros")));
  const calificacionesMes = Object.fromEntries(CALIFICACIONES.map((c) => [c.clave, delMes.filter((t) => t.calificacion === c.clave).length]));
  const totalCalificados = Object.values(calificacionesMes).reduce((a, b) => a + b, 0);

  $("#vista").innerHTML = `
    <section class="panel perfil-cabecera">
      <span class="avatar avatar-grande">${esc(iniciales(p.nombre))}</span>
      <div class="principal">
        <h2>${esc(p.nombre)}</h2>
        <span class="texto-tenue">${esc(p.especialidad || "Sin especialidad")} · usuario <span class="mono">${esc(p.usuario)}</span></span>
      </div>
      ${insigniaNivel(p.creditos)}${p.solo_ayudante ? `<span class="insignia insignia-ayudante">${icono("perfil")}Solo ayudante</span>` : ""}
    </section>

    <div class="rejilla-dos">
      <div class="columna">
        <section class="panel">
          <div class="panel-encabezado"><h2>Créditos y fama</h2></div>
          <div class="panel-cuerpo">
            <div class="creditos-total">${icono("estrella")}<span class="creditos-numero">${p.creditos}</span><span class="texto-tenue">créditos</span></div>
            <div class="progreso" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${Math.round(progreso)}"><span style="width:${progreso}%"></span></div>
            <p class="texto-tenue progreso-texto">${nivel.siguiente
              ? `Le faltan <strong>${nivel.siguiente.minimo - p.creditos}</strong> créditos para ser <strong>${esc(nivel.siguiente.nombre)}</strong>.`
              : "Llegó al nivel más alto del taller."}</p>

            <h3 class="seccion-titulo">Autos que puede trabajar</h3>
            <div class="chips-categoria">${NIVELES.map((n) => {
              const abierta = nivel.categorias.includes(n.categoria);
              return `<div class="chip-categoria ${abierta ? "" : "bloqueada"}">
                ${icono(abierta ? "check" : "candado")}
                <strong>${CATEGORIAS[n.categoria].nombre}</strong>
                <span>${abierta ? "Disponible" : `Desde ${n.minimo} cr. (${n.nombre})`}</span>
              </div>`;
            }).join("")}</div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-encabezado"><h2>Cambiar contraseña</h2></div>
          <form id="formulario-password" class="panel-cuerpo" novalidate>
            <div class="rejilla-campos">
              <div class="campo completo"><label for="password-actual">Contraseña actual</label><input id="password-actual" type="password" autocomplete="current-password" required /></div>
              <div class="campo"><label for="password-nueva">Nueva contraseña</label><input id="password-nueva" type="password" autocomplete="new-password" required minlength="8" maxlength="72" /></div>
              <div class="campo"><label for="password-repetida">Repita la nueva</label><input id="password-repetida" type="password" autocomplete="new-password" required minlength="8" maxlength="72" /></div>
            </div>
            <p class="mensaje-error" id="error-password" aria-live="polite"></p>
            <button type="submit" class="boton boton-secundario">Guardar contraseña</button>
          </form>
        </section>
      </div>

      <div class="columna">
        <section class="panel">
          <div class="panel-encabezado"><h2>Datos personales</h2></div>
          <dl class="datos-personales">
            <div><dt>Teléfono</dt><dd class="mono">${esc(p.telefono || "—")}</dd></div>
            <div><dt>Correo</dt><dd>${esc(p.correo || "—")}</dd></div>
            <div><dt>En el taller desde</dt><dd>${p.fecha_contratacion ? `${fecha(p.fecha_contratacion)} · ${antiguedad(p.fecha_contratacion)}` : "—"}</dd></div>
            <div><dt>Especialidad</dt><dd>${esc(p.especialidad || "—")}</dd></div>
          </dl>
        </section>

        <section class="panel">
          <div class="panel-encabezado"><h2>Mis números</h2>${selectorMesGrafica("mis-numeros")}</div>
          <div class="panel-cuerpo">
            <div class="leyenda">
              <div><strong>${delMes.filter((t) => t.estado === "entregado").length}</strong><span>Entregados</span></div>
              <div><strong>${delMes.filter((t) => t.estado !== "entregado").length}</strong><span>Pendientes</span></div>
            </div>
            <ul class="barras-calificacion">${CALIFICACIONES.map((c, fila) => {
              const n = calificacionesMes[c.clave];
              return `<li style="--fila:${fila}"><span>${esc(c.nombre)}</span><span class="barra"><span class="${c.puntos > 0 ? "positivo" : "negativo"}" style="width:${totalCalificados ? (n / totalCalificados) * 100 : 0}%"></span></span><strong>${n}</strong></li>`;
            }).join("")}</ul>
          </div>
        </section>

        <section class="panel">
          <div class="panel-encabezado"><h2>Historial de créditos</h2></div>
          ${p.historial.length ? historialCreditos("mis-creditos", p.historial)
            : `<p class="vacio-chico">Todavía no tiene movimientos.</p>`}
        </section>
      </div>
    </div>`;

  const formulario = $("#formulario-password");
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const error = $("#error-password");
    error.textContent = "";
    if (!formularioValido(formulario, error)) return;
    const nueva = $("#password-nueva").value;
    if (nueva !== $("#password-repetida").value) {
      error.textContent = "Las contraseñas nuevas no coinciden";
      return;
    }
    const datos = { password_actual: $("#password-actual").value, password_nueva: nueva };
    const cambio = await intentar(() => api("/auth/cambiar-password", { metodo: "POST", datos }));
    if (cambio) {
      // Las demás sesiones se cierran; esta sigue con su token nuevo
      estado.token = cambio.access_token;
      guardar("taller-token", estado.token);
      aviso("Contraseña actualizada. Se cerraron las demás sesiones");
      formulario.reset();
    }
  });
}


// ===================== Centro de ayuda =====================
// Lo que antes se explicaba en cada página ahora vive aquí: se abre con la «i» del encabezado o con «?».
const AYUDA_PERSONAL = {
  resumen: {
    para: "Muestra de un vistazo cómo está el taller hoy: qué auto está en cada etapa, qué hay que atender y qué se entrega primero.",
    pasos: [
      "Arriba está el taller: cada auto es un proyecto, en la bahía de su etapa. Tóquelo para abrirlo; los rojos ya pasaron su fecha límite. Caben seis por bahía, primero los más urgentes.",
      "En «Para atender» toque un cuadro para ir a resolverlo. Los grises con un check están al día.",
      "«Próximas entregas» ordena los proyectos por los días que faltan para su fecha límite.",
      "En «Proyectos por estado» cada curva es una etapa: mientras más alta, más proyectos tiene. Lo rojo, debajo de la línea, son los vencidos. La gráfica es del mes que se ve arriba (los proyectos que entraron ese mes); cámbielo con las flechas.",
      "En «Mecánicos» se ve quién está libre; si está ocupado, toque la placa para abrir su proyecto. «Almacén» muestra los repuestos con menos unidades.",
    ],
    notas: ["Los números se actualizan cada vez que entra a la sección."],
  },
  ordenes: {
    para: "Tablero de la semana: los proyectos por estado (Recibido, En reparación, Listo y Entregado) y, aparte, el historial.",
    pasos: [
      "Use «Nuevo proyecto» y elija el vehículo: su gama (baja, media o de lujo) se marca sola.",
      "Elija al líder y a los acompañantes. Los que ya están en otro proyecto aparecen como «No disponible».",
      "Escriba el problema, las indicaciones del cliente y la fecha límite de entrega, o marque «No especificó».",
      "Toque una tarjeta para ver el detalle, editarlo, avanzar su estado o mandar un mensaje al equipo.",
    ],
    notas: [
      "El líder necesita nivel para la gama: Técnico para gama media y Maestro para gama de lujo.",
      "Las tarjetas avisan si la entrega está cerca o vencida.",
      "Un proyecto solo se edita mientras está «Recibido» o «En reparación».",
      "Cada columna muestra 3 proyectos, primero los que hay que entregar antes. «+X proyectos» abre la columna completa como baraja de cartas.",
      "En la columna completa, la cinta de abajo tiene una línea por proyecto: tóquela para subir ese proyecto al frente. El color de la línea avisa si la entrega está vencida o cerca.",
      "«Entregar vehículo» cobra en ese momento: si ya está pagado solo se entrega; si dio abonos se cobra lo que falta; si no ha pagado nada se cobra todo.",
      "En cualquier formulario solo escriba: al completar un campo, o con Enter, el cursor pasa al siguiente; en el último, Enter guarda.",
      "Debajo del tablero, «Retrasados e importantes» junta los proyectos con la fecha límite vencida y los que vencen en los próximos dos días.",
      "Los entregados se quedan en el tablero hasta el domingo; el lunes pasan a «Historial», ordenados por año, mes y semana (y por década cuando ya haya diez años).",
    ],
  },
  bandeja: {
    para: "Todo lo que envían los mecánicos y ayudantes, en dos estaciones: Peticiones de material, y Reportes y avisos.",
    pasos: [
      "Peticiones: «Aceptar y enviar» descuenta el material del almacén, lo agrega al proyecto y avisa al mecánico; o rechácela con un motivo.",
      "Reportes y avisos: reportes, avisos automáticos (trabajo listo, avance) y mensajes de mecánicos y ayudantes. Resuelva los reportes (en los de un líder decida cuántos créditos bajarle, de 0 a 100), responda los mensajes y marque como leído lo que ya vio.",
    ],
    notas: [
      "«Por atender» e «Historial» se abren o se cierran tocando su título. Si hay muchas tarjetas se ven las primeras y «+X reportes» (o peticiones, avisos…) muestra el resto.",
      "Cada apartado tiene «Por atender» arriba y su «Historial» abajo. Al historial solo pasa lo ya procesado: peticiones respondidas, reportes resueltos, avisos y mensajes leídos.",
      "El historial guarda solo lo resuelto o leído, todo junto por año, mes y semana; fíltrelo por Reportes, Avisos o Mensajes. El material enviado queda solo en Peticiones (con «En camino» o «Recibido»).",
      "Arriba, cada estación muestra lo que falta atender: tóquela para verlo.",
    ],
  },
  cobros: {
    para: "Todo lo que se cobra: pagos de los trabajos, pagos anticipados (pestaña «Anticipos») y venta de repuestos sueltos, con el saldo pendiente de cada proyecto.",
    pasos: [
      "Toque «Registrar pago» y elija: producto individual, trabajo de taller o pago anticipado.",
      "Elija el proyecto o el repuesto, el monto y los datos de quien paga: nombres, apellidos, identidad y correo.",
      "Indique la forma de pago. Con tarjeta: marca, últimos 4 dígitos y autorización. Con transferencia: banco y referencia.",
      "Con el reloj de cada fila vea todos los pagos de ese proyecto.",
      "En la pestaña «Anticipos» vea los adelantos registrados y los proyectos activos que todavía pueden recibir uno.",
    ],
    notas: [
      "Un trabajo solo se cobra cuando está listo o entregado; antes solo acepta anticipos.",
      "Nunca escriba el número completo de la tarjeta ni el código de seguridad.",
      "Solo la administración puede anular un pago.",
      "Cada pago, anticipo o venta sale con factura del SAR: número correlativo, CAI, ISV 15 % desglosado y total en letras. Los precios ya incluyen el ISV.",
      "Si el cliente pide factura con RTN, escríbalo (14 dígitos); si no, la factura sale a «Consumidor final».",
      "Si trae un código de descuento, escríbalo y toque «Aplicar»: se ve cuánto descuenta y el monto se ajusta. Cada código se canjea una sola vez; si ya se usó, venció o no existe, el sistema no lo acepta y dice por qué.",
    ],
  },
  anticipos: {
    para: "Adelantos que deja el cliente antes de que su trabajo esté listo.",
    pasos: ["Use «Registrar anticipo» o el botón «Anticipo» de un proyecto.", "Elija el proyecto, el monto y los datos de quien paga.", "El anticipo se descuenta del saldo del proyecto."],
    notas: ["Solo se aceptan anticipos en proyectos «Recibido» o «En reparación».", "Abajo verá qué proyectos todavía pueden recibir un anticipo."],
  },
  movimientos: {
    para: "Historial de todo lo que mueve dinero o material: pagos, anticipos, ventas, solicitudes aceptadas y repuestos usados.",
    pasos: ["Filtre por Pagos, Solicitudes aceptadas o Repuestos vendidos o usados.", "Busque por descripción, repuesto, usuario o número de proyecto.", "Toque el número de un proyecto para abrirlo."],
    notas: ["Los pagos anulados aparecen con monto negativo.", "Cada movimiento guarda quién lo hizo y cuándo."],
  },
  repuestos: {
    para: "Inventario del almacén: precio, existencia y valor de cada repuesto.",
    pasos: [
      "Use «Nuevo repuesto» para agregar uno.",
      "Con «Enviar a un proyecto» mande material a un proyecto activo: se descuenta del almacén y se suma al costo.",
      "Edite el precio o la existencia con el lápiz.",
    ],
    notas: ["Con 5 o menos se marca como «Poca» existencia, y en rojo cuando se agota.", "No se puede eliminar un repuesto que ya se usó en un proyecto."],
  },
  puntuaciones: {
    para: "Calificación de los líderes y créditos (fama) de los mecánicos.",
    pasos: [
      "En «Líderes por calificar» revise lo que cada líder dio a sus acompañantes.",
      "Se ven hasta tres líderes al frente y cualquiera de ellos se puede calificar. Los demás se asoman a los lados: tráigalos con las flechas, tocándolos o deslizando con el dedo.",
      "Califique al líder: Excelente, Bueno, Con fallas o Requiere retrabajo. Puede hacerlo antes o después de entregar el vehículo.",
      "Use el ajuste manual para sumar o restar créditos con un motivo.",
    ],
    notas: [
      "En un auto de gama baja la calificación da +20, +10, -10 o -25 créditos; gama media vale 1.5 veces y gama de lujo, el doble.",
      "Cada acompañante recibe la mitad según recepción y la otra mitad según su líder.",
      "Niveles: Aprendiz desde 0, Técnico desde 100 y Maestro desde 250 créditos.",
    ],
  },
  vehiculos: {
    para: "Registro de vehículos, organizados por gama o por clase de auto.",
    pasos: ["Use «Nuevo vehículo»: placa, marca, modelo, año, dueño y clase de auto (mecánico, automático, semiautomático, eléctrico o híbrido).", "La gama (baja, media o de lujo) se calcula sola con la marca, el modelo, el año y la clase; el formulario dice por qué.", "Toque una estación de arriba para ver solo esa gama, o clasifique por clase de auto.", "Con el reloj abra el historial del vehículo: sus proyectos, lo gastado y lo que debe."],
    notas: ["Recepción registra vehículos; solo la administración los edita o elimina.", "La gama decide qué nivel de líder necesita el trabajo."],
  },
  clientes: {
    para: "Personas que traen sus vehículos, organizadas por la gama de sus autos.",
    pasos: ["Use «Nuevo cliente» con nombre, teléfono y dirección.", "Filtre por escala o busque por nombre o teléfono."],
    notas: ["Solo la administración edita o elimina clientes.", "Un cliente con vehículos no se puede eliminar."],
  },
  mecanicos: {
    para: "Fichas de los mecánicos con su nivel, sus créditos y si están activos.",
    pasos: ["Use «Nuevo mecánico» para registrar su ficha.", "Si alguien deja de trabajar, edítelo y desmarque «Activo».", "Para que entre al sistema, la administración le crea una cuenta en «Cuentas»."],
    notas: ["Los créditos no se editan aquí: cambian con las calificaciones o con el ajuste de Puntuaciones.", "«En curso» muestra cuántos proyectos activos tiene.", "Marque «Solo ayudante» para quien acompaña a un líder pero nunca dirige un proyecto: no aparece en la lista de líderes.", "Cuando alguien entra al equipo de un proyecto le llega un mensaje con el nombre del líder para que se dirija con él."],
  },
  usuarios: {
    para: "Cuentas de acceso al sistema. No hay registro público: la empresa las entrega.",
    pasos: ["Use «Nueva cuenta» con usuario, contraseña inicial y rol.", "Para un mecánico, vincule su ficha para que vea sus trabajos.", "Elimine las cuentas de quien ya no trabaja."],
    notas: ["Roles: Administración (todo), Recepción (el día a día) y Mecánico (solo su área).", "Pida que cambien la contraseña inicial al entrar."],
  },
};

const AYUDA_MECANICO = {
  trabajos: {
    para: "Los vehículos que le asignó recepción, como líder o como parte del equipo.",
    pasos: [
      "Toque un trabajo para ver el auto, el problema, las indicaciones del cliente y la fecha límite.",
      "Si es el líder: empiece la reparación, asigne tareas, califique a su equipo y márquelo como listo.",
      "Cualquier miembro puede pedir material del almacén y avisar a recepción de los problemas que surjan.",
    ],
    notas: ["Para marcarlo como listo, el líder debe haber calificado a todo el equipo.", "Al terminar el trabajo, el líder pierde sus permisos sobre él.",
      "Si no es el líder, solo él puede empezar el trabajo o marcarlo como listo.",
      "Al marcarlo como listo, recepción recibe el aviso y el vehículo queda esperando que lo entreguen al cliente."],
  },
  bandeja: {
    para: "Su conversación con recepción: mensajes nuevos arriba e historial completo abajo.",
    pasos: ["Lea los mensajes nuevos y márquelos como leídos: pasan al historial.", "Con «Escribir a recepción» pida material, herramientas o avise algo.", "Filtre el historial por recibidos o enviados."],
    notas: ["Solo puede escribir a recepción mientras tenga un proyecto activo (recibido o en reparación).", "Aquí también llegan los reportes que su líder hizo sobre usted, con lo que decidió recepción."],
  },
  reportes: {
    para: "Para avisar a recepción de fallas de equipo, falta de repuestos, problemas de seguridad u otros.",
    pasos: ["Llene «Nuevo reporte»: tipo, título, descripción y, si aplica, el proyecto.", "En «Mis reportes» vea si siguen abiertos o ya se resolvieron."],
    notas: ["Los reportes llegan a la bandeja de recepción."],
  },
  perfil: {
    para: "Sus datos, su nivel, sus créditos y el historial de cómo los ganó.",
    pasos: ["Revise su nivel y cuánto le falta para el siguiente.", "«Mis números» es del mes que se ve arriba: cámbielo con las flechas.", "Vea en el historial cada trabajo y los créditos que le dio.", "Cambie su contraseña cuando lo necesite."],
    notas: ["Niveles: Aprendiz (autos de gama baja), Técnico desde 100 créditos (gama media) y Maestro desde 250 (gama de lujo).", "Si algún dato está mal, pida a recepción que lo corrija."],
  },
};

const FLUJO_PERSONAL = [
  "Registre al cliente y su vehículo.",
  "Cree el proyecto: líder, equipo, problema y fecha límite.",
  "El equipo trabaja; atienda la bandeja (material, reportes y mensajes).",
  "Cuando el líder lo marca listo, cobre el trabajo.",
  "Entregue el vehículo desde su proyecto.",
  "Califique al líder en Puntuaciones, antes o después de entregar.",
];
const FLUJO_MECANICO = [
  "Recepción le asigna un trabajo.",
  "El líder lo empieza y reparte las tareas.",
  "Pida material o escriba a recepción si hace falta.",
  "El líder lo marca listo y recepción lo califica: el equipo gana créditos.",
];

const ayuda = $("#ayuda");
ayuda.addEventListener("click", (evento) => { if (evento.target === ayuda) ayuda.close(); });

/** Contenido de ayuda de una sección: para qué sirve, cómo se usa y qué tener en cuenta. */
function contenidoAyuda(a) {
  if (!a) return `<p class="texto-tenue">Esta sección todavía no tiene ayuda.</p>`;
  return `
    <p class="ayuda-para">${esc(a.para)}</p>
    <h4>Cómo se usa</h4>
    <ol class="ayuda-pasos">${a.pasos.map((p) => `<li>${esc(p)}</li>`).join("")}</ol>
    ${a.notas?.length ? `<h4>Tenga en cuenta</h4><ul class="ayuda-notas">${a.notas.map((n) => `<li>${icono("check")}<span>${esc(n)}</span></li>`).join("")}</ul>` : ""}`;
}

/** Abre el panel de ayuda con la sección actual primero, el flujo del taller y las demás secciones. */
function abrirAyuda(clave = estado.vista) {
  const ayudas = esMecanico() ? AYUDA_MECANICO : esAuxiliar() ? AYUDA_AUXILIAR : AYUDA_PERSONAL;
  const flujo = esMecanico() ? FLUJO_MECANICO : esAuxiliar() ? FLUJO_AUXILIAR : FLUJO_PERSONAL;
  const vista = estado.vistas[clave];
  const otras = Object.entries(estado.vistas).filter(([k]) => k !== clave);
  ayuda.innerHTML = `
    <div class="ayuda-cabeza">
      <span class="icono-vista">${icono("info")}</span>
      <div><p class="area-vista">Centro de ayuda</p><h2>${esc(vista.titulo)}</h2></div>
      <button type="button" class="boton boton-icono" data-cerrar aria-label="Cerrar ayuda">${icono("cerrar")}</button>
    </div>
    <div class="ayuda-cuerpo">
      <section class="ayuda-actual">
        <h3>${icono(vista.icono)} Para qué sirve</h3>
        ${contenidoAyuda(ayudas[clave])}
      </section>
      <section>
        <h3 class="ayuda-subtitulo">Cómo funciona el taller</h3>
        <ol class="ayuda-flujo">${flujo.map((paso, i) => `<li><span class="numero-flujo">${i + 1}</span><span>${esc(paso)}</span></li>`).join("")}</ol>
      </section>
      <section>
        <h3 class="ayuda-subtitulo">Otras secciones</h3>
        <div class="ayuda-secciones">${otras.map(([k, v]) => `
          <details>
            <summary>${icono(v.icono)}<span>${esc(v.titulo)}</span>${icono("flecha")}</summary>
            <div class="ayuda-detalle">${contenidoAyuda(ayudas[k])}
              <a class="boton boton-secundario boton-chico" href="#/${k}" data-ir>Ir a ${esc(v.titulo)}</a></div>
          </details>`).join("")}</div>
      </section>
      <p class="ayuda-atajo">Atajo: presione <kbd>?</kbd> en cualquier página para abrir esta ayuda.</p>
    </div>`;
  ayuda.querySelectorAll("[data-cerrar], [data-ir]").forEach((b) => b.addEventListener("click", () => ayuda.close()));
  if (!ayuda.open) ayuda.showModal();
}


Object.assign(AYUDA_PERSONAL, {
  talleres: {
    para: "Los talleres donde se trabaja. Los del edificio están todos en el mismo lugar; los «Talleres de afuera» están fuera del edificio y llevan su dirección.",
    pasos: ["Use «Nuevo taller», elija si está en el edificio o afuera y llene sus datos (la dirección solo para los de afuera).", "En «Mecánicos», edite a cada mecánico y elija su taller.", "Desmarque «Abierto» si una sede deja de atender por un tiempo."],
    notas: ["Las piezas que se aprueban se llevan al taller del mecánico que las pidió.", "Un taller con mecánicos no se puede eliminar: cámbielos de taller primero."],
  },
  traslados: {
    para: "Traslados de material (piezas para los mecánicos, mercadería que llega) y de autos (traerlos al taller o llevarlos al cliente).",
    pasos: [
      "Use «Nueva tarea» para pedir que traigan un vehículo al taller, lo lleven al cliente o reciban producto del proveedor.",
      "Asígnela a un auxiliar o déjela para cualquiera: el primero que la acepte se la queda.",
      "Al aceptar una petición de material se crea sola la tarea de llevar la pieza al taller del mecánico.",
      "En «Entregas de material» vea quién llevó cada pieza y cuándo el mecánico confirmó que la recibió.",
    ],
    notas: ["Solo se cancela una tarea que nadie ha aceptado.", "Al marcar realizada una tarea de «Recibir producto», la cantidad entra sola al almacén."],
  },
  administracion: {
    para: "Panel de la administración: el archivo de reportes y de facturas de cobro en PDF, el historial de entregas y los traslados realizados.",
    pasos: ["En «Reportes (PDF)» abra o descargue la copia en PDF de cualquier reporte.",
      "En «Facturas» está cada pago, anticipo y venta con su factura y la nota que guardó el sistema.", "En «Historial de entregas» revise el material enviado y si el mecánico lo recibió.", "En «Tareas de traslado realizadas» vea lo que hicieron los auxiliares."],
    notas: ["«Hojas y listados» descarga los reportes y los cobros en Excel, o el listado de reportes en PDF, para archivar o imprimir.",
      "Cada reporte guarda su copia en PDF en el momento en que se envía.", "Las cuentas se crean en «Cuentas», incluidas las de auxiliar de operaciones y traslado."],
  },
});
AYUDA_PERSONAL.bandeja.pasos[0] = "Peticiones: «Aceptar y enviar» descuenta el material del almacén, le avisa al mecánico y crea la tarea para que un auxiliar se la lleve a su taller; o rechácela con un motivo.";
AYUDA_PERSONAL.bandeja.notas.push("Cada reporte trae el botón «PDF» con la copia que se guardó al enviarlo.");
AYUDA_MECANICO.bandeja.pasos.push("Cuando le envíen material verá «Producto enviado»: al tenerlo en la mano, presione «Recibido».");
AYUDA_PERSONAL.usuarios.notas[0] = "Roles: Administración (todo), Recepción (el día a día), Mecánico (solo su área) y Auxiliar de operaciones y traslado (su bandeja y sus trabajos).";
AYUDA_PERSONAL.usuarios.notas.push("Con el sobre de cada cuenta se guarda su correo. Si alguien olvida su contraseña, toca «¿Olvidó su contraseña?» en la pantalla de acceso y le llega a ese correo un código de 6 dígitos para poner una nueva. Las cuentas de mecánico sin correo usan el de su ficha.");
AYUDA_PERSONAL.mecanicos.pasos.push("Elija el taller de cada mecánico: ahí le llevan las piezas que pide.");
AYUDA_PERSONAL.cobros.notas.push("Cada pago, anticipo y venta guarda su factura en PDF: ábrala con «Factura» en «Ver pagos», en Ventas, en Anticipos o en Movimientos.");
Object.assign(AYUDA_PERSONAL, {
  proveedores: {
    para: "Los proveedores (las productoras) y los pedidos de producto nuevo: qué se pidió, qué viene en camino y qué llegó.",
    pasos: [
      "Use «Nuevo pedido»: elija el proveedor y agregue cada producto con su cantidad. El código, la tanda, el costo y el total salen solos de los datos del proveedor y no se cambian. Si es un producto que no está en el almacén, elija «Producto nuevo» y ponga su precio de venta.",
      "El pedido se paga al encargarlo, directo con el dinero de la empresa: presione «Pagar y hacer pedido». Después le pregunta si quiere imprimir el comprobante (sí o no); siempre queda guardado en el pedido.",
      "Con «Enviar por correo» se abre su programa de correo con el pedido listo para el proveedor y su correo en copia.",
      "Cuando el proveedor lo despache, use «Marcar en camino» y anote cuándo llega. Si el pedido lleva productos nuevos, ahí se copian de su factura su tanda y su costo.",
      "Si la factura de los productos nuevos llega aparte, use «Factura del proveedor».",
      "Si el pedido lleva productos nuevos, se paga solo al registrar su factura, también con el dinero de la empresa.",
      "Un pedido ya pagado no se cancela.",
      "Cuando llegue, la administración presiona «Recibido»: el producto entra al almacén y puede «Avisar que llegó» al proveedor.",
      "Si algo llegó dañado, la administración usa «Reportar daño»: se descuenta del almacén y queda un reporte en PDF para enviarlo.",
    ],
    notas: [
      "La tanda y el costo de cada producto se guardan en el almacén y se actualizan con cada pedido recibido.",
      "El comprobante de pago lleva la firma de quien hizo el pedido, con el nombre de su cuenta.",
      "Cada pedido guarda su PDF con los productos, códigos, tandas, totales y los datos del envío.",
      "En «Historial de pedidos» cada mes tiene su total y su reporte en Excel de todo lo comprado.",
      "En «Historial de pedidos» se busca por código, proveedor, producto o tanda.",
      "Los pagos a proveedores no entran en el cierre de caja.",
      "El correo del taller se toma del archivo .correo_taller (no se sube a GitHub).",
    ],
  },
});
AYUDA_PERSONAL.cobros.pasos.push("«Pagos retrasados» muestra a los clientes con un mes o más sin pagar, del más atrasado al más reciente.");
AYUDA_PERSONAL.cobros.pasos.push("«Historial por mes» guarda los cobros por año y por mes; al pasar diciembre empieza un año nuevo.");
AYUDA_PERSONAL.cobros.notas.push("La deuda corre desde que el trabajo quedó listo: al cumplir un mes sin pagar se marca «1 mes de retraso», y así cada mes.");
AYUDA_PERSONAL.cobros.notas.push("El buscador filtra mientras escribe, en cualquier pestaña: cliente, placa, número, factura o ID.");
AYUDA_PERSONAL.traslados.pasos = [
  "Use «Nuevo traslado» y elija si es de material (recibir mercadería u otro) o de un auto (traerlo al taller o llevarlo al cliente).",
  "Las estaciones «Material por mover» y «Autos por mover» separan los traslados; abajo se filtran por asignar, en curso o realizados.",
  "Al aceptar una petición de material se crea solo el traslado de la pieza al taller del mecánico.",
  "En «Entregas de material» vea quién llevó cada pieza y cuándo el mecánico confirmó que la recibió.",
];
Object.assign(AYUDA_PERSONAL, {
  facturacion: {
    para: "La facturación según el SAR: el talonario autorizado (CAI), los datos fiscales del taller y todas las facturas emitidas.",
    pasos: [
      "Arriba vea cuántas facturas van en el mes, el ISV cobrado, cuántos números le quedan al talonario y cuántos días de vigencia tiene el CAI.",
      "Cuando el SAR le autorice un CAI nuevo, toque «Registrar CAI nuevo» y escriba el CAI, el rango y la fecha límite de emisión.",
      "Busque una factura por número, cliente, RTN o código; ábrala en PDF desde su fila.",
      "Abajo, en «Códigos de descuento», cree códigos con «Nuevo código»: porcentaje o monto fijo, con vencimiento opcional.",
    ],
    notas: [
      "El número tiene la forma 000-001-01-00000001: establecimiento, punto de emisión, tipo de documento (01 = factura) y correlativo, sin saltos ni repetidos.",
      "Sin un CAI vigente (vencido o con el rango agotado) no se puede cobrar: registre el nuevo antes de la fecha límite.",
      "Los precios del taller ya incluyen el ISV del 15 %: la factura separa el importe gravado y el impuesto sin cambiar lo que paga el cliente.",
      "Una factura no se borra: si se anula el pago, queda marcada como anulada con su número.",
      "El CAI, el RTN y la dirección que trae el sistema son de ejemplo: cámbielos por los reales antes de facturar (EMISOR en facturacion.py).",
      "Los códigos de descuento se canjean al cobrar, en el ticket de la ventana de cobro. Cada uno sirve una sola vez y un proyecto lleva uno solo.",
      "Si se anula el pago donde se usó un código, el código vuelve a quedar disponible.",
    ],
  },
  planilla: {
    para: "El pago mensual del personal: sueldo base, comisión, descuentos de ley y el neto de cada empleado.",
    pasos: [
      "Elija el mes arriba de la tabla; empieza en el mes en curso.",
      "Presione «Pagar» en un empleado, elija la forma de pago y, si quiere, agregue un bono: se abre su boleta en PDF.",
      "Con «Excel del mes» o «PDF del mes» baje el historial del mes, con los pagados, los pendientes y los totales.",
    ],
    notas: [
      "Sueldo base: Administración L 25,000 · Recepción L 14,000 · Auxiliar L 12,000 · Mecánico Aprendiz L 11,000, Técnico L 14,500, Maestro L 18,000 · Solo ayudante L 10,000.",
      "Comisión del mecánico: 12 % de la mano de obra de los proyectos entregados en el mes que dirigió y 6 % de los que acompañó.",
      "Comisión de recepción: 1 % de lo que cobró en el mes (pagos, anticipos y ventas). El auxiliar gana L 100 por cada traslado o entrega terminada.",
      "Descuentos sobre el sueldo base: IHSS 3.5 % y RAP 1.5 %. El bono no lleva descuentos.",
      "A cada empleado se le paga una vez por mes; si se equivocó, anule el pago y vuelva a pagarlo.",
      "La tabla agrupa al personal por rango: Administración, Recepción y caja, Operaciones y traslado, Mecánicos y Ayudantes. Toque un rango para abrirlo o cerrarlo; a la derecha va su subtotal. El Excel y el PDF del mes siguen el mismo orden, con un subtotal por rango.",
    ],
  },
  caja: {
    para: "El cierre de caja del día: lo cobrado por forma de pago y el efectivo que debe haber, para que nada quede en el aire.",
    pasos: [
      "Durante el día, los cobros aparecen solos en «Cobros de hoy».",
      "Al terminar, cuente el efectivo y escríbalo: el sistema dice si cuadra, sobra o falta.",
      "Presione «Cerrar caja del día»: queda un PDF en el «Historial de cierres».",
    ],
    notas: ["Con la caja de hoy cerrada ya no se registran más cobros hoy; al día siguiente se abre sola.", "Solo la administración puede reabrir una caja cerrada."],
  },
});
AYUDA_PERSONAL.cobros.pasos.push("El ícono de factura de cada proyecto abre su PDF con todo lo que se hizo y se gastó: diagnóstico, equipo, repuestos, mano de obra y pagos.");
AYUDA_PERSONAL.cobros.notas.push("Al cobrar un trabajo no hay que elegir el tipo: si aún no está listo se registra como anticipo, y si ya está listo, como pago. Puede pagar todo o abonar lo que quiera.");
AYUDA_PERSONAL.mecanicos.notas.push("Los mecánicos se ven como tarjetas: nivel, créditos, taller y si están disponibles. Solo la administración puede eliminarlos.");
AYUDA_PERSONAL.bandeja.pasos.push("En «Mensajes» hay dos partes: Mecánicos y Ayudantes.");
AYUDA_PERSONAL.administracion.pasos.push("Con «Hojas y listados» baje los reportes y los cobros en Excel, o el listado de reportes en PDF.");
AYUDA_PERSONAL.administracion.pasos.push("En «Reportes de ayudantes» vea lo que mandan los ayudantes y márquelo como visto.");
AYUDA_PERSONAL.vehiculos.pasos.push("Indique la clase de auto: mecánico (de cambios), automático, eléctrico o híbrido.");
AYUDA_MECANICO.reportes.notas.push("Al enviarlo se guarda una copia en PDF; ábrala con el botón «PDF» de cada reporte.");

const AYUDA_AUXILIAR = {
  bandeja: {
    para: "Los trabajos nuevos: piezas para llevar, producto para recibir y vehículos para traer o llevar.",
    pasos: ["Lea la tarea: qué hay que hacer, a qué taller y para qué proyecto.", "Presione «Aceptar» para quedársela; pasa a «Trabajos»."],
    notas: ["Las tareas «Para cualquier auxiliar» se las queda el primero que las acepte.", "Las piezas aprobadas por recepción llegan aquí solas."],
  },
  trabajos: {
    para: "Los trabajos que aceptó y el historial de los que ya realizó.",
    pasos: ["Haga el traslado o la recepción del producto.", "Presione «Marcar realizado» y, si quiere, deje una nota.", "El trabajo pasa a «Realizados» y recepción lo ve al instante."],
    notas: ["Al realizar «Recibir producto», la cantidad entra sola al almacén."],
  },
};
const FLUJO_AUXILIAR = [
  "Recepción le asigna un trabajo o aprueba una pieza para llevar.",
  "Lo acepta en su bandeja.",
  "Hace el traslado o recibe el producto.",
  "Lo marca como realizado: queda en el historial.",
];
Object.assign(AYUDA_AUXILIAR, {
  pedidos: {
    para: "Los pedidos de los proveedores que vienen en camino al taller y los que ya llegaron.",
    pasos: ["Cuando llegue el pedido, revise los productos y las cantidades.", "Presione «Confirmar que llegó»: el producto entra al almacén."],
    notas: ["Si algo llegó dañado, avíselo en «Reportes y avisos» y elija el pedido."],
  },
  reportes: {
    para: "Para mantener al tanto a la administración: avisos de lo que pasa y reportes de problemas.",
    pasos: ["Elija si es un aviso o un reporte y escriba qué pasó.", "Si tiene que ver con un trabajo o un pedido, elíjalo.", "Vea abajo si la administración ya lo vio."],
    notas: [],
  },
});
AYUDA_AUXILIAR.bandeja.pasos.push("Abajo están los mensajes con recepción: léalos y escríbale cuando necesite algo.");

// «?» abre la ayuda, salvo mientras se escribe en un campo o hay un diálogo abierto
document.addEventListener("keydown", (evento) => {
  if (evento.key !== "?" || $("#vista-app").hidden || dialogo.open || confirmacion.open || ayuda.open) return;
  if (evento.target.closest("input, textarea, select, [contenteditable]")) return;
  evento.preventDefault();
  abrirAyuda();
});

/** Hace subir los números de las tarjetas de estadísticas al entrar a una sección. */
function animarNumeros(raiz) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  raiz.querySelectorAll(".estadistica .valor, .columna-estado strong, .cifra").forEach((el) => {
    if (el.children.length) return;
    const texto = el.textContent.trim();
    const esDinero = texto.startsWith("L");
    const numero = Number(texto.replace(/[^0-9.-]/g, ""));
    if (!texto || !Number.isFinite(numero) || numero === 0) return;
    const inicio = performance.now();
    const duracion = 750;
    const paso = (ahora) => {
      const avance = Math.min(1, (ahora - inicio) / duracion);
      const suave = 1 - (1 - avance) ** 3;
      el.textContent = avance < 1 ? (esDinero ? dinero(numero * suave) : String(Math.round(numero * suave))) : texto;
      if (avance < 1) requestAnimationFrame(paso);
    };
    requestAnimationFrame(paso);
  });
}


// ===================== Copias en PDF de los reportes =====================
/** Baja un PDF de la API (con la sesión) y devuelve una dirección local para abrirlo o guardarlo. */
async function bajarPdf(ruta) {
  const respuesta = await fetch(ruta, { headers: { Authorization: `Bearer ${estado.token}` } });
  if (!respuesta.ok) throw new Error(mensajeDeError(await respuesta.json().catch(() => null)));
  return URL.createObjectURL(await respuesta.blob());
}

async function abrirPdf(ruta) {
  const ventana = window.open("", "_blank"); // se abre ya, para que el navegador no la bloquee
  try {
    const url = await bajarPdf(ruta);
    if (ventana) ventana.location.href = url;
    else location.href = url;
  } catch (error) {
    ventana?.close();
    aviso(error.message, "error");
  }
}

async function descargarPdf(ruta, nombre) {
  try {
    const url = await bajarPdf(ruta);
    const enlace = Object.assign(document.createElement("a"), { href: url, download: nombre });
    enlace.click();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
  } catch (error) {
    aviso(error.message, "error");
  }
}

const botonPdf = (ruta, texto = "PDF") =>
  `<button type="button" class="boton boton-secundario boton-chico boton-pdf" data-pdf="${ruta}" title="Ver la copia en PDF">${icono("documento")} ${texto}</button>`;

// ===================== Cobro registrado: la factura lista para imprimir =====================
/** Manda el PDF a la impresora desde un marco oculto, sin salir de la página. */
async function imprimirPdf(ruta) {
  const url = await intentar(() => bajarPdf(ruta));
  if (!url) return;
  $("#marco-imprimir")?.remove();
  const marco = Object.assign(document.createElement("iframe"), { id: "marco-imprimir", title: "Factura para imprimir", src: url });
  marco.addEventListener("load", () => {
    try {
      marco.contentWindow.focus();
      marco.contentWindow.print();
    } catch {
      aviso("Este navegador no imprime directo: abra la factura con «Ver PDF» e imprímala desde ahí", "error");
    }
  });
  document.body.append(marco);
}

const botonesFactura = (c) => `
  <button type="button" class="boton boton-icono" data-imprimir="${c.pdf}" aria-label="Imprimir la factura ${esc(c.numero)}" title="Imprimir factura">${icono("imprimir")}</button>
  ${botonPdf(c.pdf, "Factura")}
  <button type="button" class="boton boton-icono" data-pdf-descargar="${c.pdf}" data-nombre="factura-${esc(c.numero)}.pdf" aria-label="Descargar la factura ${esc(c.numero)}" title="Descargar factura">${icono("descargar")}</button>`;

/** Ventana que sale al terminar un cobro. `cobro`: {numero, pdf, titulo, monto, pagador, concepto, saldo}. */
function ventanaCobrado(cobro) {
  abrirDialogo(`
    ${encabezadoDialogo(esc(cobro.titulo), `Factura ${esc(cobro.numero)}`)}
    <div class="dialogo-cuerpo cobrado">
      <div class="ranura-ticket"></div>
      <div class="salida-ticket"><div class="ticket">
        <span class="sello-ticket">${icono("check")}</span>
        <strong class="monto-ticket">${dinero(cobro.monto)}</strong>
        <dl>
          <div><dt>Factura</dt><dd class="mono">${esc(cobro.numero)}</dd></div>
          <div><dt>Pagó</dt><dd>${esc(cobro.pagador)}</dd></div>
          <div><dt>Concepto</dt><dd>${esc(cobro.concepto)}</dd></div>
          ${cobro.saldo == null ? "" : `<div><dt>Saldo</dt><dd>${cobro.saldo > 0 ? dinero(cobro.saldo) : "Pagado por completo"}</dd></div>`}
        </dl>
      </div></div>
    </div>
    <div class="dialogo-pie">
      <button type="button" class="boton boton-secundario separar" data-cerrar>Cerrar</button>
      <button type="button" class="boton boton-secundario" data-pdf-descargar="${cobro.pdf}" data-nombre="factura-${esc(cobro.numero)}.pdf">${icono("descargar")} Descargar</button>
      <button type="button" class="boton boton-secundario" data-pdf="${cobro.pdf}">${icono("documento")} Ver PDF</button>
      <button type="button" class="boton boton-primario" data-imprimir="${cobro.pdf}">${icono("imprimir")} Imprimir factura</button>
    </div>`, (raiz) => $("[data-imprimir]", raiz).focus());
}

// ===================== Historial de cobros: por mes, por año y búsqueda global =====================
const TIPOS_COBRO = { pago: ["Pago", "insignia-ok"], anticipo: ["Anticipo", "insignia-premium"], venta: ["Venta", "insignia-lujo"] };
const sinTildes = (texto) => texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const sumarMontos = (cobros) => cobros.reduce((total, c) => total + c.monto, 0);

/** Todo lo que se puede buscar de un cobro: cada palabra escrita tiene que aparecer aquí. */
function textoDeCobro(c) {
  const [anio, mes, dia] = c.fecha.slice(0, 10).split("-");
  return sinTildes([
    c.numero, TIPOS_COBRO[c.tipo][0], c.concepto, c.cliente, c.pagador, c.identidad, c.identidad?.replaceAll("-", ""), c.metodo, c.nota,
    c.registrado_por, c.monto, dinero(c.monto), `${dia}/${mes}/${anio}`, c.fecha.slice(0, 10), `${Number(dia)} de ${MESES[mes - 1]} de ${anio}`,
  ].filter((parte) => parte != null).join(" "));
}

const tablaHistorial = (cobros) => `<div class="tabla-contenedor"><table>
  <thead><tr><th>Fecha</th><th>Factura</th><th class="concepto-cobro">Concepto</th><th>Pagó</th><th class="numero">Monto</th><th></th></tr></thead>
  <tbody>${cobros.map((c) => `<tr>
    <td class="sin-saltos"><div class="celda-doble"><strong>${fecha(c.fecha.slice(0, 10))}</strong><span>${c.fecha.slice(11, 16)}</span></div></td>
    <td><div class="celda-doble"><strong class="mono">${esc(c.numero)}</strong><span><span class="insignia ${TIPOS_COBRO[c.tipo][1]}">${TIPOS_COBRO[c.tipo][0]}</span></span></div></td>
    <td><div class="celda-doble"><strong>${esc(c.concepto)}</strong>${c.cliente ? `<span>${esc(c.cliente)}</span>` : ""}</div></td>
    <td><div class="celda-doble"><strong>${esc(c.pagador ?? "—")}</strong><span class="mono">${esc(c.identidad ?? "")}</span></div></td>
    <td class="numero"><div class="celda-doble"><strong>${dinero(c.monto)}</strong><span>${esc(c.metodo[0].toUpperCase() + c.metodo.slice(1))}</span></div></td>
    <td class="acciones-fila">${botonesFactura(c)}</td></tr>`).join("")}
  </tbody></table></div>`;

const botonesPeriodo = (periodo) => `
  <button type="button" class="boton boton-secundario boton-chico" data-pdf="/cobros/archivo/${periodo}/pdf">${icono("documento")} PDF</button>
  ${estado.yo.rol === "administrador" ? `<button type="button" class="boton boton-secundario boton-chico" data-pdf-descargar="/cobros/archivo/${periodo}/xlsx" data-nombre="cobros-${periodo}.xlsx">${icono("excel")} Excel</button>` : ""}`;

function pintarHistorialCobros() {
  const todos = estado.datos.historialCobros;
  const palabras = sinTildes(estado.busqueda).split(/\s+/).filter(Boolean);
  const lista = palabras.length ? todos.filter((c) => { const texto = textoDeCobro(c); return palabras.every((p) => texto.includes(p)); }) : todos;
  $("#vista").innerHTML = `
    <section class="panel buscador-global">
      <label class="buscador">${icono("buscar")}
        <input id="busqueda" type="search" placeholder="Factura, cliente, identidad, placa, monto, fecha…" value="${esc(estado.busqueda)}" aria-label="Buscar un cobro en todos los años" autocomplete="off" />
      </label>
      <span class="conteo" aria-live="polite">${plural(lista.length, "cobro", "cobros")} · ${dinero(sumarMontos(lista))}</span>
    </section>
    <section class="panel">${htmlHistorialMensual(lista, palabras.length > 0, true)}</section>`;
  conectarBusqueda();
}

// ===================== Material enviado: «Recibido» =====================
async function confirmarRecibido(boton) {
  const resultado = await intentar(() => api(`/mecanico/peticiones/${boton.dataset.recibido}/recibido`, { metodo: "POST" }));
  if (!resultado) return;
  aviso(`Confirmó que recibió ${resultado.repuesto} × ${resultado.cantidad}`);
  await refrescar();
  if (dialogo.open && boton.dataset.trabajo) abrirTrabajo(Number(boton.dataset.trabajo));
}

const botonRecibido = (peticionId, ordenId) =>
  `<button type="button" class="boton boton-primario boton-chico" data-recibido="${peticionId}" ${ordenId ? `data-trabajo="${ordenId}"` : ""}>${icono("check")} Recibido</button>`;

// Botones que aparecen en varias pantallas: se atienden en un solo lugar
document.addEventListener("click", (evento) => {
  const pdf = evento.target.closest("[data-pdf]");
  if (pdf) abrirPdf(pdf.dataset.pdf);
  const impresion = evento.target.closest("[data-imprimir]");
  if (impresion) imprimirPdf(impresion.dataset.imprimir);
  const descarga = evento.target.closest("[data-pdf-descargar]");
  if (descarga) descargarPdf(descarga.dataset.pdfDescargar, descarga.dataset.nombre);
  const recibido = evento.target.closest("[data-recibido]");
  if (recibido) confirmarRecibido(recibido);
});

// ===================== Tareas de traslado (recepción, administración y auxiliares) =====================
const TIPOS_TAREA = {
  entregar_pieza: { nombre: "Llevar pieza", icono: "repuestos", clase: "insignia-premium" },
  recibir_producto: { nombre: "Recibir producto", icono: "caja", clase: "insignia-ok" },
  traer_vehiculo: { nombre: "Traer vehículo", icono: "vehiculos", clase: "insignia-baja" },
  llevar_vehiculo: { nombre: "Llevar vehículo", icono: "vehiculos", clase: "insignia-lujo" },
  otro: { nombre: "Otra tarea", icono: "check", clase: "insignia-neutra" },
};
const ESTADOS_TAREA = {
  pendiente: { nombre: "Por aceptar", clase: "insignia-baja" },
  aceptada: { nombre: "En curso", clase: "insignia-premium" },
  realizada: { nombre: "Realizada", clase: "insignia-ok" },
};
const insigniaTipoTarea = (tipo) => `<span class="insignia ${TIPOS_TAREA[tipo].clase}">${icono(TIPOS_TAREA[tipo].icono)}${TIPOS_TAREA[tipo].nombre}</span>`;
const insigniaEstadoTarea = (e) => `<span class="insignia ${ESTADOS_TAREA[e].clase}">${ESTADOS_TAREA[e].nombre}</span>`;

/** Tarjeta de una tarea; `acciones` son los botones de abajo según quién la mira. */
function tarjetaTarea(t, acciones = "", { verAuxiliar = true } = {}) {
  const linea = (iconoNombre, texto) => `<li>${icono(iconoNombre)}<span>${texto}</span></li>`;
  const datos = [
    t.taller ? linea("taller", `<strong>${esc(t.taller)}</strong> · ${t.taller_direccion ? `afuera: ${esc(t.taller_direccion)}` : "en el edificio"}`) : "",
    t.placa ? linea("vehiculos", `<span class="placa">${esc(t.placa)}</span> ${esc(t.vehiculo ?? "")}`) : "",
    t.repuesto ? linea("caja", `${esc(t.repuesto)} × ${t.cantidad}`) : "",
    t.orden_id ? linea("ordenes", `Proyecto #${t.orden_id}`) : "",
    verAuxiliar ? linea("perfil", t.auxiliar ? esc(t.auxiliar) : "Cualquier auxiliar (el primero que la acepte)") : "",
  ].join("");
  const tiempos = [
    `Creada ${fechaHora(t.fecha)}${t.creada_por ? ` por ${esc(t.creada_por)}` : ""}`,
    t.aceptada_en ? `aceptada ${fechaHora(t.aceptada_en)}` : "",
    t.realizada_en ? `realizada ${fechaHora(t.realizada_en)}` : "",
  ].filter(Boolean).join(" · ");
  return plegable(`tarea|${t.id}`, `tarjeta-tarea estado-${t.estado}`,
    `${insigniaTipoTarea(t.tipo)}<span class="titulo-plegable">${esc(t.titulo)}</span>${insigniaEstadoTarea(t.estado)}
     <span class="texto-tenue fecha-plegable">${fechaHora(t.realizada_en ?? t.aceptada_en ?? t.fecha)}</span>`, `
      ${t.detalle ? `<p>${esc(t.detalle)}</p>` : ""}
      <ul class="datos-tarea">${datos}</ul>
      ${t.nota ? `<p class="nota-tarea">${icono("check")}<span>«${esc(t.nota)}»</span></p>` : ""}
      <span class="texto-tenue tiempos-tarea">${tiempos}</span>
      ${acciones ? `<div class="acciones-tarjeta">${acciones}</div>` : ""}`);
}

/** Muestra u oculta los campos de un formulario según la opción elegida en unos radios. */
function conectarGrupos(raiz, nombre, gruposPorValor) {
  const sincronizar = () => {
    const valor = raiz.querySelector(`input[name="${nombre}"]:checked`)?.value;
    const visibles = gruposPorValor[valor] ?? [];
    raiz.querySelectorAll("[data-grupo]").forEach((caja) => {
      const visible = visibles.includes(caja.dataset.grupo);
      caja.hidden = !visible;
      caja.querySelectorAll("input, select, textarea").forEach((control) => (control.disabled = !visible));
    });
  };
  raiz.querySelectorAll(`input[name="${nombre}"]`).forEach((radio) => radio.addEventListener("change", sincronizar));
  sincronizar();
}

function formularioTarea() {
  const talleres = estado.datos.talleres.filter((t) => t.activo);
  const vehiculos = [...estado.datos.vehiculos].sort((a, b) => a.placa.localeCompare(b.placa));
  abrirFormulario({
    titulo: "Nuevo traslado",
    subtitulo: "",
    campos: [
      {
        nombre: "tipo", etiqueta: "¿Qué hay que hacer?", tipo: "radios", numerico: false, requerido: true, completo: true, enLinea: true,
        porDefecto: "traer_vehiculo",
        opciones: [
          { valor: "traer_vehiculo", texto: "Auto: traerlo", detalle: "Del cliente a un taller" },
          { valor: "llevar_vehiculo", texto: "Auto: llevarlo", detalle: "De un taller al cliente" },
          { valor: "recibir_producto", texto: "Material: recibir", detalle: "Mercadería que llega al taller" },
          { valor: "otro", texto: "Material: otro", detalle: "Otro traslado de material" },
        ],
      },
      {
        nombre: "vehiculo_id", etiqueta: "Vehículo", tipo: "select", requerido: true, grupo: "vehiculo",
        opciones: vehiculos.map((v) => ({ valor: v.id, texto: `${v.placa} · ${v.marca} ${v.modelo} (${claseYGama(v)}) — ${porId(estado.datos.clientes, v.cliente_id)?.nombre ?? ""}` })),
      },
      {
        nombre: "taller_id", etiqueta: "Taller", tipo: "select", requerido: true, grupo: "vehiculo",
        opciones: talleres.map((t) => ({ valor: t.id, texto: t.ubicacion === "externo" ? `${t.nombre} · afuera: ${t.direccion}` : `${t.nombre} · en el edificio` })),
      },
      {
        nombre: "orden_id", etiqueta: "Proyecto relacionado", tipo: "select", textoVacio: "Ninguno", completo: true, grupo: "vehiculo",
        opciones: estado.datos.ordenes.filter((o) => o.estado !== "entregado").map((o) => ({
          valor: o.id, texto: `#${o.id} · ${porId(estado.datos.vehiculos, o.vehiculo_id)?.placa ?? ""} · ${nombreEstado(o.estado)}`,
        })),
      },
      {
        nombre: "repuesto_id", etiqueta: "Producto que llega", tipo: "select", requerido: true, grupo: "producto",
        opciones: estado.datos.repuestos.map((r) => ({ valor: r.id, texto: `${r.nombre} · hay ${r.existencia}` })),
      },
      { nombre: "cantidad", etiqueta: "Cantidad", tipo: "number", requerido: true, min: 1, max: 1000, paso: 1, porDefecto: 1, grupo: "producto" },
      { nombre: "titulo", etiqueta: "Título", maxlength: 120, completo: true, ayuda: "Si lo deja vacío se arma solo (en «Otra tarea» es obligatorio)" },
      { nombre: "detalle", etiqueta: "Indicaciones", tipo: "textarea", maxlength: 500, completo: true, ayuda: "Dirección, a quién buscar, horarios…" },
      {
        nombre: "asignado_a", etiqueta: "Auxiliar", tipo: "select", textoVacio: "Cualquier auxiliar (el primero que la acepte)", completo: true,
        opciones: estado.datos.auxiliares.map((a) => ({
          valor: a.id, texto: a.nombre || a.username,
          bloqueado: a.tarea_en_curso ? `No disponible (en curso: ${a.titulo_en_curso})` : undefined,
        })),
      },
    ],
    textoBoton: "Crear traslado",
    enviar: async (datos) => {
      const tarea = await api("/tareas", { metodo: "POST", datos });
      aviso(`Traslado creado: ${tarea.titulo}`);
    },
  });
  conectarGrupos(dialogo, "tipo", { traer_vehiculo: ["vehiculo"], llevar_vehiculo: ["vehiculo"], recibir_producto: ["producto"], otro: [] });
  // En «Otra tarea» el título es obligatorio; al elegir un proyecto se elige su vehículo
  const titulo = $("#campo-titulo", dialogo);
  dialogo.querySelectorAll('input[name="tipo"]').forEach((radio) =>
    radio.addEventListener("change", () => (titulo.required = radio.value === "otro" && radio.checked)));
  $("#campo-orden_id", dialogo).addEventListener("change", (e) => {
    const orden = porId(estado.datos.ordenes, Number(e.target.value));
    if (orden) $("#campo-vehiculo_id", dialogo).value = orden.vehiculo_id;
  });
}

/** Historial de material enviado: quién lo llevó y cuándo lo recibió el mecánico. */
function tablaEntregas(entregas) {
  if (!entregas.length) return `<div class="vacio">${icono("camion")}<strong>Sin entregas todavía</strong></div>`;
  const sinConfirmar = (items) => items.filter((e) => !e.recibida_en).length;
  return porAnioYMes("entregas", entregas, {
    nombres: ["entrega", "entregas"], fechaDe: (e) => e.fecha_respuesta ?? e.fecha,
    resumen: (items) => `${plural(items.length, "entrega", "entregas")}${sinConfirmar(items) ? ` · ${sinConfirmar(items)} sin confirmar` : ""}`,
    contenido: (items) => `<div class="tabla-contenedor"><table>
    <thead><tr><th>Aprobada</th><th>Material</th><th>Proyecto</th><th>Para</th><th>Traslado</th><th>Recibido</th></tr></thead>
    <tbody>${items.map((e) => `<tr>
      <td class="sin-saltos">${e.fecha_respuesta ? fechaHora(e.fecha_respuesta) : "—"}</td>
      <td><strong>${esc(e.repuesto)}</strong> × ${e.cantidad}</td>
      <td><div class="celda-doble"><strong>#${e.orden_id}</strong><span class="placa">${esc(e.placa)}</span></div></td>
      <td><div class="celda-doble"><strong>${esc(e.mecanico)}</strong><span>${esc(e.taller ?? "Sin taller")}</span></div></td>
      <td><div class="celda-doble">${e.estado_traslado ? insigniaEstadoTarea(e.estado_traslado) : `<span class="texto-tenue">—</span>`}
        <span>${e.auxiliar ? esc(e.auxiliar) : "Sin auxiliar todavía"}${e.entregada_en ? ` · ${fechaHora(e.entregada_en)}` : ""}</span></div></td>
      <td>${e.recibida_en ? `<span class="insignia insignia-ok">${icono("check")}${fechaHora(e.recibida_en)}</span>` : `<span class="insignia insignia-baja">Esperando</span>`}</td>
    </tr>`).join("")}</tbody></table></div>` });
}

/** Traslados realizados, por año y mes. */
const tareasHechas = (clave, hechas, opciones) => porAnioYMes(clave, hechas, {
  fechaDe: (t) => t.realizada_en ?? t.fecha, nombres: ["traslado", "traslados"],
  contenido: (items) => `<div class="rejilla-tareas">${items.map((t) => tarjetaTarea(t, "", opciones)).join("")}</div>`,
});

// Traslados de material (piezas, mercadería) y de autos (traerlos o llevarlos)
const GRUPOS_TRASLADO = {
  material: { nombre: "Material", icono: "caja", tipos: ["entregar_pieza", "recibir_producto", "otro"] },
  autos: { nombre: "Autos", icono: "vehiculos", tipos: ["traer_vehiculo", "llevar_vehiculo"] },
};
const ESTADOS_FILTRO_TRASLADO = [["pendiente", "Por asignar"], ["aceptada", "En curso"], ["realizada", "Realizados"], ["todos", "Todos"]];

function pintarTraslados() {
  const { tareas, entregas } = estado.datos;
  const grupo = estado.grupoTraslado ?? "material";
  const filtro = estado.estadoTraslado ?? "pendiente";
  const de = (g) => tareas.filter((t) => GRUPOS_TRASLADO[g].tipos.includes(t.tipo));
  const activos = (lista) => lista.filter((t) => t.estado !== "realizada");
  const sinConfirmar = entregas.filter((e) => !e.recibida_en);
  let contenido = "";
  if (grupo === "entregas") {
    contenido = tablaEntregas(entregas);
  } else {
    const delGrupo = de(grupo);
    const lista = filtro === "todos" ? delGrupo : delGrupo.filter((t) => t.estado === filtro);
    const porHacer = activos(lista);
    const hechas = lista.filter((t) => t.estado === "realizada");
    contenido = `
      <div class="barra-herramientas"><div class="pestanas-filtro" role="tablist">
        ${ESTADOS_FILTRO_TRASLADO.map(([clave, texto]) => `<button type="button" class="pestana-filtro ${clave === filtro ? "activa" : ""}" data-estado-traslado="${clave}">${texto}
          <span class="cuenta-pestana">${clave === "todos" ? delGrupo.length : delGrupo.filter((t) => t.estado === clave).length}</span></button>`).join("")}
      </div></div>
      ${porHacer.length ? porAnioYMes(`traslados-curso-${grupo}`, porHacer, {
        nombres: ["traslado", "traslados"], pendiente: (t) => t.estado === "pendiente",
        contenido: (items) => `<div class="rejilla-tareas">${items.map((t) => tarjetaTarea(t,
          t.estado === "pendiente" && !t.peticion_id ? `<button type="button" class="boton boton-peligro boton-chico" data-cancelar-tarea="${t.id}">${icono("cerrar")} Cancelar</button>` : "")).join("")}</div>` }) : ""}
      ${hechas.length ? tareasHechas(`traslados-${grupo}`, hechas) : ""}
      ${lista.length ? "" : `<div class="vacio">${icono(GRUPOS_TRASLADO[grupo].icono)}<strong>Nada por aquí</strong></div>`}`;
  }
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "caja", texto: "Material por mover", n: activos(de("material")).length, clave: "material" },
      { tono: "recibido", icono: "vehiculos", texto: "Autos por mover", n: activos(de("autos")).length, clave: "autos" },
      { tono: sinConfirmar.length ? "peligro" : "listo", icono: "repuestos", texto: "Entregas sin confirmar", n: sinConfirmar.length, detalle: `de ${plural(entregas.length, "envío", "envíos")}`, clave: "entregas" },
    ].map((e) => ({ ...e, datos: `data-grupo-traslado="${e.clave}"`, activa: e.clave === grupo })), "Traslados")}
    <section class="panel">
      ${contenido}
    </section>`;

  $("#vista").querySelectorAll("[data-grupo-traslado]").forEach((b) =>
    b.addEventListener("click", () => { estado.grupoTraslado = b.dataset.grupoTraslado; pintarTraslados(); }));
  $("#vista").querySelectorAll("[data-estado-traslado]").forEach((b) =>
    b.addEventListener("click", () => { estado.estadoTraslado = b.dataset.estadoTraslado; pintarTraslados(); }));
  $("#vista").querySelectorAll("[data-cancelar-tarea]").forEach((b) => b.addEventListener("click", async () => {
    const seguro = await confirmar({ titulo: "¿Cancelar el traslado?", texto: "Se quitará de la bandeja de los auxiliares.", boton: "Cancelar traslado" });
    if (seguro && (await intentar(() => api(`/tareas/${b.dataset.cancelarTarea}`, { metodo: "DELETE" })))) {
      aviso("Traslado cancelado");
      await refrescar();
    }
  }));
}

// ===================== Proveedores y pedidos de producto nuevo =====================
const ESTADOS_PEDIDO = {
  pedido: { nombre: "Pedido", clase: "insignia-baja", icono: "documento" },
  en_camino: { nombre: "En camino", clase: "insignia-premium", icono: "camion" },
  recibido: { nombre: "Recibido", clase: "insignia-ok", icono: "check" },
};
const esAdmin = () => estado.yo?.rol === "administrador";
const insigniaPedido = (e) => `<span class="insignia ${ESTADOS_PEDIDO[e].clase}">${icono(ESTADOS_PEDIDO[e].icono)}${ESTADOS_PEDIDO[e].nombre}</span>`;

/** Abre el programa de correo con el mensaje para el proveedor (y el correo del taller en copia). */
async function abrirCorreo(pedidoId, motivo, danoId) {
  const correo = await intentar(() => api(`/pedidos/${pedidoId}/correo?motivo=${motivo}${danoId ? `&dano_id=${danoId}` : ""}`));
  if (!correo) return;
  if (!correo.para) aviso("Ese proveedor no tiene correo: agréguelo en la estación «Proveedores»", "error");
  location.href = correo.enlace;
}

function lineaPedido(p) {
  const paso = (clave, titulo, fechaTexto) => {
    const orden = ["pedido", "en_camino", "recibido"];
    const hecho = orden.indexOf(p.estado) >= orden.indexOf(clave);
    return `<li class="${hecho ? "hecho" : ""} ${p.estado === clave ? "actual" : ""}"><span class="punto"></span><strong>${titulo}</strong><span>${fechaTexto ?? "—"}</span></li>`;
  };
  return `<ol class="linea-pedido">
    ${paso("pedido", "Pedido", fechaHora(p.fecha))}
    ${paso("en_camino", "En camino", p.fecha_envio ? `salió ${fechaHora(p.fecha_envio)}` : null)}
    ${paso("recibido", "Recibido", p.fecha_recibido ? fechaHora(p.fecha_recibido) : p.fecha_estimada ? `llega ~ ${fecha(p.fecha_estimada)}` : null)}
  </ol>`;
}

/** Línea corta de un pedido: código, proveedor, estado, fecha y total (o cuántos productos). */
const cabezaPedido = (p, conTotal) => `<strong class="mono">${esc(p.codigo)}</strong>
  <span class="titulo-plegable">${esc(p.proveedor)}</span>${insigniaPedido(p.estado)}
  ${conTotal && p.factura_en && !p.pagado ? `<span class="insignia insignia-peligro">Por pagar</span>` : ""}${conTotal && p.pagado ? `<span class="insignia insignia-ok">${icono("check")}Pagado</span>` : ""}
  <span class="texto-tenue fecha-plegable">${fechaHora(p.fecha)}</span>
  ${conTotal ? `<strong class="monto-plegable">${dinero(p.total)}${p.factura_en ? "" : " + factura"}</strong>`
    : `<span class="texto-tenue">${plural(p.productos.length, "producto", "productos")}</span>`}`;

function tarjetaPedido(p) {
  const acciones = [];
  if (!p.factura_en) acciones.push(`<button type="button" class="boton boton-secundario boton-chico" data-factura-pedido="${p.id}">${icono("documento")} Factura del proveedor</button>`);
  else if (!p.pagado) acciones.push(`<button type="button" class="boton boton-primario boton-chico" data-pagar-pedido="${p.id}">${icono("dinero")} Pagar</button>`);
  if (p.estado === "pedido") {
    acciones.push(`<button type="button" class="boton boton-secundario boton-chico" data-correo-pedido="${p.id}" data-motivo="pedido">${icono("correo")} Enviar por correo</button>`);
    acciones.push(`<button type="button" class="boton boton-primario boton-chico" data-en-camino="${p.id}">${icono("camion")} Marcar en camino</button>`);
    if (!p.pagado) acciones.push(`<button type="button" class="boton boton-peligro boton-chico" data-cancelar-pedido="${p.id}">${icono("cerrar")} Cancelar</button>`);
  } else if (p.estado === "en_camino") {
    acciones.push(`<button type="button" class="boton boton-secundario boton-chico" data-en-camino="${p.id}">${icono("editar")} Datos del envío</button>`);
    acciones.push(esAdmin()
      ? `<button type="button" class="boton boton-primario boton-chico" data-recibir-pedido="${p.id}">${icono("check")} Recibido</button>`
      : `<span class="texto-tenue para-quien">La administración confirma la llegada</span>`);
  } else {
    acciones.push(`<button type="button" class="boton boton-secundario boton-chico" data-correo-pedido="${p.id}" data-motivo="recibido">${icono("correo")} Avisar que llegó</button>`);
    if (esAdmin()) acciones.push(`<button type="button" class="boton boton-peligro boton-chico" data-dano-pedido="${p.id}">${icono("alerta")} Reportar daño</button>`);
  }
  acciones.push(botonPdf(`/pedidos/${p.id}/pdf`, "Pedido"));
  if (p.pagado) {
    acciones.push(botonPdf(`/pedidos/${p.id}/comprobante-pago`, "Pago"));
    acciones.push(`<button type="button" class="boton boton-primario boton-chico" data-imprimir="/pedidos/${p.id}/comprobante-pago">${icono("imprimir")} Imprimir comprobante</button>`);
  }
  return plegable(`pedido|${p.id}`, `tarjeta-pedido estado-${p.estado}`, cabezaPedido(p, true), `
      ${lineaPedido(p)}
      ${tablaFactura(p)}
      ${envioPedido(p)}
      ${p.danos.length ? `<ul class="danos-pedido">${p.danos.map((n) => `
        <li>${icono("alerta")}<span><strong>${esc(n.numero)}</strong> · ${esc(n.producto)} × ${n.cantidad} · «${esc(n.descripcion)}»</span>
          ${botonPdf(`/danos/${n.id}/pdf`)}
          <button type="button" class="boton boton-secundario boton-chico" data-correo-pedido="${p.id}" data-motivo="dano" data-dano="${n.id}">${icono("correo")} Enviar reporte</button></li>`).join("")}</ul>` : ""}
      ${p.pagado ? `<div class="pago-pedido">${icono("check")}<span><strong>Pagado</strong> · Dinero de la empresa · ${fechaHora(p.fecha_pago)}</span></div>` : ""}
      ${p.notas ? `<span class="texto-tenue">${esc(p.notas)}</span>` : ""}
      <div class="acciones-tarjeta">${acciones.join("")}</div>`);
}

/**
 * Producto por producto con su tanda, costo y total, y abajo el total a pagar.
 * Con «editable» la tanda y el costo se escriben (una sola vez, desde la factura del proveedor).
 */
function tablaFactura(p, editable = false) {
  const filas = p.productos.map((d) => {
    const escribe = editable && !(d.tanda && d.costo_unitario);
    return `<tr data-detalle="${d.id}" data-cantidad="${d.cantidad}" data-costo="${d.costo_unitario ?? ""}" ${escribe ? "data-escribe" : ""}>
    <td><div class="celda-doble"><strong>${esc(d.producto)}</strong><span class="mono">${esc(d.codigo)}</span></div>
      ${!d.repuesto_id ? `<span class="insignia insignia-lujo">Nuevo</span>` : ""}${d.danados ? `<span class="insignia insignia-peligro">${d.danados} dañados</span>` : ""}</td>
    <td class="numero">${d.cantidad}</td>
    <td>${escribe ? `<input data-f="tanda" maxlength="40" aria-label="Tanda de ${esc(d.producto)}" />` : `<span class="mono">${esc(d.tanda ?? "—")}</span>`}</td>
    <td class="numero">${escribe ? `<input data-f="costo_unitario" type="number" min="0.01" step="any" aria-label="Costo unitario de ${esc(d.producto)}" />` : d.costo_unitario ? dinero(d.costo_unitario) : "—"}</td>
    <td class="numero"><strong data-f="total">${d.costo_unitario ? dinero(d.total) : "—"}</strong></td>
  </tr>`;
  }).join("");
  return `<div class="factura-pedido ${editable ? "editable" : ""}"><table>
    <thead><tr><th>Producto</th><th class="numero">Cant.</th><th>Tanda</th><th class="numero">Costo unit.</th><th class="numero">Total</th></tr></thead>
    <tbody>${filas}</tbody></table>
    <div class="total-pagar"><span>Total a pagar</span><strong data-f="gran-total">${p.factura_en || editable ? dinero(p.total) : `${dinero(p.total)} + factura`}</strong></div></div>`;
}

/** Conecta la tabla editable: total de cada producto y total a pagar mientras se escribe; devuelve cómo leerla. */
function conectarFactura(raiz) {
  const tabla = $(".factura-pedido.editable", raiz);
  if (!tabla) return () => null;
  const todas = [...tabla.querySelectorAll("tr[data-detalle]")];
  const filas = todas.filter((fila) => fila.hasAttribute("data-escribe"));
  const recalcular = () => {
    let total = 0;
    for (const fila of todas) {
      const costo = fila.hasAttribute("data-escribe") ? Number(fila.querySelector('[data-f="costo_unitario"]').value) || 0 : Number(fila.dataset.costo) || 0;
      const subtotal = costo * Number(fila.dataset.cantidad);
      total += subtotal;
      fila.querySelector('[data-f="total"]').textContent = costo ? dinero(subtotal) : "—";
    }
    tabla.querySelector('[data-f="gran-total"]').textContent = dinero(total);
  };
  tabla.addEventListener("input", recalcular);
  recalcular();
  // null: no se llenó nada; si se llenó algo, tiene que estar todo
  return () => {
    const productos = filas.map((fila) => ({
      detalle_id: Number(fila.dataset.detalle),
      tanda: fila.querySelector('[data-f="tanda"]').value.trim(),
      costo_unitario: Number(fila.querySelector('[data-f="costo_unitario"]').value) || 0,
    }));
    if (productos.every((d) => !d.tanda && !d.costo_unitario)) return null;
    if (productos.some((d) => !d.tanda || d.costo_unitario <= 0)) throw new Error("Complete la tanda y el costo de todos los productos, como vienen en la factura");
    return productos;
  };
}

function filaProductoPedido() {
  const opciones = estado.datos.repuestos.map((r) => `<option value="${r.id}" data-codigo="${esc(r.codigo ?? "")}" data-tanda="${esc(r.tanda ?? "")}" data-costo="${r.costo ?? ""}">${esc(r.nombre)} · hay ${r.existencia}</option>`).join("");
  const dato = (clave, etiqueta) => `<div><span>${etiqueta}</span><strong class="mono" data-p="${clave}">—</strong></div>`;
  return `<div class="fila-producto">
    <div class="campo"><label>Producto</label><select data-c="repuesto_id" required><option value="">Seleccione…</option><option value="nuevo">Producto nuevo…</option>${opciones}</select></div>
    <div class="campo"><label>Cantidad</label><input data-c="cantidad" type="number" min="1" max="10000" step="1" value="1" required /></div>
    <div class="campo solo-nuevo"><label>Nombre del producto</label><input data-c="producto" minlength="2" maxlength="100" /></div>
    <div class="campo solo-nuevo"><label>Precio de venta (L)</label><input data-c="precio_venta" type="number" min="1" step="any" /></div>
    <div class="datos-proveedor" title="Datos del proveedor: no se cambian">${icono("candado")}
      ${dato("codigo", "Código")}${dato("tanda", "Tanda")}${dato("costo", "Costo unit.")}${dato("total", "Total")}</div>
    <button type="button" class="boton boton-icono peligro quitar-producto" aria-label="Quitar producto" title="Quitar producto">${icono("borrar")}</button>
  </div>`;
}

function formularioPedido(proveedorId) {
  const proveedores = estado.datos.proveedores.filter((p) => p.activo);
  if (!proveedores.length) {
    aviso("Primero registre un proveedor activo", "error");
    return;
  }
  abrirDialogo(`
    <form id="formulario-pedido" novalidate>
      ${encabezadoDialogo("Nuevo pedido a proveedor", "")}
      <div class="dialogo-cuerpo">
        <div class="rejilla-campos">
          <div class="campo completo"><label for="pedido-proveedor">Proveedor</label>
            <select id="pedido-proveedor" required><option value="">Seleccione…</option>
              ${proveedores.map((p) => `<option value="${p.id}" ${p.id === proveedorId ? "selected" : ""}>${esc(p.nombre)}${p.productos ? ` · ${esc(p.productos)}` : ""}</option>`).join("")}</select></div>
          <div class="campo completo"><label for="pedido-notas">Notas</label><input id="pedido-notas" maxlength="300" placeholder="Ejemplo: urgente para la próxima semana" /></div>
        </div>
        <h3 class="seccion-titulo">Productos</h3>
        <div id="productos-pedido">${filaProductoPedido()}</div>
        <button type="button" class="boton boton-secundario boton-chico" id="agregar-producto">${icono("mas")} Agregar producto</button>
        <div class="total-pagar total-pedido-nuevo"><span>Total a pagar</span><div><small id="pedido-por-confirmar"></small><strong id="pedido-total">${dinero(0)}</strong></div></div>
        <div id="pago-pedido-nuevo" class="pago-empresa">${icono("dinero")}<span>Se paga con el</span><strong>dinero de la empresa</strong></div>
        <p class="mensaje-error" id="error-pedido" aria-live="polite"></p>
      </div>
      <div class="dialogo-pie">
        <button type="button" class="boton boton-secundario" data-cerrar>Cancelar</button>
        <button type="submit" class="boton boton-primario" id="boton-pedido">${icono("documento")} Hacer pedido</button>
      </div>
    </form>`, (raiz) => {
    const lista = $("#productos-pedido", raiz);
    const cajaPago = $("#pago-pedido-nuevo", raiz);
    let sePaga = false;
    // Los datos del proveedor salen solos del almacén: código, tanda, costo y el total de cada producto
    const recalcular = () => {
      let total = 0;
      let sinCosto = 0;
      for (const fila of lista.children) {
        const select = fila.querySelector('[data-c="repuesto_id"]');
        const opcion = select.value && select.value !== "nuevo" ? select.selectedOptions[0].dataset : null;
        const cantidad = Number(fila.querySelector('[data-c="cantidad"]').value) || 0;
        const costo = Number(opcion?.costo) || 0;
        total += costo * cantidad;
        if (select.value && !(costo && opcion?.tanda)) sinCosto += 1;
        const pon = (clave, texto) => { fila.querySelector(`[data-p="${clave}"]`).textContent = texto; };
        const espera = select.value === "nuevo" ? "En la factura" : "—";
        pon("codigo", select.value === "nuevo" ? "Se asigna solo" : opcion?.codigo || "—");
        pon("tanda", opcion?.tanda || espera);
        pon("costo", costo ? dinero(costo) : espera);
        pon("total", costo ? dinero(costo * cantidad) : "—");
        fila.querySelector(".datos-proveedor").classList.toggle("lleno", Boolean(costo));
      }
      $("#pedido-total", raiz).textContent = dinero(total);
      $("#pedido-por-confirmar", raiz).textContent = sinCosto ? `+ ${plural(sinCosto, "producto", "productos")} con la factura` : "";
      // Se paga al encargarlo con el dinero de la empresa; con productos nuevos, el pago espera la factura
      sePaga = total > 0 && !sinCosto;
      cajaPago.hidden = !sePaga;
      const boton = $("#boton-pedido", raiz);
      boton.innerHTML = `${icono(sePaga ? "dinero" : "documento")} ${sePaga ? `Pagar ${dinero(total)} y hacer pedido` : "Hacer pedido"}`;
    };
    lista.addEventListener("input", recalcular);
    lista.addEventListener("change", recalcular);
    const conectar = (fila) => {
      const select = fila.querySelector('[data-c="repuesto_id"]');
      const sincronizar = () => {
        const nuevo = select.value === "nuevo";
        fila.querySelectorAll(".solo-nuevo").forEach((caja) => {
          caja.hidden = !nuevo;
          const control = caja.querySelector("input");
          control.disabled = !nuevo;
          control.required = nuevo;
        });
      };
      select.addEventListener("change", sincronizar);
      sincronizar();
      fila.querySelector(".quitar-producto").addEventListener("click", () => {
        if (lista.children.length > 1) { fila.remove(); recalcular(); }
        else aviso("El pedido necesita al menos un producto", "error");
      });
    };
    conectar(lista.firstElementChild);
    $("#agregar-producto", raiz).addEventListener("click", () => {
      lista.insertAdjacentHTML("beforeend", filaProductoPedido());
      conectar(lista.lastElementChild);
      recalcular();
    });
    const formulario = $("#formulario-pedido", raiz);
    formulario.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const error = $("#error-pedido", raiz);
      error.textContent = "";
      if (!formularioValido(formulario, error)) return;
      const productos = [...lista.children].map((fila) => {
        const valor = (c) => fila.querySelector(`[data-c="${c}"]`).value.trim();
        const numero = (c) => (valor(c) ? Number(valor(c)) : null);
        const nuevo = valor("repuesto_id") === "nuevo";
        return {
          repuesto_id: nuevo ? null : Number(valor("repuesto_id")), producto: nuevo ? valor("producto") : null,
          cantidad: numero("cantidad"), precio_venta: nuevo ? numero("precio_venta") : null,
        };
      });
      const boton = formulario.querySelector("[type=submit]");
      boton.disabled = true;
      try {
        const pedido = await api("/pedidos", { metodo: "POST", datos: {
          proveedor_id: Number($("#pedido-proveedor", raiz).value), notas: $("#pedido-notas", raiz).value.trim() || null, productos,
        } });
        dialogo.close();
        aviso(`Pedido ${pedido.codigo} ${pedido.pagado ? "pagado y " : ""}guardado. Envíelo al proveedor con «Enviar por correo»`);
        estado.pestanaProveedores = "curso";
        await refrescar();
        if (pedido.pagado) preguntarImprimirComprobante(pedido);
      } catch (e) {
        if (!(e instanceof ErrorSilencioso)) error.textContent = e.message;
      } finally {
        boton.disabled = false;
      }
    });
  });
}

/**
 * Diálogo del despacho: cuándo llega (si «enCamino») y la factura del proveedor.
 * El transporte (camión, conductor) lo maneja el proveedor y no se anota aquí.
 * La tanda y el costo se escriben una sola vez; después la tabla queda solo para ver.
 */
function dialogoFactura(p, enCamino) {
  const cerrada = Boolean(p.factura_en);
  const campo = (id, etiqueta, atributos = "", valor = p[id]) =>
    `<div class="campo"><label for="f-${id}">${etiqueta}</label><input id="f-${id}" data-e="${id}" ${atributos} value="${esc(valor ?? "")}" /></div>`;
  abrirDialogo(`
    <form id="formulario-factura" class="dialogo-ancho" novalidate>
      ${encabezadoDialogo(enCamino ? `${p.codigo} en camino` : `Factura de ${p.codigo}`, esc(p.proveedor))}
      <div class="dialogo-cuerpo">
        ${enCamino ? `<h3 class="seccion-titulo">${icono("calendario")} Envío</h3>
        <div class="rejilla-campos">
          ${campo("fecha_estimada", "Llegada estimada", `type="date" min="${hoy()}"`)}
        </div>` : ""}
        <h3 class="seccion-titulo">${icono(cerrada ? "candado" : "documento")} Factura del proveedor</h3>
        <div class="rejilla-campos">${campo("factura_proveedor", "Número de factura o guía", `maxlength="40" ${cerrada ? "readonly" : ""}`)}</div>
        ${tablaFactura(p, !cerrada)}
        <p class="mensaje-error" id="error-factura" aria-live="polite"></p>
      </div>
      <div class="dialogo-pie">
        <button type="button" class="boton boton-secundario" data-cerrar>Cancelar</button>
        <button type="submit" class="boton boton-primario">${icono(enCamino ? "camion" : "check")} ${enCamino ? "Guardar: va en camino" : "Guardar factura"}</button>
      </div>
    </form>`, (raiz) => {
    const leerFactura = conectarFactura(raiz);
    const formulario = $("#formulario-factura", raiz);
    formulario.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const error = $("#error-factura", raiz);
      error.textContent = "";
      if (!formularioValido(formulario, error)) return;
      const datos = {};
      formulario.querySelectorAll("[data-e]").forEach((c) => { datos[c.dataset.e] = c.value.trim() || null; });
      const boton = formulario.querySelector("[type=submit]");
      boton.disabled = true;
      try {
        datos.productos = leerFactura();
        if (!enCamino && !datos.productos) throw new Error("Escriba la tanda y el costo de cada producto nuevo");
        const resultado = await api(`/pedidos/${p.id}/${enCamino ? "en-camino" : "factura"}`, { metodo: "POST", datos });
        dialogo.close();
        const recienPagado = resultado.pagado && !p.pagado;
        aviso(enCamino ? `${p.codigo} va en camino al taller${recienPagado ? " y quedó pagado" : ""}`
          : `Factura de ${p.codigo} guardada${recienPagado ? " y pagada" : ""}`);
        await refrescar();
        if (recienPagado) preguntarImprimirComprobante(resultado);
      } catch (e) {
        if (!(e instanceof ErrorSilencioso)) error.textContent = e.message;
      } finally {
        boton.disabled = false;
      }
    });
  });
}

const formularioEnCamino = (p) => dialogoFactura(p, true);

/** Cuándo llega el pedido y su factura o guía, sin datos del transporte (eso es del proveedor). */
function envioPedido(p) {
  if (p.estado !== "en_camino" || !(p.fecha_estimada || p.factura_proveedor)) return "";
  const partes = [p.fecha_estimada ? `Llega el ${fecha(p.fecha_estimada)}` : "", p.factura_proveedor ? `Factura ${esc(p.factura_proveedor)}` : ""].filter(Boolean);
  return `<div class="envio-pedido">${icono("calendario")}<span>${partes.join(" · ")}</span></div>`;
}

async function formularioPagoPedido(p) {
  const seguro = await confirmar({ titulo: `¿Pagar ${p.codigo}?`, texto: `${p.proveedor} · ${dinero(p.total)} con el dinero de la empresa`,
    boton: `Pagar ${dinero(p.total)}`, clase: "boton-primario" });
  if (!seguro) return;
  const pagado = await intentar(() => api(`/pedidos/${p.id}/pago`, { metodo: "POST" }));
  if (!pagado) return;
  await refrescar();
  preguntarImprimirComprobante(pagado);
}

/** Después de pagar un pedido: ¿se imprime el comprobante? Sí o no (queda guardado en el pedido de todos modos). */
async function preguntarImprimirComprobante(pagado) {
  const respuesta = await preguntar(`
    <div class="dialogo-encabezado"><div><h2>${esc(pagado.codigo)} pagado</h2><p>${esc(pagado.proveedor)} · ${dinero(pagado.total)}</p></div></div>
    <div class="dialogo-cuerpo">
      <p><strong>¿Imprimir el comprobante de pago?</strong></p>
      <div class="firma-pedido">${icono("editar")}<div><strong>${esc(pagado.creado_por_nombre ?? pagado.creado_por ?? "")}</strong><span>Firma en el comprobante</span></div></div>
    </div>
    <div class="dialogo-pie">
      <button type="button" class="boton boton-secundario" data-respuesta="no">No</button>
      <button type="button" class="boton boton-primario" data-respuesta="si">${icono("imprimir")} Sí, imprimir</button>
    </div>`);
  if (respuesta === "si") imprimirPdf(`/pedidos/${pagado.id}/comprobante-pago`);
}

function formularioDano(p) {
  const productos = p.productos.filter((d) => d.cantidad > d.danados);
  abrirFormulario({
    titulo: `Producto dañado · ${p.codigo}`,
    subtitulo: "Se descuenta del almacén",
    campos: [
      {
        nombre: "detalle_id", etiqueta: "Producto", tipo: "select", requerido: true, completo: true,
        opciones: productos.map((d) => ({ valor: d.id, texto: `${d.producto} · código ${d.codigo}${d.tanda ? ` · tanda ${d.tanda}` : ""} · ${d.cantidad - d.danados} sin reportar` })),
      },
      { nombre: "cantidad", etiqueta: "Cantidad dañada", tipo: "number", requerido: true, min: 1, paso: 1, porDefecto: 1 },
      { nombre: "descripcion", etiqueta: "Qué pasó", tipo: "textarea", requerido: true, minlength: 5, maxlength: 500, completo: true,
        ayuda: "Por ejemplo: llegaron rotos, abiertos, mojados o con otra referencia" },
    ],
    textoBoton: "Reportar daño",
    enviar: async (datos) => {
      await api(`/pedidos/${p.id}/danos`, { metodo: "POST", datos });
      aviso("Daño reportado y descontado del almacén. Avise al proveedor con «Enviar reporte»");
    },
  });
}

function formularioProveedor(proveedor) {
  abrirFormulario({
    titulo: proveedor ? `Editar ${proveedor.nombre}` : "Nuevo proveedor",
    subtitulo: "",
    campos: [
      { nombre: "nombre", etiqueta: "Nombre", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "contacto", etiqueta: "Persona de contacto", maxlength: 100 },
      { nombre: "correo", etiqueta: "Correo", tipo: "email", maxlength: 100 },
      { nombre: "telefono", etiqueta: "Teléfono", tipo: "tel", maxlength: 20 },
      { nombre: "direccion", etiqueta: "Dirección", maxlength: 200 },
      { nombre: "productos", etiqueta: "Qué vende", maxlength: 200, completo: true, ayuda: "Ejemplo: filtros, aceites y lubricantes" },
      { nombre: "activo", etiqueta: "Activo (se le pueden hacer pedidos)", tipo: "checkbox", porDefecto: true, completo: true },
    ],
    valores: proveedor ?? {},
    textoBoton: proveedor ? "Guardar cambios" : "Crear proveedor",
    enviar: async (datos) => {
      await api(proveedor ? `/proveedores/${proveedor.id}` : "/proveedores", { metodo: proveedor ? "PUT" : "POST", datos });
      aviso(proveedor ? "Proveedor actualizado" : "Proveedor creado");
    },
  });
}

function pintarProveedores() {
  const { proveedores, pedidos } = estado.datos;
  const pestana = estado.pestanaProveedores ?? "curso";
  const termino = (estado.buscarPedidos ?? "").trim().toLowerCase();
  const enCurso = pedidos.filter((p) => p.estado !== "recibido");
  const mesActual = hoy().slice(0, 7);
  const danados = pedidos.reduce((total, p) => total + p.danos.reduce((t, n) => t + n.cantidad, 0), 0);
  const porPagar = pedidos.filter((p) => p.factura_en && !p.pagado).length;
  const historial = pedidos.filter((p) => !termino || `${p.codigo} ${p.proveedor} ${p.factura_proveedor ?? ""} ${p.productos.map((d) => `${d.producto} ${d.codigo} ${d.tanda ?? ""}`).join(" ")}`.toLowerCase().includes(termino));
  let contenido;
  if (pestana === "curso") {
    contenido = enCurso.length ? porAnioYMes("pedidos-curso", enCurso, {
        nombres: ["pedido", "pedidos"], pendiente: (p) => Boolean(p.factura_en) && !p.pagado,
        total: (items) => dinero(items.reduce((suma, p) => suma + (p.total || 0), 0)),
        contenido: (items) => `<div class="rejilla-tareas">${items.map(tarjetaPedido).join("")}</div>` })
      : `<div class="vacio">${icono("camion")}<strong>No hay pedidos en curso</strong></div>`;
  } else if (pestana === "historial") {
    contenido = `
      <div class="barra-herramientas"><label class="buscador">${icono("buscar")}
        <input id="buscar-pedidos" type="search" placeholder="Buscar por código, proveedor, producto, tanda…" value="${esc(estado.buscarPedidos ?? "")}" aria-label="Buscar pedidos" autocomplete="off" /></label>
        <span class="conteo">${plural(historial.length, "pedido", "pedidos")}</span></div>
      ${historial.length ? porAnioYMes("pedidos", historial, {
        nombres: ["pedido", "pedidos"], buscando: Boolean(termino),
        total: (items) => dinero(items.reduce((suma, p) => suma + (p.total || 0), 0)),
        extra: (periodo) => periodo.length === 7 ? `<button type="button" class="boton boton-secundario boton-chico" data-pdf-descargar="/compras/${periodo}/xlsx" data-nombre="compras-${periodo}.xlsx">${icono("excel")} Excel</button>` : "",
        contenido: (items) => `<div class="rejilla-tareas">${items.map(tarjetaPedido).join("")}</div>` })
        : `<div class="vacio">${icono("buscar")}<strong>Sin resultados</strong><span>Pruebe con otras letras.</span></div>`}`;
  } else {
    contenido = proveedores.length ? `<div class="tabla-contenedor"><table>
      <thead><tr><th>Proveedor</th><th>Contacto</th><th>Qué vende</th><th class="numero">Pedidos</th><th>Estado</th><th></th></tr></thead>
      <tbody>${proveedores.map((p) => `<tr>
        <td><div class="celda-doble"><strong>${esc(p.nombre)}</strong><span>${esc(p.direccion || "—")}</span></div></td>
        <td><div class="celda-doble"><strong>${esc(p.contacto || "—")}</strong><span>${esc(p.correo || "Sin correo")} · <span class="mono">${esc(p.telefono || "—")}</span></span></div></td>
        <td>${esc(p.productos || "—")}</td>
        <td class="numero">${p.pedidos}${p.en_camino ? ` <span class="insignia insignia-premium">${p.en_camino} en camino</span>` : ""}</td>
        <td>${p.activo ? `<span class="insignia insignia-ok">Activo</span>` : `<span class="insignia insignia-neutra">Inactivo</span>`}</td>
        <td class="acciones-fila">
          ${p.activo ? `<button type="button" class="boton boton-secundario boton-chico" data-pedir="${p.id}">${icono("mas")} Pedir</button>` : ""}
          <button type="button" class="boton boton-icono" data-editar-proveedor="${p.id}" aria-label="Editar proveedor">${icono("editar")}</button>
          ${esAdmin() ? `<button type="button" class="boton boton-icono peligro" data-eliminar-proveedor="${p.id}" aria-label="Eliminar proveedor">${icono("borrar")}</button>` : ""}
        </td></tr>`).join("")}</tbody></table></div>`
      : `<div class="vacio">${icono("fabrica")}<strong>Sin proveedores</strong></div>`;
  }
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "recibido", icono: "camion", texto: "Pedidos en curso", n: enCurso.length, detalle: `${pedidos.filter((p) => p.estado === "en_camino").length} en camino · ${pedidos.filter((p) => p.estado === "pedido").length} sin despachar`, clave: "curso" },
      { tono: "listo", icono: "reloj", texto: "Historial de pedidos", n: pedidos.length, detalle: `${plural(pedidos.filter((p) => p.fecha_recibido?.startsWith(mesActual)).length, "recibido", "recibidos")} este mes${porPagar ? ` · ${porPagar} por pagar` : ""}${danados ? ` · ${plural(danados, "dañado", "dañados")}` : ""}`, clave: "historial" },
      { tono: "turquesa", icono: "fabrica", texto: "Proveedores", n: proveedores.length, detalle: plural(proveedores.filter((p) => p.activo).length, "activo", "activos"), clave: "proveedores" },
    ].map((e) => ({ ...e, datos: `data-pestana-proveedor="${e.clave}"`, activa: e.clave === pestana })), "Proveedores y pedidos")}
    <section class="panel">
      ${pestana === "proveedores" ? `<div class="panel-encabezado"><h2>Proveedores</h2><button type="button" class="boton boton-primario boton-chico" id="nuevo-proveedor">${icono("mas")} Nuevo proveedor</button></div>` : ""}
      ${contenido}
    </section>`;

  const vista = $("#vista");
  vista.querySelectorAll("[data-pestana-proveedor]").forEach((b) =>
    b.addEventListener("click", () => { estado.pestanaProveedores = b.dataset.pestanaProveedor; pintarProveedores(); }));
  $("#nuevo-proveedor")?.addEventListener("click", () => formularioProveedor());
  const buscar = $("#buscar-pedidos");
  buscar?.addEventListener("input", () => {
    estado.buscarPedidos = buscar.value;
    const posicion = buscar.selectionStart;
    pintarProveedores();
    const nuevo = $("#buscar-pedidos");
    nuevo.focus();
    nuevo.setSelectionRange(posicion, posicion);
  });
  const pedidoDe = (b, clave) => porId(pedidos, Number(b.dataset[clave]));
  vista.querySelectorAll("[data-pedir]").forEach((b) => b.addEventListener("click", () => formularioPedido(Number(b.dataset.pedir))));
  vista.querySelectorAll("[data-editar-proveedor]").forEach((b) =>
    b.addEventListener("click", () => formularioProveedor(porId(proveedores, Number(b.dataset.editarProveedor)))));
  vista.querySelectorAll("[data-eliminar-proveedor]").forEach((b) => b.addEventListener("click", async () => {
    const proveedor = porId(proveedores, Number(b.dataset.eliminarProveedor));
    const seguro = await confirmar({ titulo: "¿Eliminar el proveedor?", texto: `Se eliminará «${proveedor.nombre}». Si ya tiene pedidos, mejor márquelo como inactivo.` });
    if (seguro && (await intentar(() => api(`/proveedores/${proveedor.id}`, { metodo: "DELETE" })))) {
      aviso("Proveedor eliminado");
      await refrescar();
    }
  }));
  vista.querySelectorAll("[data-correo-pedido]").forEach((b) =>
    b.addEventListener("click", () => abrirCorreo(Number(b.dataset.correoPedido), b.dataset.motivo, b.dataset.dano)));
  vista.querySelectorAll("[data-en-camino]").forEach((b) => b.addEventListener("click", () => formularioEnCamino(pedidoDe(b, "enCamino"))));
  vista.querySelectorAll("[data-dano-pedido]").forEach((b) => b.addEventListener("click", () => formularioDano(pedidoDe(b, "danoPedido"))));
  vista.querySelectorAll("[data-factura-pedido]").forEach((b) => b.addEventListener("click", () => dialogoFactura(pedidoDe(b, "facturaPedido"), false)));
  vista.querySelectorAll("[data-pagar-pedido]").forEach((b) => b.addEventListener("click", () => formularioPagoPedido(pedidoDe(b, "pagarPedido"))));
  vista.querySelectorAll("[data-cancelar-pedido]").forEach((b) => b.addEventListener("click", async () => {
    const p = pedidoDe(b, "cancelarPedido");
    if (await confirmar({ titulo: `¿Cancelar ${p.codigo}?`, texto: "Se quitará del historial. Solo se puede mientras el proveedor no lo despache.", boton: "Cancelar pedido" })
        && (await intentar(() => api(`/pedidos/${p.id}`, { metodo: "DELETE" })))) {
      aviso("Pedido cancelado");
      await refrescar();
    }
  }));
  vista.querySelectorAll("[data-recibir-pedido]").forEach((b) => b.addEventListener("click", async () => {
    const p = pedidoDe(b, "recibirPedido");
    const seguro = await confirmar({ titulo: `¿Llegó ${p.codigo}?`, texto: "Los productos entran al almacén (los nuevos se crean). Después puede avisarle al proveedor y reportar lo que llegó dañado.", boton: "Sí, recibido" });
    if (seguro && (await intentar(() => api(`/pedidos/${p.id}/recibido`, { metodo: "POST" })))) {
      aviso(`${p.codigo} recibido: el producto ya está en el almacén. Avise al proveedor con «Avisar que llegó»`);
      estado.pestanaProveedores = "historial";
      await refrescar();
    }
  }));
}

// ===================== Administración =====================
function pintarAdministracion() {
  const { reportesTaller: reportes, entregas, tareas, comprobantes } = estado.datos;
  const pestana = estado.pestanaAdmin ?? "reportes";
  const termino = (estado.buscarAdmin ?? "").toLowerCase();
  const filtrados = reportes.filter((r) => `${r.id} ${r.titulo} ${r.descripcion} ${r.mecanico} ${r.sobre_mecanico ?? ""}`.toLowerCase().includes(termino));
  const avisosAyudantes = estado.datos.avisosAuxiliares;
  const cobrosFiltrados = comprobantes.filter((c) => `${c.numero} ${c.concepto} ${c.pagador} ${c.identidad ?? ""} ${c.nota}`.toLowerCase().includes(termino));

  let contenido;
  if (pestana === "reportes") {
    contenido = `
      <div class="barra-herramientas"><label class="buscador">${icono("buscar")}
        <input id="buscar-admin" type="search" placeholder="Buscar por número, título o mecánico…" value="${esc(estado.buscarAdmin ?? "")}" aria-label="Buscar reportes" /></label>
        <span class="conteo">${filtrados.length} de ${reportes.length}</span></div>
      ${filtrados.length ? porAnioYMes("admin-reportes", filtrados, {
        nombres: ["reporte", "reportes"], buscando: Boolean(termino),
        contenido: (items) => `<div class="tabla-contenedor"><table>
        <thead><tr><th>#</th><th>Enviado</th><th>Reporte</th><th>Tipo</th><th>Por</th><th>Estado</th><th></th></tr></thead>
        <tbody>${items.map((r) => `<tr>
          <td class="mono">${r.id}</td>
          <td class="sin-saltos">${fechaHora(r.fecha)}</td>
          <td class="col-descripcion"><div class="celda-doble"><strong>${esc(r.titulo)}</strong><span>${r.orden_id ? `Proyecto #${r.orden_id}` : "Sin proyecto"}${r.sobre_mecanico ? ` · sobre ${esc(r.sobre_mecanico)}` : ""}</span></div></td>
          <td>${r.tipo === "desempeno" ? `<span class="insignia insignia-lujo">${icono("estrella")}Del líder</span>` : `<span class="insignia insignia-neutra">${esc(TIPOS_REPORTE[r.tipo])}</span>`}</td>
          <td>${esc(r.mecanico)}</td>
          <td><span class="insignia ${r.estado === "resuelto" ? "insignia-ok" : "insignia-baja"}">${r.estado === "resuelto" ? "Resuelto" : "Abierto"}</span></td>
          <td class="acciones-fila">
            ${r.tiene_pdf ? `${botonPdf(`/reportes/${r.id}/pdf`, "Ver")}
            <button type="button" class="boton boton-icono" data-pdf-descargar="/reportes/${r.id}/pdf" data-nombre="reporte-${r.id}.pdf" aria-label="Descargar PDF" title="Descargar PDF">${icono("descargar")}</button>` : `<span class="texto-tenue">Sin copia</span>`}
          </td></tr>`).join("")}</tbody></table></div>` })
        : `<div class="vacio">${icono("documento")}<strong>${termino ? "Sin resultados" : "Todavía no hay reportes"}</strong></div>`}`;
  } else if (pestana === "comprobantes") {
    const nombreTipo = { pago: "Pago", anticipo: "Anticipo", venta: "Venta" };
    const claseTipo = { pago: "insignia-ok", anticipo: "insignia-premium", venta: "insignia-lujo" };
    contenido = `
      <div class="barra-herramientas"><label class="buscador">${icono("buscar")}
        <input id="buscar-admin" type="search" placeholder="Buscar por número, cliente, ID o nota…" value="${esc(estado.buscarAdmin ?? "")}" aria-label="Buscar facturas" /></label>
        <span class="conteo">${cobrosFiltrados.length} de ${comprobantes.length}</span></div>
      ${cobrosFiltrados.length ? porAnioYMes("admin-facturas", cobrosFiltrados, {
        nombres: ["factura", "facturas"], total: (items) => dinero(sumarMontos(items)), buscando: Boolean(termino),
        contenido: (items) => `<div class="tabla-contenedor"><table>
        <thead><tr><th>Factura</th><th>Fecha</th><th>Concepto</th><th>Pagó</th><th class="numero">Monto</th><th class="col-descripcion">Nota del sistema</th><th></th></tr></thead>
        <tbody>${items.map((c) => `<tr>
          <td><div class="celda-doble"><strong class="mono">${esc(c.numero)}</strong><span><span class="insignia ${claseTipo[c.tipo]}">${nombreTipo[c.tipo]}</span></span></div></td>
          <td class="sin-saltos">${fechaHora(c.fecha)}</td>
          <td>${esc(c.concepto)}</td>
          <td><div class="celda-doble"><strong>${esc(c.pagador ?? "—")}</strong><span class="mono">${esc(c.identidad ?? "")}</span></div></td>
          <td class="numero"><strong>${dinero(c.monto)}</strong></td>
          <td class="col-descripcion nota-sistema">${icono("documento")}<span>${esc(c.nota)}${c.registrado_por ? ` · registró ${esc(c.registrado_por)}` : ""}</span></td>
          <td class="acciones-fila">${botonPdf(c.pdf, "Ver")}
            <button type="button" class="boton boton-icono" data-pdf-descargar="${c.pdf}" data-nombre="factura-${c.numero}.pdf" aria-label="Descargar PDF" title="Descargar PDF">${icono("descargar")}</button></td>
        </tr>`).join("")}</tbody></table></div>` })
        : `<div class="vacio">${icono("dinero")}<strong>${termino ? "Sin resultados" : "Todavía no hay cobros"}</strong></div>`}`;
  } else if (pestana === "ayudantes") {
    const filas = (items) => `<ul class="lista">${items.map((a) => `
      <li class="reporte ${a.estado === "abierto" ? "no-leida" : ""}"><div class="reporte-arriba">
        <span class="insignia ${a.tipo === "reporte" ? "insignia-peligro" : "insignia-premium"}">${a.tipo === "reporte" ? "Reporte" : "Aviso"}</span>
        <span class="insignia ${a.estado === "visto" ? "insignia-ok" : "insignia-baja"}">${a.estado === "visto" ? "Visto" : "Nuevo"}</span></div>
        <strong>${esc(a.titulo)}</strong><p>${esc(a.descripcion)}</p>
        <div class="pie-reporte"><span class="texto-tenue">${esc(a.autor)} · ${fechaHora(a.fecha)}${a.pedido_id ? ` · pedido PED-${String(a.pedido_id).padStart(6, "0")}` : ""}</span>
          ${a.estado === "abierto" ? `<button type="button" class="boton boton-secundario boton-chico" data-visto-ayudante="${a.id}">${icono("check")} Marcar visto</button>` : ""}</div></li>`).join("")}</ul>`;
    const sinVer = avisosAyudantes.filter((a) => a.estado === "abierto");
    const vistos = avisosAyudantes.filter((a) => a.estado !== "abierto");
    contenido = avisosAyudantes.length ? `${sinVer.length ? filas(sinVer) : ""}${vistos.length ? porAnioYMes("admin-ayudantes", vistos, { nombres: ["reporte", "reportes"], contenido: filas }) : ""}`
      : `<div class="vacio">${icono("reporte")}<strong>Sin reportes de ayudantes</strong></div>`;
  } else if (pestana === "entregas") {
    contenido = tablaEntregas(entregas);
  } else {
    const hechas = tareas.filter((t) => t.estado === "realizada");
    contenido = hechas.length ? tareasHechas("admin-traslados", hechas)
      : `<div class="vacio">${icono("camion")}<strong>Sin tareas realizadas</strong></div>`;
  }

  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "reporte", texto: "Reportes", n: reportes.length, detalle: `${reportes.filter((r) => r.estado === "abierto").length} abiertos`, clave: "reportes" },
      { tono: "listo", icono: "dinero", texto: "Facturas", n: comprobantes.length, clave: "comprobantes" },
      { tono: "oro", icono: "perfil", texto: "De ayudantes", n: avisosAyudantes.length, detalle: `${avisosAyudantes.filter((a) => a.estado === "abierto").length} sin ver`, clave: "ayudantes" },
      { tono: entregas.some((e) => !e.recibida_en) ? "peligro" : "turquesa", icono: "repuestos", texto: "Entregas", n: entregas.length, detalle: `${entregas.filter((e) => !e.recibida_en).length} sin confirmar`, clave: "entregas" },
      { tono: "recibido", icono: "camion", texto: "Traslados hechos", n: tareas.filter((x) => x.estado === "realizada").length, detalle: `${tareas.filter((x) => x.estado !== "realizada").length} pendientes`, clave: "tareas" },
    ].map((e) => ({ ...e, datos: `data-pestana-admin="${e.clave}"`, activa: e.clave === pestana })), "Administración")}
    <section class="panel exportar">
      <div class="panel-encabezado"><h2>${icono("excel")} Hojas y listados</h2></div>
      <div class="botones-exportar">
        <button type="button" class="boton boton-secundario boton-chico" data-pdf-descargar="/reportes/excel" data-nombre="reportes.xlsx">${icono("excel")} Reportes en Excel</button>
        <button type="button" class="boton boton-secundario boton-chico" data-pdf="/reportes/listado.pdf">${icono("documento")} Reportes en PDF</button>
        <button type="button" class="boton boton-secundario boton-chico" data-pdf-descargar="/comprobantes/excel" data-nombre="cobros.xlsx">${icono("excel")} Cobros en Excel</button>
      </div>
    </section>
    <section class="panel">
      ${contenido}
    </section>`;

  $("#vista").querySelectorAll("[data-pestana-admin]").forEach((b) =>
    b.addEventListener("click", () => { estado.pestanaAdmin = b.dataset.pestanaAdmin; estado.buscarAdmin = ""; pintarAdministracion(); }));
  $("#vista").querySelectorAll("[data-visto-ayudante]").forEach((b) => b.addEventListener("click", async () => {
    if (await intentar(() => api(`/avisos-auxiliares/${b.dataset.vistoAyudante}/visto`, { metodo: "POST" }))) await refrescar();
  }));
  $("#buscar-admin")?.addEventListener("input", (e) => {
    estado.buscarAdmin = e.target.value;
    const posicion = e.target.selectionStart;
    pintarAdministracion();
    const nuevo = $("#buscar-admin");
    nuevo.focus();
    nuevo.setSelectionRange(posicion, posicion);
  });
}

// ===================== Área del auxiliar de operaciones y traslado =====================
const misTareas = () => estado.datos.tareas.filter((t) => t.asignado_a === estado.yo.id);

function pintarBandejaAuxiliar() {
  const nuevas = estado.datos.tareas.filter((t) => t.estado === "pendiente");
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "bandeja", texto: "Trabajos por recibir", n: nuevas.length },
      { tono: "recibido", icono: "correo", texto: "Mensajes nuevos", n: estado.datos.mensajes.filter((m) => m.direccion === "a_auxiliar" && !m.leido).length },
      { tono: "listo", icono: "camion", texto: "En curso", n: misTareas().filter((x) => x.estado === "aceptada").length, href: "#/trabajos" },
    ], "Bandeja")}
    <section class="panel">
      <div class="panel-encabezado"><h2>Trabajos por recibir <span class="conteo">${nuevas.length}</span></h2></div>
      ${nuevas.length ? porAnioYMes("bandeja-auxiliar", nuevas, { nombres: ["trabajo", "trabajos"],
        contenido: (items) => `<div class="rejilla-tareas">${items.map((t) => tarjetaTarea(t,
          `<span class="texto-tenue para-quien">${t.asignado_a ? "Asignada a usted" : "Para cualquier auxiliar"}</span>
           <button type="button" class="boton boton-primario boton-chico" data-aceptar-tarea="${t.id}">${icono("check")} Aceptar</button>`,
          { verAuxiliar: false })).join("")}</div>` })
        : `<div class="vacio">${icono("bandeja")}<strong>No hay trabajos nuevos</strong></div>`}
    </section>
    ${htmlMensajesDelAyudante()}`;
  conectarMensajesDelAyudante();
  $("#vista").querySelectorAll("[data-aceptar-tarea]").forEach((b) => b.addEventListener("click", async () => {
    b.disabled = true;
    const tarea = await intentar(() => api(`/auxiliar/tareas/${b.dataset.aceptarTarea}/aceptar`, { metodo: "POST" }));
    if (tarea) {
      aviso("Trabajo aceptado: lo encuentra en «Trabajos»");
      await refrescar();
    } else b.disabled = false;
  }));
}

function pintarTrabajosAuxiliar() {
  const enCurso = misTareas().filter((t) => t.estado === "aceptada");
  const hechas = misTareas().filter((t) => t.estado === "realizada");
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "camion", texto: "En curso", n: enCurso.length },
      { tono: "listo", icono: "check", texto: "Realizados", n: hechas.length },
    ], "Trabajos")}
    <section class="panel">
      <div class="panel-encabezado"><h2>En curso <span class="conteo">${enCurso.length}</span></h2></div>
      ${enCurso.length ? porAnioYMes("trabajos-curso", enCurso, { fechaDe: (t) => t.aceptada_en ?? t.fecha, nombres: ["trabajo", "trabajos"],
        contenido: (items) => `<div class="rejilla-tareas">${items.map((t) => tarjetaTarea(t,
          `<button type="button" class="boton boton-primario boton-chico" data-realizar-tarea="${t.id}">${icono("check")} Marcar realizado</button>`,
          { verAuxiliar: false })).join("")}</div>` })
        : `<div class="vacio">${icono("camion")}<strong>Sin trabajos en curso</strong></div>`}
    </section>
    <section class="panel">
      <div class="panel-encabezado"><h2>Realizados <span class="conteo">${hechas.length}</span></h2></div>
      ${hechas.length ? tareasHechas("mis-traslados", hechas, { verAuxiliar: false })
        : `<p class="vacio-chico">Sin trabajos realizados.</p>`}
    </section>`;
  $("#vista").querySelectorAll("[data-realizar-tarea]").forEach((b) => b.addEventListener("click", () => {
    const tarea = porId(estado.datos.tareas, Number(b.dataset.realizarTarea));
    abrirFormulario({
      titulo: "Marcar como realizado",
      subtitulo: tarea.titulo,
      campos: [{ nombre: "nota", etiqueta: "Nota (opcional)", tipo: "textarea", maxlength: 300, completo: true, ayuda: "Por ejemplo: a quién se lo entregó o dónde dejó el vehículo" }],
      textoBoton: "Realizado",
      enviar: async (datos) => {
        await api(`/auxiliar/tareas/${tarea.id}/realizada`, { metodo: "POST", datos });
        aviso(tarea.tipo === "recibir_producto" ? "Realizado: el producto ya entró al almacén" : "Trabajo marcado como realizado");
      },
    });
  }));
}


// Explicaciones que antes estaban en las pantallas: ahora solo viven en la ayuda
AYUDA_PERSONAL.puntuaciones.pasos.push("En «Historial» vea todas las puntuaciones: a quién, en qué proyecto, por qué y cuántos créditos. Fíltrelas o búsquelas por mecánico, placa o motivo.");
AYUDA_PERSONAL.puntuaciones.notas.push(
  "Con «Ajustar» se suben o bajan créditos a mano (números enteros) con un motivo que el mecánico ve en su historial; nunca bajan de 0.",
  "Los reportes de los líderes se resuelven en la «Bandeja».",
  "Un proyecto aparece para calificar cuando su líder lo marca como listo, y sigue ahí aunque ya se haya entregado.",
);
AYUDA_PERSONAL.ordenes.notas.push(
  "Un proyecto nuevo empieza en «Recibido» y le llega al líder y a su equipo.",
  "La gama se marca sola con el vehículo; si toca una gama, la lista muestra solo los vehículos de esa gama.",
  "Los líderes salen ordenados de más a menos créditos. Los acompañantes ven el trabajo; el líder les asigna tareas, los califica y puede reportarlos.",
  "Si el cliente no dio fecha de entrega, marque «No especificó».",
  "Se puede entregar un vehículo con saldo pendiente: el resto se cobra en «Cobros».",
  "Entregar no depende de calificar al mecánico: eso se hace aparte, en «Puntuaciones».",
);
AYUDA_PERSONAL.cobros.notas.push(
  "«Producto individual» vende un repuesto suelto, sin proyecto, y lo descuenta del almacén.",
  "Si el trabajo aún no está listo, el pago se registra solo como anticipo.",
);
AYUDA_PERSONAL.cobros.notas.push("Al terminar un cobro sale una ventana con la factura: puede imprimirla, verla o descargarla.");
AYUDA_PERSONAL.cobros.notas.push("Cada proyecto aparece en el mes de su último pago, con su hora; si no ha pagado, en el mes en que ingresó. En «Pagos retrasados», en el mes en que empezó la deuda.");
AYUDA_PERSONAL.historial = {
  para: "Archivo de todos los cobros (pagos, anticipos y ventas), cada uno con su factura en PDF.",
  pasos: [
    "Escriba arriba para buscar un cobro en todos los años: factura, cliente, identidad, placa, concepto, forma de pago, monto o fecha. Puede combinar palabras, por ejemplo «octubre tarjeta».",
    "Toque un año para ver sus meses y un mes para ver sus cobros.",
    "En cada cobro puede imprimir, ver o descargar su factura.",
    "Con «PDF» baje todos los cobros del mes o del año; la administración también puede bajarlos en Excel.",
  ],
  notas: [
    "Al terminar cada mes, el sistema lo archiva solo. Cuando termina diciembre archiva el año completo y empieza el siguiente.",
    "Si la administración anula un pago de un mes archivado, ese mes y su año se actualizan.",
  ],
};
AYUDA_PERSONAL.bandeja.notas.push("Los mensajes leídos quedan guardados en el historial.");
AYUDA_PERSONAL.movimientos.notas.push("Aquí aparecen los pagos, las ventas, las solicitudes aceptadas y los repuestos usados.");
AYUDA_PERSONAL.traslados.notas.push("Use «Nuevo traslado» para mover material o un auto; el producto recibido entra al almacén al marcar la tarea como realizada.");
AYUDA_PERSONAL.proveedores.notas.push(
  "Al correo del proveedor se le mandan los pedidos, los avisos de llegada y los reportes de daño.",
  "Cada pedido se guarda en el historial con su comprobante en PDF.",
  "El transporte lo maneja el proveedor: aquí solo se anota cuándo llega. Cada daño guarda un reporte en PDF para el proveedor.",
);
AYUDA_PERSONAL.mecanicos.notas.push("Los créditos no se editan en la ficha: cambian con la calificación de cada trabajo o con «Ajustar» en Puntuaciones.");
for (const seccion of ["repuestos", "clientes", "mecanicos", "talleres", "usuarios", "movimientos", "proveedores", "administracion"]) {
  AYUDA_PERSONAL[seccion].pasos.unshift("Arriba están las estaciones con sus cantidades: toque una para ver solo lo suyo. La encendida es la que está viendo.");
}
AYUDA_PERSONAL.talleres.notas.push("Al taller de cada mecánico le llevan los auxiliares las piezas y los vehículos.");
for (const [ayudas, secciones] of [
  [AYUDA_PERSONAL, ["ordenes", "bandeja", "cobros", "historial", "caja", "movimientos", "puntuaciones", "traslados", "proveedores", "administracion", "vehiculos"]],
  [AYUDA_MECANICO, ["trabajos", "bandeja", "reportes", "perfil"]], [AYUDA_AUXILIAR, ["bandeja", "trabajos", "pedidos", "reportes"]],
]) for (const seccion of secciones) ayudas[seccion]?.notas.push("Lo guardado va en desplegables: toque el año para ver sus meses y el mes para ver lo que contiene. Al pasar diciembre aparece el año nuevo.");
AYUDA_MECANICO.trabajos.notas.push("Con «Enviar aviso» le cuenta a recepción cómo va sin terminar; al marcarlo listo, el mensaje va como nota.");
AYUDA_MECANICO.bandeja.notas.push("Los mensajes leídos quedan guardados en el historial.");
AYUDA_MECANICO.perfil.notas.push(
  ...CALIFICACIONES.map((c) => `${c.nombre}: ${Object.entries(CATEGORIAS).map(([clave, cat]) => `${cat.nombre} ${conSigno(puntosPor(c.clave, clave))}`).join(" · ")} créditos.`),
);
AYUDA_AUXILIAR.trabajos.notas.push("Los trabajos que marque como realizados quedan en la lista de abajo.");

// ===================== Cierre de caja =====================
function pintarCaja() {
  const { caja, cierres } = estado.datos;
  const hoyCerrada = caja.cerrada;
  const estadoDiferencia = (d) => (Math.abs(d) < 0.005 ? ["Cuadra", "insignia-ok"] : d > 0 ? [`Sobra ${dinero(d)}`, "insignia-premium"] : [`Falta ${dinero(-d)}`, "insignia-peligro"]);
  $("#vista").innerHTML = `
    ${hoyCerrada ? `<div class="panel aviso-caja cerrada">${icono("candado")}<div><strong>La caja de hoy ya está cerrada</strong>
      <span>La cerró ${esc(caja.cierre.cerrado_por ?? "—")} el ${fechaHora(caja.cierre.cerrado_en)} · ${estadoDiferencia(caja.cierre.diferencia)[0]}</span></div>
      ${botonPdf(`/caja/cierres/${caja.cierre.id}/pdf`)}
      ${esAdmin() ? `<button type="button" class="boton boton-secundario boton-chico" data-reabrir="${caja.cierre.id}">${icono("reloj")} Reabrir</button>` : ""}</div>`
      : `<div class="panel aviso-caja">${icono("registradora")}<div><strong>Caja abierta · ${fecha(caja.fecha)}</strong></div>
      <span class="insignia insignia-ok">Recibiendo cobros</span></div>`}
    ${estaciones([
      { tono: "listo", icono: "check", texto: "Cobrado hoy", n: dinero(caja.total), detalle: plural(caja.cobros, "cobro", "cobros") },
      { tono: "reparacion", icono: "registradora", texto: "Efectivo", n: dinero(caja.efectivo) },
      { tono: "recibido", icono: "dinero", texto: "Tarjeta", n: dinero(caja.tarjeta) },
      { tono: "turquesa", icono: "enviar", texto: "Transferencia", n: dinero(caja.transferencia) },
    ], "Cobros del día")}
    <div class="rejilla-dos">
      <section class="panel">
        <div class="panel-encabezado"><h2>Cobros de hoy <span class="conteo">${caja.cobros}</span></h2></div>
        ${caja.detalle.length ? `<div class="tabla-contenedor"><table>
          <thead><tr><th>Hora</th><th>Factura</th><th>Concepto</th><th>Forma</th><th class="numero">Monto</th><th></th></tr></thead>
          <tbody>${caja.detalle.map((c) => `<tr><td class="mono">${esc(c.fecha.slice(11, 16))}</td><td class="mono">${esc(c.numero)}</td>
            <td>${esc(c.concepto)}</td><td>${esc(METODOS_PAGO[c.metodo] ?? c.metodo)}</td><td class="numero"><strong>${dinero(c.monto)}</strong></td>
            <td class="acciones-fila">${botonPdf(c.pdf)}</td></tr>`).join("")}</tbody></table></div>`
          : `<p class="vacio-chico">Todavía no hay cobros hoy.</p>`}
      </section>
      <section class="panel">
        <div class="panel-encabezado"><h2>Cerrar la caja</h2></div>
        ${hoyCerrada ? `<p class="vacio-chico">La caja de hoy ya está cerrada.</p>` : `
        <form id="formulario-cierre" class="panel-cuerpo" novalidate>
          <div class="rejilla-campos">
            <div class="campo completo"><label for="efectivo-contado">Efectivo contado en caja (L)</label>
              <input id="efectivo-contado" type="number" min="0" step="any" required value="${caja.efectivo}" />
              <span class="ayuda" id="diferencia-caja">Cuadra con lo esperado</span></div>
            <div class="campo completo"><label for="notas-cierre">Notas</label><textarea id="notas-cierre" maxlength="300" placeholder="Por ejemplo: se pagó un flete con efectivo de caja"></textarea></div>
          </div>
          <p class="mensaje-error" id="error-cierre" aria-live="polite"></p>
          <button type="submit" class="boton boton-primario">${icono("candado")} Cerrar caja del día</button>
        </form>`}
      </section>
    </div>
    <section class="panel">
      <div class="panel-encabezado"><h2>Historial de cierres</h2><span class="conteo">${cierres.length}</span></div>
      ${cierres.length ? porAnioYMes("cierres", cierres, {
        nombres: ["cierre", "cierres"], total: (items) => dinero(items.reduce((n, c) => n + c.total, 0)),
        contenido: (items) => `<div class="tabla-contenedor"><table>
        <thead><tr><th>Día</th><th class="numero">Cobros</th><th class="numero">Total</th><th class="numero">Efectivo esperado</th><th class="numero">Contado</th><th>Diferencia</th><th>Cerró</th><th></th></tr></thead>
        <tbody>${items.map((c) => {
          const [texto, clase] = estadoDiferencia(c.diferencia);
          return `<tr><td><strong>${fecha(c.fecha)}</strong></td><td class="numero">${c.cobros}</td><td class="numero">${dinero(c.total)}</td>
            <td class="numero">${dinero(c.efectivo)}</td><td class="numero">${dinero(c.efectivo_contado)}</td>
            <td><span class="insignia ${clase}">${texto}</span></td><td>${esc(c.cerrado_por ?? "—")}</td>
            <td class="acciones-fila">${botonPdf(`/caja/cierres/${c.id}/pdf`)}</td></tr>`;
        }).join("")}</tbody></table></div>` })
        : `<div class="vacio">${icono("registradora")}<strong>Sin cierres todavía</strong></div>`}
    </section>`;

  const contado = $("#efectivo-contado");
  contado?.addEventListener("input", () => {
    const diferencia = Math.round(((Number(contado.value) || 0) - caja.efectivo) * 100) / 100;
    $("#diferencia-caja").textContent = estadoDiferencia(diferencia)[0] === "Cuadra" ? "Cuadra con lo esperado" : `${estadoDiferencia(diferencia)[0]} respecto a lo esperado`;
  });
  $("#formulario-cierre")?.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const formulario = evento.currentTarget;
    if (!formularioValido(formulario, $("#error-cierre"))) return;
    const seguro = await confirmar({ titulo: "¿Cerrar la caja de hoy?", texto: "Ya no se podrán registrar más cobros hoy. Queda un PDF con el resumen.", boton: "Cerrar caja" });
    if (!seguro) return;
    const cierre = await intentar(() => api("/caja/cierres", { metodo: "POST", datos: { efectivo_contado: Number(contado.value), notas: $("#notas-cierre").value.trim() || null } }));
    if (cierre) {
      aviso(`Caja cerrada · ${estadoDiferencia(cierre.diferencia)[0]}`);
      await refrescar();
    }
  });
  $("#vista").querySelectorAll("[data-reabrir]").forEach((b) => b.addEventListener("click", async () => {
    if (await confirmar({ titulo: "¿Reabrir la caja de hoy?", texto: "Se borra el cierre para poder registrar más cobros. Luego vuelva a cerrarla.", boton: "Reabrir" })
        && (await intentar(() => api(`/caja/cierres/${b.dataset.reabrir}`, { metodo: "DELETE" })))) {
      aviso("Caja reabierta");
      await refrescar();
    }
  }));
}

// ===================== Mensajería con los ayudantes (recepción) =====================
const mensajesAyudantesSinLeer = () => (estado.datos.mensajesAuxiliares ?? []).filter((m) => m.direccion === "a_recepcion" && !m.leido);

function mensajeAAyudantes(valores = {}) {
  abrirFormulario({
    titulo: "Mensaje a los ayudantes",
    subtitulo: "",
    valores,
    campos: [
      {
        nombre: "usuario_ids", etiqueta: "Para", tipo: "checks", completo: true,
        opciones: estado.datos.auxiliares.map((a) => ({
          valor: a.id, texto: a.nombre || a.username,
          detalle: a.tarea_en_curso ? `No disponible · en curso: ${a.titulo_en_curso}` : "Disponible",
        })),
      },
      { nombre: "asunto", etiqueta: "Asunto", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "texto", etiqueta: "Mensaje", tipo: "textarea", requerido: true, minlength: 3, maxlength: 1000, completo: true },
    ],
    textoBoton: "Enviar mensaje",
    enviar: async (datos) => {
      if (!datos.usuario_ids.length) throw new Error("Elija al menos un ayudante");
      const enviados = await api("/mensajes-auxiliares", { metodo: "POST", datos });
      aviso(enviados.length === 1 ? `Mensaje enviado a ${enviados[0].auxiliar}` : `Mensaje enviado a ${enviados.length} ayudantes`);
    },
  });
}

// ===================== Área del ayudante: pedidos, reportes y mensajes =====================
function pintarPedidosAuxiliar() {
  const { pedidos } = estado.datos;
  const enCamino = pedidos.filter((p) => p.estado === "en_camino");
  const recibidos = pedidos.filter((p) => p.estado === "recibido");
  const tarjeta = (p, accion) => plegable(`pedido|${p.id}`, `tarjeta-pedido estado-${p.estado}`, cabezaPedido(p, false), `
      ${lineaPedido(p)}
      ${conMas(`productos-pedido|${p.id}`, p.productos, ["producto", "productos"], (lista) => `<ul class="productos-pedido">${lista.map((d) => `<li><strong>${esc(d.producto)} × ${d.cantidad}</strong><span class="mono">${esc(d.codigo)}${d.tanda ? ` · tanda ${esc(d.tanda)}` : ""}</span></li>`).join("")}</ul>`, 3)}
      ${envioPedido(p)}
      <div class="acciones-tarjeta">${accion}${botonPdf(`/pedidos/${p.id}/pdf`, "Comprobante")}</div>`);
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "recibido", icono: "camion", texto: "En camino", n: enCamino.length },
      { tono: "listo", icono: "check", texto: "Recibidos", n: pedidos.filter((p) => p.estado === "recibido").length },
    ], "Pedidos")}
    <section class="panel">
      <div class="panel-encabezado"><h2>Viene en camino <span class="conteo">${enCamino.length}</span></h2></div>
      ${enCamino.length ? porAnioYMes("pedidos-camino", enCamino, { nombres: ["pedido", "pedidos"],
        contenido: (items) => `<div class="rejilla-tareas">${items.map((p) => tarjeta(p,
          `<button type="button" class="boton boton-primario boton-chico" data-confirmar-pedido="${p.id}">${icono("check")} Confirmar que llegó</button>`)).join("")}</div>` })
        : `<div class="vacio">${icono("camion")}<strong>No viene nada en camino</strong></div>`}
    </section>
    <section class="panel">
      <div class="panel-encabezado"><h2>Recibidos <span class="conteo">${recibidos.length}</span></h2></div>
      ${recibidos.length ? porAnioYMes("pedidos-recibidos", recibidos, {
        fechaDe: (p) => p.fecha_recibido ?? p.fecha, nombres: ["pedido", "pedidos"],
        contenido: (items) => `<div class="rejilla-tareas">${items.map((p) => tarjeta(p, `<span class="texto-tenue para-quien">Recibió ${esc(p.recibido_por ?? "—")}</span>`)).join("")}</div>` })
        : `<p class="vacio-chico">Todavía no se ha recibido nada.</p>`}
    </section>`;
  $("#vista").querySelectorAll("[data-confirmar-pedido]").forEach((b) => b.addEventListener("click", async () => {
    const pedido = porId(pedidos, Number(b.dataset.confirmarPedido));
    const seguro = await confirmar({ titulo: `¿Llegó ${pedido.codigo}?`, texto: "Revise que vengan los productos y cantidades. Al confirmar, entran al almacén.", boton: "Sí, llegó" });
    if (seguro && (await intentar(() => api(`/auxiliar/pedidos/${pedido.id}/recibido`, { metodo: "POST" })))) {
      aviso(`${pedido.codigo} recibido. Si algo llegó dañado, avise en «Reportes»`);
      await refrescar();
    }
  }));
}

function pintarReportesAuxiliar() {
  const { avisos, tareas, pedidos } = estado.datos;
  const campos = [
    {
      nombre: "tipo", etiqueta: "¿Qué es?", tipo: "radios", numerico: false, requerido: true, completo: true, enLinea: true, porDefecto: "aviso",
      opciones: [{ valor: "aviso", texto: "Aviso", detalle: "Algo que la administración debe saber" }, { valor: "reporte", texto: "Reporte", detalle: "Un problema: daño, faltante, falla" }],
    },
    { nombre: "titulo", etiqueta: "Título", requerido: true, minlength: 3, maxlength: 100, completo: true },
    { nombre: "descripcion", etiqueta: "Qué pasó", tipo: "textarea", requerido: true, minlength: 5, maxlength: 1000, completo: true },
    { nombre: "tarea_id", etiqueta: "Trabajo relacionado", tipo: "select", textoVacio: "Ninguno", opciones: misTareas().map((t) => ({ valor: t.id, texto: t.titulo })) },
    { nombre: "pedido_id", etiqueta: "Pedido relacionado", tipo: "select", textoVacio: "Ninguno", opciones: pedidos.map((p) => ({ valor: p.id, texto: `${p.codigo} · ${p.proveedor}` })) },
  ];
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "reparacion", icono: "enviar", texto: "Enviados", n: avisos.filter((a) => a.estado !== "visto").length },
      { tono: "listo", icono: "check", texto: "Vistos por administración", n: avisos.filter((a) => a.estado === "visto").length },
    ], "Reportes y avisos")}
    <div class="rejilla-dos">
      <section class="panel">
        <div class="panel-encabezado"><h2>Nuevo reporte o aviso</h2></div>
        <form id="formulario-aviso" class="panel-cuerpo" novalidate>
          <div class="rejilla-campos">${campos.map((c) => campoHTML(c, c.porDefecto)).join("")}</div>
          <p class="mensaje-error" id="error-aviso" aria-live="polite"></p>
          <button type="submit" class="boton boton-primario">${icono("enviar")} Enviar a la administración</button>
        </form>
      </section>
      <section class="panel">
        <div class="panel-encabezado"><h2>Mis reportes y avisos</h2><span class="conteo">${avisos.length}</span></div>
        ${avisos.length ? porAnioYMes("mis-avisos", avisos, { nombres: ["registro", "registros"], contenido: (items) => `<ul class="lista">${items.map((a) => `
          <li class="reporte"><div class="reporte-arriba">
            <span class="insignia ${a.tipo === "reporte" ? "insignia-peligro" : "insignia-premium"}">${a.tipo === "reporte" ? "Reporte" : "Aviso"}</span>
            <span class="insignia ${a.estado === "visto" ? "insignia-ok" : "insignia-baja"}">${a.estado === "visto" ? "Visto por administración" : "Enviado"}</span></div>
            <strong>${esc(a.titulo)}</strong><p>${esc(a.descripcion)}</p><span class="texto-tenue">${fechaHora(a.fecha)}</span></li>`).join("")}</ul>` })
          : `<div class="vacio">${icono("reporte")}<strong>Sin reportes</strong></div>`}
      </section>
    </div>`;
  const formulario = $("#formulario-aviso");
  formulario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const error = $("#error-aviso");
    if (!formularioValido(formulario, error)) return;
    try {
      await api("/auxiliar/avisos", { metodo: "POST", datos: leerFormulario(formulario, campos) });
      aviso("Enviado a la administración");
      await refrescar();
    } catch (e) {
      if (!(e instanceof ErrorSilencioso)) error.textContent = e.message;
    }
  });
}

function htmlMensajesDelAyudante() {
  const mensajes = estado.datos.mensajes;
  const nuevos = mensajes.filter((m) => m.direccion === "a_auxiliar" && !m.leido);
  const historial = [...mensajes].sort((a, b) => a.id - b.id);
  return `
    <section class="panel">
      <div class="panel-encabezado"><h2>Mensajes con recepción <span class="conteo">${nuevos.length} nuevos</span></h2>
        <div class="acciones-encabezado">
          ${nuevos.length ? `<button type="button" class="boton boton-secundario boton-chico" id="leer-mensajes-ayudante">Marcar todo como leído</button>` : ""}
          <button type="button" class="boton boton-primario boton-chico" id="escribir-recepcion-ayudante">${icono("enviar")} Escribir a recepción</button>
        </div></div>
      ${historial.length ? porAnioYMes("mis-mensajes", historial, { mas: false, nombres: ["mensaje", "mensajes"], pendiente: (m) => m.direccion === "a_auxiliar" && !m.leido, contenido: (items) => `<ul class="hilo hilo-alto">${items.map((m) => burbujaMensaje(m, {
        propio: m.direccion === "a_recepcion", quien: m.direccion === "a_recepcion" ? "Usted → Recepción" : m.remitente,
        nota: m.direccion === "a_recepcion" ? (m.leido ? "Leído por recepción" : "Enviado") : m.leido ? "" : "Nuevo",
        nuevo: m.direccion === "a_auxiliar" && !m.leido,
      })).join("")}</ul>` }) : `<p class="vacio-chico">Todavía no hay mensajes con recepción.</p>`}
    </section>`;
}

function conectarMensajesDelAyudante() {
  bajarHilos($("#vista"));
  $("#leer-mensajes-ayudante")?.addEventListener("click", async () => {
    if (await intentar(() => api("/auxiliar/mensajes/leer-todos", { metodo: "POST" }))) await refrescar();
  });
  $("#escribir-recepcion-ayudante")?.addEventListener("click", () => abrirFormulario({
    titulo: "Escribir a recepción",
    subtitulo: "",
    campos: [
      { nombre: "asunto", etiqueta: "Asunto", requerido: true, minlength: 3, maxlength: 100, completo: true },
      { nombre: "texto", etiqueta: "Mensaje", tipo: "textarea", requerido: true, minlength: 3, maxlength: 1000, completo: true },
      { nombre: "tarea_id", etiqueta: "Trabajo relacionado", tipo: "select", textoVacio: "Ninguno", completo: true, opciones: misTareas().map((t) => ({ valor: t.id, texto: t.titulo })) },
    ],
    textoBoton: "Enviar a recepción",
    enviar: async (datos) => {
      await api("/auxiliar/mensajes", { metodo: "POST", datos });
      aviso("Mensaje enviado a recepción");
    },
  }));
}

// ===================== Pagos al personal (solo administración) =====================
const METODOS_PLANILLA = { efectivo: "Efectivo", transferencia: "Transferencia", cheque: "Cheque" };
const porciento = (tasa) => `${+(tasa * 100).toFixed(2)} %`;

async function cambiarMesPlanilla(periodo) {
  if (!periodo || periodo === estado.periodoPlanilla) return;
  const planilla = await intentar(() => api(`/planilla?periodo=${periodo}`));
  if (!planilla) return;
  estado.periodoPlanilla = periodo;
  estado.datos.planilla = planilla;
  pintarVista();
}

// Rangos de trabajo de la planilla, en el orden en que se muestran
const RANGOS_PLANILLA = [
  ["administracion", "Administración", "perfil"],
  ["recepcion", "Recepción y caja", "dinero"],
  ["auxiliar", "Operaciones y traslado", "camion"],
  ["mecanico", "Mecánicos", "mecanicos"],
  ["ayudante", "Ayudantes de mecánico", "mecanicos"],
];

function pintarPlanilla() {
  const p = estado.datos.planilla;
  const termino = estado.busqueda.toLowerCase();
  const empleados = p.empleados.filter((e) => `${e.nombre} ${e.puesto}`.toLowerCase().includes(termino));
  const fila = (e) => {
    const v = e.pago ?? e;
    const clave = `${e.tipo}-${e.empleado_id}`;
    const acciones = e.pago
      ? `${botonPdf(`/planilla/pagos/${e.pago.id}/pdf`, "Boleta")}
         <button type="button" class="boton boton-icono peligro" data-anular-planilla="${e.pago.id}" aria-label="Anular el pago de ${esc(e.nombre)}">${icono("borrar")}</button>`
      : `<button type="button" class="boton boton-primario boton-chico" data-pagar-planilla="${clave}">${icono("dinero")} Pagar</button>`;
    return `<tr class="${e.pago ? "" : "fila-pendiente"}">
      <td><div class="mecanico-mini"><span class="avatar">${esc(iniciales(e.nombre))}</span><div class="celda-doble"><strong>${esc(e.nombre)}</strong><span>${esc(e.puesto)}</span></div></div></td>
      <td class="numero">${dinero(v.sueldo_base)}</td>
      <td class="numero"><div class="celda-doble"><strong>${dinero(v.comision + v.bono)}</strong><span class="detalle-corto" title="${esc(v.detalle_comision)}">${v.bono ? `incluye bono de ${dinero(v.bono)}` : esc(v.detalle_comision)}</span></div></td>
      <td class="numero">−${dinero(v.ihss + v.rap)}</td>
      <td class="numero"><strong>${dinero(v.total)}</strong></td>
      <td>${e.pago
        ? `<div class="celda-doble"><span class="insignia insignia-ok">${icono("check")}Pagado</span><span>${fecha(e.pago.fecha)} · ${esc(METODOS_PLANILLA[e.pago.metodo])}</span></div>`
        : `<span class="insignia insignia-baja">Pendiente</span>`}</td>
      <td class="acciones-fila">${acciones}</td>
    </tr>`;
  };
  // Un grupo por rango: se abre o se cierra tocando su encabezado, con su subtotal a la derecha
  const grupos = RANGOS_PLANILLA.map(([rango, nombre, simbolo]) => {
    const del = empleados.filter((e) => e.rango === rango);
    if (!del.length) return "";
    const llave = `planilla|${rango}`;
    const abierto = Boolean(termino) || (periodosAbiertos.get(llave) ?? true);
    const faltan = del.filter((e) => !e.pago).length;
    const neto = del.reduce((n, e) => n + (e.pago ?? e).total, 0);
    return `<tbody class="grupo-planilla">
      <tr class="fila-grupo"><td colspan="7"><button type="button" class="cabeza-rango ${abierto ? "abierta" : ""}" data-rango-planilla="${rango}" aria-expanded="${abierto}">
        ${icono("flecha")}${icono(simbolo)}<strong>${nombre}</strong><span class="conteo">${del.length}</span>
        ${faltan ? `<span class="insignia insignia-baja">${plural(faltan, "pendiente", "pendientes")}</span>` : `<span class="insignia insignia-ok">${icono("check")}Pagados</span>`}
        <strong class="subtotal-rango">${dinero(neto)}</strong></button></td></tr>
      ${abierto ? del.map(fila).join("") : ""}</tbody>`;
  }).join("");
  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "listo", icono: "check", texto: "Pagados", n: p.pagados, detalle: dinero(p.total_pagado) },
      { tono: "reparacion", icono: "reloj", texto: "Pendientes", n: p.pendientes, detalle: dinero(p.total_pendiente) },
      { tono: "oro", icono: "dinero", texto: "Planilla del mes", n: p.empleados.length, detalle: dinero(p.total_pagado + p.total_pendiente) },
    ], "Pagos al personal")}
    <section class="panel">
      <div class="panel-encabezado">
        <h2>${esc(p.nombre)}</h2>
        <div class="acciones-planilla">
          <input type="month" class="campo-mes" id="mes-planilla" value="${p.periodo}" max="${hoy().slice(0, 7)}" aria-label="Mes de la planilla">
          <button type="button" class="boton boton-secundario boton-chico" data-pdf-descargar="/planilla/excel?periodo=${p.periodo}" data-nombre="planilla-${p.periodo}.xlsx">${icono("excel")} Excel del mes</button>
          ${botonPdf(`/planilla/pdf?periodo=${p.periodo}`, "PDF del mes")}
        </div>
      </div>
      <div class="barra-herramientas"><label class="buscador">${icono("buscar")}
        <input id="busqueda" type="search" placeholder="Buscar empleado…" value="${esc(estado.busqueda)}" aria-label="Buscar empleado" />
      </label></div>
      ${empleados.length ? `<div class="tabla-contenedor"><table>
        <thead><tr><th>Empleado</th><th class="numero">Sueldo base</th><th class="numero">Comisión y bono</th><th class="numero">IHSS y RAP</th><th class="numero">Neto</th><th>Estado</th><th></th></tr></thead>
        ${grupos}
      </table></div>` : `<div class="vacio">${icono("perfil")}<strong>Sin resultados</strong></div>`}
    </section>`;

  const vista = $("#vista");
  conectarBusqueda();
  $("#mes-planilla", vista).addEventListener("change", (evento) => cambiarMesPlanilla(evento.target.value));
  vista.querySelectorAll("[data-rango-planilla]").forEach((boton) => boton.addEventListener("click", () => {
    const llave = `planilla|${boton.dataset.rangoPlanilla}`;
    periodosAbiertos.set(llave, !(periodosAbiertos.get(llave) ?? true));
    pintarPlanilla();
  }));
  vista.querySelectorAll("[data-pagar-planilla]").forEach((boton) => boton.addEventListener("click", () => {
    const e = p.empleados.find((x) => `${x.tipo}-${x.empleado_id}` === boton.dataset.pagarPlanilla);
    formularioPagoPersonal(e, p);
  }));
  vista.querySelectorAll("[data-anular-planilla]").forEach((boton) => boton.addEventListener("click", async () => {
    const e = p.empleados.find((x) => x.pago?.id === Number(boton.dataset.anularPlanilla));
    const seguro = await confirmar({
      titulo: `¿Anular el pago de ${e.nombre}?`,
      texto: `Se borra la boleta ${e.pago.numero} de ${p.nombre.toLowerCase()} y vuelve a quedar pendiente.`,
      boton: "Anular pago",
    });
    if (seguro && (await intentar(() => api(`/planilla/pagos/${e.pago.id}`, { metodo: "DELETE" })))) {
      aviso(`Pago de ${e.nombre} anulado`);
      await refrescar();
    }
  }));
}

function formularioPagoPersonal(e, p) {
  abrirFormulario({
    titulo: `Pagar a ${e.nombre}`,
    subtitulo: `${e.puesto} · ${p.nombre} · neto ${dinero(e.total)}`,
    campos: [
      { nombre: "metodo", etiqueta: "Forma de pago", tipo: "select", numerico: false, requerido: true, porDefecto: "transferencia",
        opciones: Object.entries(METODOS_PLANILLA).map(([valor, texto]) => ({ valor, texto })) },
      { nombre: "referencia", etiqueta: "Referencia o número de cheque", maxlength: 60 },
      { nombre: "bono", etiqueta: "Bono (L)", tipo: "number", min: 0, paso: "any", porDefecto: 0 },
      { nombre: "nota", etiqueta: "Nota", tipo: "textarea", maxlength: 300, completo: true },
    ],
    textoBoton: "Registrar pago",
    enviar: async (datos) => {
      const pago = await api("/planilla/pagos", { metodo: "POST", datos: {
        ...datos, bono: datos.bono || 0, periodo: p.periodo, tipo: e.tipo, empleado_id: e.empleado_id,
      } });
      aviso(`Pago ${pago.numero} registrado: ${dinero(pago.total)}`);
      return pago;
    },
    alTerminar: (pago) => pago && abrirPdf(`/planilla/pagos/${pago.id}/pdf`),
  });
}

// ===================== Códigos de descuento =====================
const ESTADOS_CODIGO = { disponible: ["Disponible", "insignia-ok"], usado: ["Canjeado", "insignia-neutra"], vencido: ["Vencido", "insignia-peligro"] };
const insigniaCodigo = (clave) => `<span class="insignia ${ESTADOS_CODIGO[clave][1]}">${ESTADOS_CODIGO[clave][0]}</span>`;

/** Los códigos de descuento (solo administración), dentro de Facturación SAR. Se canjean al cobrar. */
function panelCodigos() {
  const codigos = estado.datos.descuentos;
  const de = (clave) => codigos.filter((c) => c.estado === clave);
  const fila = (c) => `<li><div class="fila-lista">
      <span class="codigo-descuento mono">${esc(c.codigo)}</span>
      <span class="principal"><strong>${esc(c.texto_valor)}${c.descripcion ? ` · ${esc(c.descripcion)}` : ""}</strong>
        <span>${c.estado === "usado"
          ? `${fechaHora(c.usado_en)} · ${esc(c.usado_por ?? "—")} · descontó ${dinero(c.monto_descontado ?? 0)}${c.factura ? ` · factura <span class="mono">${esc(c.factura)}</span>` : ""}${c.orden_id ? ` · proyecto #${c.orden_id}` : ""}`
          : c.vence ? `Vence el ${fecha(c.vence)}` : "Sin vencimiento"}</span></span>
      ${insigniaCodigo(c.estado)}
      ${c.estado === "usado" ? "" : `<button type="button" class="boton boton-icono peligro" data-borrar-codigo="${c.id}" aria-label="Borrar el código ${esc(c.codigo)}">${icono("borrar")}</button>`}
    </div></li>`;
  const lista = (clave, items) => conMas(clave, items, ["código", "códigos"], (l) => `<ul class="lista">${l.map(fila).join("")}</ul>`);
  const usados = de("usado");
  const bloque = (titulo, items, html) => `<div class="bloque-codigos"><h3 class="seccion-titulo">${titulo} <span class="conteo">${items.length}</span></h3>${html}</div>`;
  return `<section class="panel" id="codigos-descuento">
      <div class="panel-encabezado"><h2>Códigos de descuento</h2>
        <button type="button" class="boton boton-secundario boton-chico" id="nuevo-codigo">${icono("mas")} Nuevo código</button></div>
      ${bloque("Disponibles", de("disponible"), de("disponible").length ? lista("codigos-disponibles", de("disponible")) : `<p class="vacio-chico">No hay códigos disponibles.</p>`)}
      ${bloque("Canjeados", usados, usados.length ? porAnioYMes("codigos-canjeados", usados, {
        fechaDe: (c) => c.usado_en, nombres: ["código", "códigos"], total: (items) => dinero(items.reduce((n, c) => n + (c.monto_descontado ?? 0), 0)),
        contenido: (items) => `<ul class="lista">${items.map(fila).join("")}</ul>`,
      }) : `<p class="vacio-chico">Todavía no se ha canjeado ninguno.</p>`)}
      ${de("vencido").length ? bloque("Vencidos", de("vencido"), lista("codigos-vencidos", de("vencido"))) : ""}
    </section>`;
}

function conectarCodigos(vista) {
  $("#nuevo-codigo", vista).addEventListener("click", () => formularioCodigo());
  vista.querySelectorAll("[data-borrar-codigo]").forEach((boton) => boton.addEventListener("click", async () => {
    const c = porId(estado.datos.descuentos, Number(boton.dataset.borrarCodigo));
    if (await confirmar({ titulo: `¿Borrar el código ${c.codigo}?`, texto: "Ya no se podrá canjear.", boton: "Borrar" })
      && (await intentar(() => api(`/descuentos/${c.id}`, { metodo: "DELETE" })))) {
      aviso(`Código ${c.codigo} borrado`);
      await refrescar();
    }
  }));
}

/** Un código difícil de adivinar: TG- y 6 letras o números (sin 0, O, 1 ni I para no confundirlos). */
function codigoAlAzar() {
  const letras = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  return `TG-${[...crypto.getRandomValues(new Uint8Array(6))].map((n) => letras[n % letras.length]).join("")}`;
}

function formularioCodigo() {
  abrirFormulario({
    titulo: "Nuevo código de descuento",
    subtitulo: "Se canjea una sola vez",
    campos: [
      { nombre: "codigo", etiqueta: "Código", requerido: true, minlength: 4, maxlength: 20, patron: "[A-Za-z0-9\\-]{4,20}", autocompletar: "off", porDefecto: codigoAlAzar() },
      {
        nombre: "tipo", etiqueta: "Tipo", tipo: "select", numerico: false, requerido: true, porDefecto: "porcentaje",
        opciones: [{ valor: "porcentaje", texto: "Porcentaje (%)" }, { valor: "monto", texto: "Monto fijo (L)" }],
      },
      { nombre: "valor", etiqueta: "Valor", tipo: "number", requerido: true, min: 1, max: 100000, paso: "any" },
      { nombre: "vence", etiqueta: "Vence", tipo: "date", min: hoy() },
      { nombre: "descripcion", etiqueta: "Descripción", maxlength: 120, completo: true },
    ],
    textoBoton: "Crear código",
    enviar: async (datos) => {
      const c = await api("/descuentos", { metodo: "POST", datos: { ...datos, codigo: datos.codigo.toUpperCase(), vence: datos.vence || null } });
      aviso(`Código ${c.codigo} creado`);
      return c;
    },
  });
}

// ===================== Facturación SAR =====================
const numeroDeFactura = (t, correlativo) => `${t.establecimiento}-${t.punto_emision}-${t.tipo_documento}-${String(correlativo).padStart(8, "0")}`;

function pintarFacturacion() {
  const { emisor, talonario: t, mes } = estado.datos.facturacion;
  const facturas = estado.datos.facturas;
  const termino = estado.busqueda.toLowerCase();
  const lista = facturas.filter((f) => `${f.numero} ${f.cliente_nombre} ${f.cliente_rtn ?? ""} ${f.descripcion} ${f.codigo_descuento ?? ""}`.toLowerCase().includes(termino));
  const cupo = t ? t.rango_final - t.rango_inicial + 1 : 0;
  const usados = t ? t.siguiente - t.rango_inicial : 0;
  const alerta = !t ? `<span class="insignia insignia-peligro">Sin CAI vigente</span>`
    : t.vencido ? `<span class="insignia insignia-peligro">Vencido</span>`
    : t.agotado ? `<span class="insignia insignia-peligro">Rango agotado</span>`
    : t.dias_para_vencer <= 30 || t.restantes <= 100 ? `<span class="insignia insignia-baja">Pida el próximo CAI</span>` : `<span class="insignia insignia-ok">Vigente</span>`;
  const sumar = (items, campo) => items.filter((f) => !f.anulada).reduce((n, f) => n + f[campo], 0);
  const tabla = (items) => `<div class="tabla-contenedor"><table>
    <thead><tr><th>Número</th><th>Fecha</th><th>Cliente</th><th>Concepto</th><th class="numero">Gravado 15 %</th><th class="numero">ISV</th><th class="numero">Total</th><th></th></tr></thead>
    <tbody>${items.map((f) => `<tr class="${f.anulada ? "fila-anulada" : ""}">
      <td class="mono sin-saltos">${esc(f.numero)}</td>
      <td>${celdaFechaHora(f.fecha)}</td>
      <td><div class="celda-doble"><strong>${esc(f.cliente_nombre)}</strong><span class="mono">${f.cliente_rtn ? `RTN ${esc(f.cliente_rtn)}` : "Consumidor final"}</span></div></td>
      <td><div class="celda-doble"><strong>${esc(f.descripcion)}</strong><span>${f.anulada ? `<span class="insignia insignia-peligro">Anulada</span> ${esc(f.motivo_anulacion ?? "")}`
        : f.codigo_descuento ? `Código ${esc(f.codigo_descuento)} · −${dinero(f.descuento)}` : ""}</span></div></td>
      <td class="numero">${dinero(f.gravado_15)}</td><td class="numero">${dinero(f.isv_15)}</td><td class="numero"><strong>${dinero(f.total)}</strong></td>
      <td class="acciones-fila">${f.pdf ? botonPdf(f.pdf, "PDF") : ""}</td>
    </tr>`).join("")}</tbody></table></div>`;

  $("#vista").innerHTML = `
    ${estaciones([
      { tono: "listo", icono: "factura", texto: "Facturas del mes", n: mes.emitidas, detalle: dinero(mes.total) },
      { tono: "oro", icono: "dinero", texto: "ISV 15 % del mes", n: dinero(mes.isv), detalle: `Descuentos ${dinero(mes.descuentos)}` },
      { tono: t && !t.vencido && !t.agotado ? "recibido" : "peligro", icono: "documento", texto: "Números disponibles", n: t ? Math.max(0, t.restantes) : 0, detalle: t ? `de ${cupo}` : "Sin CAI" },
      { tono: t && t.dias_para_vencer > 30 ? "entregado" : "reparacion", icono: "calendario", texto: "Días de vigencia", n: t ? Math.max(0, t.dias_para_vencer) : 0, detalle: t ? `hasta el ${fecha(t.fecha_limite)}` : "" },
    ], "Facturación SAR")}
    <section class="panel">
      <div class="panel-encabezado"><h2>Talonario vigente ${alerta}</h2>
        <button type="button" class="boton boton-secundario boton-chico" id="nuevo-cai">${icono("mas")} Registrar CAI nuevo</button></div>
      <div class="datos-sar">
        ${t ? `<dl class="datos-fiscales">
          <div class="ancho"><dt>CAI</dt><dd class="mono">${esc(t.cai)}</dd></div>
          <div class="ancho"><dt>Rango autorizado</dt><dd class="mono">${esc(t.desde)} al ${esc(t.hasta)}</dd></div>
          <div><dt>Siguiente número</dt><dd class="mono">${t.agotado ? "Agotado" : esc(numeroDeFactura(t, t.siguiente))}</dd></div>
          <div><dt>Fecha límite de emisión</dt><dd>${fecha(t.fecha_limite)}</dd></div>
          <div class="ancho"><dt>${usados} de ${cupo} números usados</dt><dd><span class="barra-uso"><span style="width:${cupo ? Math.min(100, (usados / cupo) * 100) : 0}%"></span></span></dd></div>
        </dl>` : `<p class="vacio-chico">${icono("alerta")}No hay un talonario vigente: no se puede cobrar hasta registrar el CAI.</p>`}
        <dl class="datos-fiscales emisor">
          <div class="ancho"><dt>Emisor</dt><dd><strong>${esc(emisor.razon_social)}</strong></dd></div>
          <div><dt>RTN</dt><dd class="mono">${esc(emisor.rtn)}</dd></div>
          <div><dt>Teléfono</dt><dd>${esc(emisor.telefono)}</dd></div>
          <div class="ancho"><dt>Dirección</dt><dd>${esc(emisor.direccion)}</dd></div>
          <div class="ancho"><dt>Correo</dt><dd>${esc(emisor.correo)}</dd></div>
        </dl>
      </div>
    </section>
    <section class="panel">
      <div class="panel-encabezado"><h2>Facturas emitidas <span class="conteo">${facturas.length}</span></h2></div>
      <div class="barra-herramientas"><label class="buscador">${icono("buscar")}
        <input id="busqueda" type="search" placeholder="Buscar número, cliente, RTN o código…" value="${esc(estado.busqueda)}" aria-label="Buscar factura" />
      </label></div>
      ${lista.length ? porAnioYMes("facturas-sar", lista, {
        nombres: ["factura", "facturas"], buscando: Boolean(termino), total: (items) => dinero(sumar(items, "total")),
        contenido: tabla,
      }) : `<div class="vacio">${icono("factura")}<strong>${termino ? "Sin resultados" : "Todavía no hay facturas"}</strong></div>`}
    </section>
    ${panelCodigos()}`;

  conectarBusqueda();
  $("#nuevo-cai").addEventListener("click", () => formularioTalonario(t));
  conectarCodigos($("#vista"));
}

function formularioTalonario(t) {
  const desde = t ? t.siguiente : 1;
  abrirFormulario({
    titulo: "Registrar CAI nuevo",
    subtitulo: "Desde que se guarda, las facturas salen con este CAI",
    campos: [
      {
        nombre: "cai", etiqueta: "CAI", requerido: true, completo: true, minlength: 37, maxlength: 37, autocompletar: "off",
        patron: "[0-9A-Fa-f]{6}-[0-9A-Fa-f]{6}-[0-9A-Fa-f]{6}-[0-9A-Fa-f]{6}-[0-9A-Fa-f]{6}-[0-9A-Fa-f]{2}", ayuda: "Como 3F7A1C-9B2E4D-6A8F0B-1C3D5E-7F9A2B-4C",
      },
      { nombre: "establecimiento", etiqueta: "Establecimiento", requerido: true, minlength: 3, maxlength: 3, patron: "\\d{3}", teclado: "numeric", porDefecto: t?.establecimiento ?? "000" },
      { nombre: "punto_emision", etiqueta: "Punto de emisión", requerido: true, minlength: 3, maxlength: 3, patron: "\\d{3}", teclado: "numeric", porDefecto: t?.punto_emision ?? "001" },
      {
        nombre: "tipo_documento", etiqueta: "Tipo de documento", tipo: "select", numerico: false, requerido: true, porDefecto: "01",
        opciones: [{ valor: "01", texto: "01 · Factura" }],
      },
      { nombre: "rango_inicial", etiqueta: "Rango inicial", tipo: "number", requerido: true, min: desde, max: 99999999, paso: 1, porDefecto: desde },
      { nombre: "rango_final", etiqueta: "Rango final", tipo: "number", requerido: true, min: desde, max: 99999999, paso: 1, porDefecto: desde + 4999 },
      { nombre: "fecha_autorizacion", etiqueta: "Fecha de autorización", tipo: "date", requerido: true, max: hoy(), porDefecto: hoy() },
      { nombre: "fecha_limite", etiqueta: "Fecha límite de emisión", tipo: "date", requerido: true, min: hoy() },
    ],
    textoBoton: "Registrar CAI",
    enviar: async (datos) => {
      const nuevo = await api("/facturacion/talonarios", { metodo: "POST", datos: { ...datos, cai: datos.cai.toUpperCase() } });
      aviso(`CAI registrado: facturas del ${nuevo.desde} al ${nuevo.hasta}`);
      return nuevo;
    },
  });
}

// ===================== Menú con submenús =====================
// Las secciones de recepción y administración se agrupan, de lo más usado a lo menos
const GRUPOS_MENU = [
  { clave: "taller", titulo: "Taller", vistas: ["resumen", "ordenes", "bandeja", "puntuaciones"] },
  { clave: "dinero", titulo: "Dinero", vistas: ["cobros", "historial", "caja", "movimientos", "facturacion", "planilla"] },
  { clave: "inventario", titulo: "Inventario y compras", vistas: ["repuestos", "proveedores", "traslados"] },
  { clave: "registros", titulo: "Registros", vistas: ["vehiculos", "clientes", "mecanicos", "talleres"] },
  { clave: "administracion", titulo: "Administración", vistas: ["administracion", "usuarios"] },
];
const gruposCerrados = new Set((() => { try { return JSON.parse(leerGuardado("taller-menu-cerrado", localStorage) ?? "[]"); } catch { return []; } })());

// ===================== Navegación =====================
const VISTAS_PERSONAL = {
  resumen: { titulo: "Resumen", icono: "resumen", pintar: pintarResumen },
  ordenes: { titulo: "Proyectos", icono: "ordenes", pintar: pintarOrdenes,
    boton: "Nuevo proyecto", nuevo: () => formularioOrden(), cuenta: () => ordenesActivas().length },
  bandeja: { titulo: "Bandeja", icono: "bandeja", pintar: pintarBandeja,
    cuenta: () => pendientesBandeja() },
  cobros: { titulo: "Cobros", icono: "dinero", pintar: pintarCobros,
    boton: "Registrar pago", nuevo: () => elegirTipoDePago(), cuenta: () => estado.datos.cobros.filter((c) => c.saldo > 0).length },
  historial: { titulo: "Historial de cobros", icono: "factura", pintar: pintarHistorialCobros, cuenta: () => estado.datos.historialCobros.length },
  caja: { titulo: "Cierre de caja", icono: "registradora", pintar: pintarCaja, cuenta: () => (estado.datos.caja.cerrada ? "✓" : estado.datos.caja.cobros) },
  movimientos: { titulo: "Movimientos", icono: "reloj", pintar: pintarMovimientos },
  proveedores: { titulo: "Proveedores", icono: "fabrica", pintar: pintarProveedores, boton: "Nuevo pedido", nuevo: () => formularioPedido(),
    cuenta: () => estado.datos.pedidos.filter((p) => p.estado === "en_camino").length, soloAdministrador: true },
  planilla: { titulo: "Pagos al personal", icono: "dinero", pintar: pintarPlanilla, soloAdministrador: true,
    cuenta: () => estado.datos.planilla.pendientes },
  facturacion: { titulo: "Facturación SAR", icono: "factura", pintar: pintarFacturacion, soloAdministrador: true,
    cuenta: () => { const t = estado.datos.facturacion.talonario; return !t || t.vencido || t.agotado ? "!" : undefined; } },
  traslados: { titulo: "Traslados", icono: "camion", pintar: pintarTraslados, boton: "Nuevo traslado", nuevo: () => formularioTarea(),
    cuenta: () => estado.datos.tareas.filter((t) => t.estado !== "realizada").length },
  repuestos: { titulo: "Almacén", icono: "repuestos" },
  puntuaciones: { titulo: "Puntuaciones", icono: "estrella", pintar: pintarPuntuaciones,
    cuenta: () => porCalificar().length },
  vehiculos: { titulo: "Vehículos", icono: "vehiculos" },
  clientes: { titulo: "Clientes", icono: "clientes" },
  mecanicos: { titulo: "Mecánicos", icono: "mecanicos" },
  talleres: { titulo: "Talleres", icono: "taller" },
  usuarios: { titulo: "Cuentas", icono: "usuarios", soloAdministrador: true },
  administracion: { titulo: "Administración", icono: "escudo", pintar: pintarAdministracion, soloAdministrador: true },
};
for (const clave of Object.keys(MODULOS)) {
  VISTAS_PERSONAL[clave].pintar = () => pintarModulo(clave);
  VISTAS_PERSONAL[clave].boton = nuevoTexto(MODULOS[clave]);
  VISTAS_PERSONAL[clave].nuevo = () => formularioModulo(clave);
  VISTAS_PERSONAL[clave].cuenta = () => estado.datos[clave].length;
}

const VISTAS_MECANICO = {
  trabajos: { titulo: "Mis trabajos", icono: "ordenes", pintar: pintarTrabajos,
    cuenta: () => estado.datos.trabajos.filter((t) => ESTADOS_EDITABLES.includes(t.estado)).length },
  bandeja: { titulo: "Bandeja", icono: "bandeja", pintar: pintarBandejaMecanico,
    cuenta: () => estado.datos.mensajes.filter((m) => m.direccion === "a_mecanico" && !m.leido).length },
  reportes: { titulo: "Reportes", icono: "reporte", pintar: pintarReportes,
    cuenta: () => estado.datos.reportes.filter((r) => r.estado === "abierto").length },
  perfil: { titulo: "Mi perfil", icono: "perfil", pintar: pintarPerfil },
};

const VISTAS_AUXILIAR = {
  bandeja: { titulo: "Bandeja", icono: "bandeja", pintar: pintarBandejaAuxiliar,
    cuenta: () => estado.datos.tareas.filter((t) => t.estado === "pendiente").length
      + estado.datos.mensajes.filter((m) => m.direccion === "a_auxiliar" && !m.leido).length },
  trabajos: { titulo: "Trabajos", icono: "camion", pintar: pintarTrabajosAuxiliar,
    cuenta: () => misTareas().filter((t) => t.estado === "aceptada").length },
  pedidos: { titulo: "Pedidos", icono: "fabrica", pintar: pintarPedidosAuxiliar,
    cuenta: () => estado.datos.pedidos.filter((p) => p.estado === "en_camino").length },
  reportes: { titulo: "Reportes y avisos", icono: "reporte", pintar: pintarReportesAuxiliar },
};

function pintarMenu() {
  const enlace = (clave) => {
    const vista = estado.vistas[clave];
    const cuenta = vista.cuenta?.();
    return `<a href="#/${clave}" class="${clave === estado.vista ? "activo" : ""}" ${clave === estado.vista ? 'aria-current="page"' : ""}>
      ${icono(vista.icono)}<span>${vista.titulo}</span>${cuenta !== undefined ? `<span class="contador">${cuenta}</span>` : ""}</a>`;
  };
  if (esMecanico() || esAuxiliar()) {
    $("#menu").innerHTML = Object.keys(estado.vistas).map(enlace).join("");
    return;
  }
  // Arriba del menú: un botón para retraer o desplegar todas las secciones de una vez
  const todoCerrado = GRUPOS_MENU.every((g) => gruposCerrados.has(g.clave));
  const barraMenu = `<div class="barra-menu">
    <button type="button" class="todo-menu" id="todo-menu" title="${todoCerrado ? "Desplegar" : "Retraer"} todas las secciones">
      ${icono(todoCerrado ? "expandir" : "contraer")}<span>${todoCerrado ? "Desplegar todo" : "Retraer todo"}</span></button></div>`;
  $("#menu").innerHTML = barraMenu + GRUPOS_MENU.map((g) => {
    const vistas = g.vistas.filter((v) => estado.vistas[v]);
    if (!vistas.length) return "";
    const abierto = !gruposCerrados.has(g.clave);
    const tieneActiva = vistas.includes(estado.vista);
    const pendientes = vistas.reduce((total, v) => total + (Number(estado.vistas[v].cuenta?.()) || 0), 0);
    return `<div class="grupo-menu ${abierto ? "abierto" : ""} ${tieneActiva ? "con-activa" : ""}">
      <button type="button" class="titulo-grupo-menu" data-grupo-menu="${g.clave}" aria-expanded="${abierto}" title="${abierto ? "Retraer" : "Desplegar"} ${g.titulo}">
        <span>${g.titulo}</span>${!abierto && pendientes ? `<span class="cuenta-grupo" title="${pendientes} pendientes">${pendientes}</span>` : ""}${icono("chevron")}</button>
      <div class="enlaces-grupo"><div>${vistas.map(enlace).join("")}</div></div></div>`;
  }).join("");
  $("#todo-menu").addEventListener("click", () => {
    if (todoCerrado) gruposCerrados.clear();
    else GRUPOS_MENU.forEach((g) => gruposCerrados.add(g.clave));
    guardar("taller-menu-cerrado", JSON.stringify([...gruposCerrados]), localStorage);
    pintarMenu();
  });
  $("#menu").querySelectorAll("[data-grupo-menu]").forEach((b) => b.addEventListener("click", () => {
    const clave = b.dataset.grupoMenu;
    if (gruposCerrados.has(clave)) gruposCerrados.delete(clave);
    else gruposCerrados.add(clave);
    guardar("taller-menu-cerrado", JSON.stringify([...gruposCerrados]), localStorage);
    pintarMenu();
  }));
}

/** La fecha y la hora del encabezado; el reloj se pone al día solo. */
function ponerFechaHora() {
  const lugar = $("#fecha-vista span");
  if (!lugar) return;
  const dia = new Date().toLocaleDateString("es-HN", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const texto = `${dia[0].toUpperCase()}${dia.slice(1)} · ${hora()}`;
  if (lugar.textContent !== texto) lugar.textContent = texto;
}
/** Fecha y hora en vivo en la pantalla de acceso. */
function ponerRelojLogin() {
  const lugar = $("#reloj-login");
  if (!lugar || $("#vista-login").hidden) return;
  const ahora = new Date();
  const largo = ahora.toLocaleDateString("es-HN", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
  const corto = ahora.toLocaleDateString("es-HN", { weekday: "short", day: "numeric", month: "short" }).replaceAll(".", "");
  const html = `<span class="dia-largo">${largo[0].toUpperCase()}${largo.slice(1)}</span><span class="dia-corto">${corto[0].toUpperCase()}${corto.slice(1)}</span> · ${ahora.toLocaleTimeString("es-HN", { hour: "numeric", minute: "2-digit", second: "2-digit" })}`;
  if (lugar.innerHTML !== html) lugar.innerHTML = html;
}
ponerRelojLogin();

/**
 * Recorrido de las luces: salen del auto subido en el elevador y bajan en curva hasta «Reparación».
 * Se calcula con las medidas reales, así funciona en cualquier tamaño de pantalla.
 */
function trazarLucesLogin() {
  const login = $("#vista-login");
  const escena = $(".escena");
  const destino = $(".ruta-taller li:nth-child(2)");
  if (login.hidden || !escena.getScreenCTM() || !destino.offsetParent) return;
  const marco = login.getBoundingClientRect();
  const punto = escena.createSVGPoint();
  punto.x = 452;
  punto.y = 372 - 135; // el centro del auto cuando el elevador está arriba
  const salida = punto.matrixTransform(escena.getScreenCTM());
  const caja = destino.getBoundingClientRect();
  const [x0, y0] = [salida.x - marco.left, salida.y - marco.top];
  const [x1, y1] = [caja.left + caja.width / 2 - marco.left, caja.top + caja.height / 2 - marco.top];
  ["--ruta-luz", "--ruta-luz-2", "--ruta-luz-3"].forEach((variable, i) => {
    // Van por abajo, por debajo del formulario, cada una con una curva un poco distinta
    const bajo = y1 - 6 + i * 6;
    login.style.setProperty(variable, `path("M ${x0} ${y0 + i * 8} C ${x0 + 140 + i * 50} ${y0 + 60 + i * 20} ${x1 - 260 - i * 40} ${bajo} ${x1} ${y1}")`);
  });
}
new ResizeObserver(trazarLucesLogin).observe($("#vista-login"));
document.fonts?.ready.then(trazarLucesLogin);
setInterval(() => { ponerFechaHora(); ponerRelojLogin(); }, 1000);

function pintarVista() {
  const vista = estado.vistas[estado.vista];
  document.title = `${vista.titulo} · Taller Godoy`;
  $("#titulo-vista").textContent = vista.titulo;
  // Encabezado: ícono de la sección, área de quien entra y la fecha de hoy
  $("#icono-vista").innerHTML = icono(vista.icono);
  $("#area-vista").textContent = esMecanico() ? "Área del mecánico" : esAuxiliar() ? "Operaciones y traslado" : `Panel de ${ROLES[estado.yo.rol].toLowerCase()}`;
  $("#fecha-vista").innerHTML = `${icono("calendario")}<span></span>`;
  ponerFechaHora();
  $("#acciones-vista").innerHTML = vista.boton
    ? `<button type="button" class="boton boton-primario" id="boton-nuevo">${icono("mas")} ${esc(vista.boton)}</button>`
    : "";
  $("#boton-nuevo")?.addEventListener("click", vista.nuevo);
  $("#boton-ayuda").onclick = () => abrirAyuda();
  pintarMenu();
  // Al cambiar de sección el contenido entra con una animación suave y los números suben
  const cambio = estado.vistaPintada !== estado.vista;
  estado.vistaPintada = estado.vista;
  $("#vista").dataset.seccion = estado.vista;
  vista.pintar();
  animarAlAparecer($("#vista"), cambio);
  if (cambio) {
    for (const elemento of [$("#vista"), $(".encabezado")]) {
      elemento.classList.remove("animar");
      void elemento.offsetWidth; // reinicia la animación
      elemento.classList.add("animar");
    }
    animarNumeros($("#vista"));
    clearTimeout(estado.temporizadorAnimacion);
    estado.temporizadorAnimacion = setTimeout(() => {
      $("#vista").classList.remove("animar");
      $(".encabezado").classList.remove("animar");
    }, 1200);
  }
}

async function refrescar() {
  await intentar(cargarDatos);
  pintarVista();
}

function irSegunDireccion() {
  const clave = location.hash.replace("#/", "");
  const nueva = estado.vistas[clave] ? clave : Object.keys(estado.vistas)[0];
  if (nueva !== estado.vista) estado.busqueda = "";
  estado.vista = nueva;
  if (!$("#vista-app").hidden) {
    pintarVista();
    window.scrollTo(0, 0);
  }
}
window.addEventListener("hashchange", irSegunDireccion);

// ===================== Sesión =====================
/** Adelanta el bucle de la escena al momento en que el auto baja, y lo acelera. */
function sacarAuto() {
  for (const animacion of $(".escena").getAnimations({ subtree: true })) {
    const { duration } = animacion.effect.getTiming();
    if (!(duration > 5000)) continue;
    const vuelta = animacion.currentTime % duration;
    if (vuelta < duration * 0.7) animacion.currentTime += duration * 0.7 - vuelta;
    animacion.playbackRate = 2.6;
  }
}

async function entrar(usuario, clave) {
  const respuesta = await api("/auth/login", { metodo: "POST", formulario: { username: usuario, password: clave } });
  estado.token = respuesta.access_token;
  guardar("taller-token", estado.token);
  // El auto baja y sale del taller mientras se cargan los datos
  const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!quieto) sacarAuto();
  await mostrarApp(new Promise((listo) => setTimeout(listo, quieto ? 0 : 1100)));
}

async function mostrarApp(salida) {
  estado.yo = await api("/auth/yo");
  if (esMecanico()) {
    estado.vistas = VISTAS_MECANICO;
  } else if (esAuxiliar()) {
    estado.vistas = VISTAS_AUXILIAR;
  } else {
    estado.vistas = Object.fromEntries(
      Object.entries(VISTAS_PERSONAL).filter(([, v]) => !v.soloAdministrador || estado.yo.rol === "administrador")
    );
  }
  await Promise.all([cargarDatos(), salida]);
  $("#vista-login").hidden = true;
  $("#vista-app").hidden = false;
  const nombre = esMecanico() ? estado.datos.perfil.nombre : estado.yo.nombre || estado.yo.username;
  $("#nombre-usuario").textContent = nombre;
  $("#avatar-usuario").textContent = iniciales(nombre);
  $("#rol-usuario").textContent = esMecanico()
    ? `${estado.datos.perfil.solo_ayudante ? "Ayudante" : "Mecánico"} · ${estado.datos.perfil.nivel.nombre}`
    : ROLES[estado.yo.rol];
  estado.vista = "";
  irSegunDireccion();
}

function cerrarSesion(mensaje = "") {
  reiniciarAsistente();
  estado.token = null;
  estado.yo = null;
  estado.datos = {};
  guardar("taller-token", null);
  if (dialogo.open) dialogo.close();
  if (confirmacion.open) confirmacion.close();
  $("#vista-app").hidden = true;
  $("#vista-login").hidden = false;
  ponerRelojLogin();
  trazarLucesLogin();
  document.title = "Taller Godoy";
  $("#mensaje-acceso").textContent = mensaje;
  $("#mensaje-acceso").classList.remove("mensaje-exito");
  $("#formulario-acceso").reset();
  mostrarPasoLogin("acceso");
  mostrarClave(false);
  history.replaceState(null, "", location.pathname);
}

function mostrarClave(visible) {
  $("#campo-clave").type = visible ? "text" : "password";
  $("#ver-clave").textContent = visible ? "Ocultar" : "Mostrar";
  $("#ver-clave").setAttribute("aria-label", visible ? "Ocultar la contraseña" : "Mostrar la contraseña");
}
$("#ver-clave").addEventListener("click", () => mostrarClave($("#campo-clave").type === "password"));

$("#formulario-acceso").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  mostrarClave(false);
  $("#vista-login").classList.remove("fallo");
  const boton = $("#boton-acceso");
  const mensaje = $("#mensaje-acceso");
  mensaje.textContent = "";
  mensaje.classList.remove("mensaje-exito");
  boton.disabled = true;
  try {
    await entrar($("#campo-usuario").value.trim(), $("#campo-clave").value);
  } catch (error) {
    mensaje.textContent = error.message;
    $("#vista-login").classList.add("fallo");
  } finally {
    boton.disabled = false;
  }
});

// ===================== Recuperar la contraseña: código al correo y contraseña nueva =====================
const recuperacion = { usuario: "", espera: 0, reloj: null };

function mostrarPasoLogin(paso) {
  $("#paso-acceso").hidden = paso !== "acceso";
  $("#paso-recuperar").hidden = paso === "acceso";
  $("#formulario-codigo").hidden = paso !== "usuario";
  $("#formulario-restablecer").hidden = paso !== "codigo";
  $("#mensaje-recuperar").textContent = "";
  const primero = { acceso: "#campo-usuario", usuario: "#recuperar-usuario", codigo: "#codigo-recuperar" }[paso];
  if (!$("#vista-login").hidden) $(primero).focus();
}

/** Reenviar se habilita un minuto después de cada código, igual que en la API. */
function esperarReenvio() {
  recuperacion.espera = 60;
  clearInterval(recuperacion.reloj);
  const boton = $("#reenviar-codigo");
  const pintar = () => {
    boton.disabled = recuperacion.espera > 0;
    boton.textContent = recuperacion.espera > 0 ? `Reenviar en ${recuperacion.espera} s` : "Reenviar código";
  };
  pintar();
  recuperacion.reloj = setInterval(() => {
    recuperacion.espera -= 1;
    pintar();
    if (recuperacion.espera <= 0) clearInterval(recuperacion.reloj);
  }, 1000);
}

async function pedirCodigo(boton) {
  const mensaje = $("#mensaje-recuperar");
  mensaje.textContent = "";
  boton.disabled = true;
  try {
    await api("/auth/recuperar", { metodo: "POST", datos: { username: recuperacion.usuario } });
    $("#formulario-restablecer").reset();
    mostrarPasoLogin("codigo");
    esperarReenvio();
  } catch (error) {
    mensaje.textContent = error.message;
  } finally {
    if (boton.id !== "reenviar-codigo") boton.disabled = false;
  }
}

$("#olvide-clave").addEventListener("click", () => {
  $("#formulario-codigo").reset();
  $("#recuperar-usuario").value = $("#campo-usuario").value.trim();
  mostrarPasoLogin("usuario");
});
$("[data-volver-acceso]").addEventListener("click", () => mostrarPasoLogin("acceso"));

$("#formulario-codigo").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const formulario = evento.currentTarget;
  if (!formularioValido(formulario, $("#mensaje-recuperar"))) return;
  recuperacion.usuario = $("#recuperar-usuario").value.trim();
  await pedirCodigo(formulario.querySelector("[type=submit]"));
});
$("#reenviar-codigo").addEventListener("click", (evento) => pedirCodigo(evento.currentTarget));
$("#codigo-recuperar").addEventListener("input", (evento) => {
  evento.target.value = evento.target.value.replace(/\D/g, "").slice(0, 6);
});

$("#formulario-restablecer").addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const formulario = evento.currentTarget;
  const mensaje = $("#mensaje-recuperar");
  mensaje.textContent = "";
  if (!formularioValido(formulario, mensaje)) return;
  if ($("#clave-nueva").value !== $("#clave-repetida").value) {
    mensaje.textContent = "Las contraseñas nuevas no coinciden";
    return;
  }
  const boton = formulario.querySelector("[type=submit]");
  boton.disabled = true;
  try {
    const respuesta = await api("/auth/restablecer", {
      metodo: "POST",
      datos: { username: recuperacion.usuario, codigo: $("#codigo-recuperar").value, password_nueva: $("#clave-nueva").value },
    });
    formulario.reset();
    $("#formulario-acceso").reset();
    $("#campo-usuario").value = recuperacion.usuario;
    mostrarPasoLogin("acceso");
    $("#campo-clave").focus();
    $("#mensaje-acceso").textContent = respuesta.mensaje;
    $("#mensaje-acceso").classList.add("mensaje-exito");
  } catch (error) {
    mensaje.textContent = error.message;
  } finally {
    boton.disabled = false;
  }
});

$("#boton-salir").addEventListener("click", () => cerrarSesion());

// ===================== Animaciones al aparecer =====================
const GRAFICAS = ".grafica-estados, .niveles, .nivel-existencia, .barra-ranking, .barras-calificacion";
const SUELTOS = ".tabla-contenedor, .carta, .tarjeta-orden, .tarjeta-proyecto, .tarjeta-bandeja, .tarjeta-pedido, .tarjeta-tarea, .tarjeta-mecanico, .estadistica";
let observadorAparicion;

/** Las gráficas se animan cada vez que se pintan; las tablas y tarjetas sueltas (fuera de un
 *  bloque), al abrir la sección. Lo que queda más abajo de la pantalla espera a que se vea. */
function animarAlAparecer(raiz, cambioDeSeccion) {
  observadorAparicion?.disconnect();
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const graficas = [...raiz.querySelectorAll(GRAFICAS)];
  const sueltos = cambioDeSeccion
    ? [...raiz.querySelectorAll(SUELTOS)].filter((el) => !el.closest(".panel") && !el.parentElement.closest(SUELTOS))
    : [];
  let orden = 0;
  const animar = (el) => {
    el.style.setProperty("--retraso", `${Math.min(orden++, 8) * 45}ms`);
    if (el.matches(GRAFICAS)) el.classList.add("grafica-animada");
    if (el.classList.contains("por-aparecer") || sueltos.includes(el)) el.classList.add("aparece");
  };
  observadorAparicion = "IntersectionObserver" in window
    ? new IntersectionObserver((entradas) => {
      orden = 0;
      entradas.filter((e) => e.isIntersecting).forEach((e) => { animar(e.target); observadorAparicion.unobserve(e.target); });
    }, { threshold: 0.12 })
    : null;
  for (const el of new Set([...graficas, ...sueltos])) {
    if (el.getBoundingClientRect().top < innerHeight || !observadorAparicion) animar(el);
    else { el.classList.add("por-aparecer"); observadorAparicion.observe(el); }
  }
}

// ===================== Tema claro / oscuro =====================
function temaActual() {
  return document.documentElement.dataset.theme
    ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
}

function pintarBotonesTema() {
  const oscuro = temaActual() === "dark";
  document.querySelectorAll("[data-cambiar-tema]").forEach((boton) => {
    boton.innerHTML = `${icono(oscuro ? "sol" : "luna")}<span class="texto-boton">${oscuro ? "Modo claro" : "Modo oscuro"}</span>`;
    boton.setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
    boton.title = oscuro ? "Modo claro" : "Modo oscuro";
  });
}

document.querySelectorAll("[data-cambiar-tema]").forEach((boton) =>
  boton.addEventListener("click", () => {
    const nuevo = temaActual() === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = nuevo;
    guardar("taller-tema", nuevo, localStorage);
    pintarBotonesTema();
  })
);

// ===================== Inicio =====================
async function iniciar() {
  pintarIconos();
  pintarBotonesTema();
  if (estado.token) {
    $("#carga").hidden = false;
    try {
      await mostrarApp();
      return;
    } catch {
      // El token guardado ya no sirve: se pide iniciar sesión otra vez
    } finally {
      $("#carga").hidden = true;
    }
  }
  cerrarSesion();
}

// ===================== Asistente virtual =====================
// Ventana de chat flotante. El servidor entiende la pregunta y responde con los datos que el rol puede ver.
const panelAsistente = $("#asistente");
const mensajesAsistente = $("#asistente-mensajes");
const botonAsistente = $("#boton-asistente");

// Tuerquita: el robot redondo del asistente. El mismo dibujo va en el botón y en la cabeza del chat.
const ROBOT = `<svg class="tuerquita" viewBox="0 0 64 64" aria-hidden="true">
  <path class="antena" d="M32 12V7"/><circle class="luz-antena" cx="32" cy="5" r="3"/>
  <circle class="aro" cx="32" cy="37" r="24"/>
  <rect class="visor" x="13" y="25" width="38" height="23" rx="11.5"/>
  <g class="cara">
    <g class="ojos-abiertos"><ellipse cx="25" cy="35" rx="3.2" ry="4.2"/><ellipse cx="39" cy="35" rx="3.2" ry="4.2"/></g>
    <path class="trazo-cara ojos-felices" d="M21 36.5q4-6 8 0M35 36.5q4-6 8 0"/>
    <path class="trazo-cara" d="M29 41.5q3 2.6 6 0"/>
  </g></svg>`;
document.querySelectorAll("[data-robot]").forEach((lugar) => { lugar.innerHTML = ROBOT; });
const robots = [...document.querySelectorAll(".tuerquita")];

// Los ojos siguen al puntero (o al dedo)
let cuadroMirada = 0;
let puntero = null;
function mirarPuntero(evento) {
  puntero = evento;
  cuadroMirada ||= requestAnimationFrame(() => {
    cuadroMirada = 0;
    for (const robot of robots) {
      const lugar = robot.parentElement.getBoundingClientRect();
      if (!lugar.width) continue;
      const x = puntero.clientX - lugar.left - lugar.width / 2, y = puntero.clientY - lugar.top - lugar.height / 2;
      const distancia = Math.hypot(x, y) || 1, fuerza = Math.min(1, distancia / 60) / distancia;
      robot.style.setProperty("--mira-x", `${(x * fuerza * 6).toFixed(2)}px`);
      robot.style.setProperty("--mira-y", `${(y * fuerza * 4).toFixed(2)}px`);
    }
  });
}
document.addEventListener("pointermove", mirarPuntero, { passive: true });
document.addEventListener("pointerdown", mirarPuntero, { passive: true });

/** Salta de alegría, con los ojos felices. */
let finAlegria;
function alegrarRobot() {
  for (const robot of robots) {
    robot.classList.remove("feliz");
    void robot.getBoundingClientRect(); // reinicia la animación
    robot.classList.add("feliz");
  }
  clearTimeout(finAlegria);
  finAlegria = setTimeout(() => robots.forEach((robot) => robot.classList.remove("feliz")), 1500);
}
botonAsistente.addEventListener("pointerenter", alegrarRobot);

// Al pasarle el cursor, además de saltar, dice algo: un mensaje bonito y uno útil, por turnos (20 en total)
const MENSAJES_TUERQUITA = [
  ["bonito", "¡Qué bueno verle por aquí! Hoy va a salir todo bien."],
  ["dato", "Escríbame una placa y le digo en qué va ese auto."],
  ["bonito", "Cada auto que sale reparado es una familia más tranquila."],
  ["dato", "En cualquier lista, el buscador filtra mientras usted escribe."],
  ["bonito", "Paso a paso, tuerca a tuerca: así se hacen los grandes trabajos."],
  ["dato", "Lo guardado va por año y por mes: toque un mes para abrirlo."],
  ["bonito", "¡Gracias por cuidar tanto el taller! Se nota el cariño."],
  ["dato", "El botón «i» de arriba explica cómo usar la sección donde está."],
  ["bonito", "Usted le pone el corazón y yo le pongo los datos."],
  ["dato", "Toque una línea resumida para ver todos sus detalles."],
  ["bonito", "El trabajo en equipo hace que hasta el motor más terco arranque."],
  ["dato", "Los PDF se ven, se descargan o se imprimen sin salir del sistema."],
  ["bonito", "Si algo se complica, aquí estoy: para eso tengo las luces encendidas."],
  ["dato", "Con el sol o la luna de arriba cambia entre modo claro y oscuro."],
  ["bonito", "Hoy es un gran día para dejar todo reluciente."],
  ["dato", "Pregúnteme «¿cómo…?» y le explico paso a paso cómo hacerlo."],
  ["bonito", "Tómese un respiro cuando lo necesite: el taller también agradece a quien descansa."],
  ["dato", "Los números del menú le avisan lo que tiene pendiente."],
  ["bonito", "Saludos de su robot favorito. Bueno, del único robot del taller."],
  ["dato", "«Retraer todo» recoge las secciones del menú si le estorban."],
];
const globoTuerquita = Object.assign(document.createElement("div"), { id: "globo-tuerquita", className: "globo-tuerquita", hidden: true });
globoTuerquita.setAttribute("role", "status");
document.body.append(globoTuerquita);
let finGlobo;
function decirAlgo() {
  if (botonAsistente.getAttribute("aria-expanded") === "true") return; // con el chat abierto no hace falta
  const turno = (Number(leerGuardado("taller-globo", localStorage)) || 0) % MENSAJES_TUERQUITA.length;
  guardar("taller-globo", String((turno + 1) % MENSAJES_TUERQUITA.length), localStorage);
  const [tipo, texto] = MENSAJES_TUERQUITA[turno];
  globoTuerquita.className = `globo-tuerquita globo-${tipo}`;
  globoTuerquita.innerHTML = `${icono(tipo === "dato" ? "info" : "estrella")}<span>${esc(texto)}</span>`;
  globoTuerquita.hidden = false;
  clearTimeout(finGlobo);
  finGlobo = setTimeout(callarGlobo, 6000);
}
function callarGlobo() {
  clearTimeout(finGlobo);
  globoTuerquita.hidden = true;
}
botonAsistente.addEventListener("pointerenter", decirAlgo);
botonAsistente.addEventListener("focus", decirAlgo);
botonAsistente.addEventListener("pointerleave", () => { clearTimeout(finGlobo); finGlobo = setTimeout(callarGlobo, 1200); });
botonAsistente.addEventListener("blur", callarGlobo);
botonAsistente.addEventListener("click", callarGlobo);

const SALUDOS = [
  (n) => `¡Hola, ${n}! Soy Tuerquita. ¿En qué le ayudo hoy?`,
  (n) => `¡Qué gusto verle, ${n}! Ya tengo las luces encendidas.`,
  (n) => `¡Le doy la bienvenida al taller, ${n}! ¿Qué revisamos primero?`,
  (n) => `¡${n}, aquí Tuerquita! Escríbame una placa y le cuento cómo va ese auto.`,
  (n) => `¡Motores en marcha, ${n}! ¿Qué necesita saber?`,
  (n) => `¡Hola de nuevo, ${n}! Estaba ajustando mis tornillos mientras le esperaba.`,
  (n) => `¡A la orden, ${n}! Pregúnteme lo que quiera del taller.`,
  (n) => `¡Saludos, ${n}! Vengo con la batería llena.`,
  (n) => `¡Qué alegría, ${n}! Di un salto al verle entrar. ¿Por dónde empezamos?`,
  (n) => `¡Aquí estoy, ${n}! Puedo buscar datos o explicarle cómo hacer algo.`,
];
let conversacionAsistente = 0; // cambia al cerrar sesión: una respuesta tardía no llega a la cuenta siguiente
let burbujaSaludo = null;

/** Cada vez que se abre el chat toca el saludo siguiente; ninguno se repite hasta pasar por los diez. */
async function saludarAsistente() {
  const turno = (Number(leerGuardado("taller-saludo", localStorage)) || 0) % SALUDOS.length;
  guardar("taller-saludo", String((turno + 1) % SALUDOS.length), localStorage);
  const nombre = (esMecanico() ? estado.datos.perfil.nombre : estado.yo.nombre || estado.yo.username).split(" ")[0];
  const texto = SALUDOS[turno](nombre);
  // Si no se conversó desde el último saludo, el nuevo lo reemplaza en vez de acumularse
  if (burbujaSaludo && burbujaSaludo === mensajesAsistente.lastElementChild) burbujaSaludo.remove();
  const burbuja = burbujaSaludo = burbujaAsistente("asistente", `<p>${esc(texto)}</p>`);
  const conversacion = conversacionAsistente;
  alegrarRobot();
  try {
    const r = await api("/asistente", { metodo: "POST", datos: { pregunta: "hola" } });
    if (conversacion !== conversacionAsistente) return;
    burbuja.innerHTML = htmlRespuesta({ ...r, texto });
    if (burbuja === mensajesAsistente.lastElementChild) mensajesAsistente.scrollTop = mensajesAsistente.scrollHeight;
  } catch { /* el saludo ya se ve; solo faltan las sugerencias */ }
}

function abrirAsistente() {
  panelAsistente.hidden = false;
  botonAsistente.setAttribute("aria-expanded", "true");
  botonAsistente.classList.add("abierto");
  saludarAsistente();
  $("#asistente-pregunta").focus();
}

function cerrarAsistente() {
  panelAsistente.hidden = true;
  botonAsistente.setAttribute("aria-expanded", "false");
  botonAsistente.classList.remove("abierto");
}

/** Al cerrar sesión se borra la conversación: la próxima cuenta empieza de cero. */
function reiniciarAsistente() {
  cerrarAsistente();
  mensajesAsistente.innerHTML = "";
  burbujaSaludo = null;
  conversacionAsistente++;
}

function burbujaAsistente(lado, html) {
  const burbuja = document.createElement("div");
  burbuja.className = `burbuja burbuja-${lado}`;
  burbuja.innerHTML = html;
  mensajesAsistente.append(burbuja);
  mensajesAsistente.scrollTop = mensajesAsistente.scrollHeight;
  return burbuja;
}

function htmlRespuesta(r) {
  const acciones = r.acciones.filter((a) => estado.vistas[a.vista]);
  return `<p>${esc(r.texto)}</p>
    ${r.lineas.length ? (r.lineas.every((l) => /^\d+\. /.test(l))
      ? `<ol>${r.lineas.map((l) => `<li>${esc(l.replace(/^\d+\. /, ""))}</li>`).join("")}</ol>`
      : `<ul>${r.lineas.map((l) => `<li>${esc(l)}</li>`).join("")}</ul>`) : ""}
    ${acciones.length ? `<div class="asistente-acciones">${acciones.map((a) =>
      `<button type="button" class="boton boton-secundario boton-chico" data-ir-vista="${esc(a.vista)}">${esc(a.texto || `Ir a ${estado.vistas[a.vista].titulo}`)} ${icono("flecha")}</button>`).join("")}</div>` : ""}
    ${r.sugerencias.length ? `<div class="asistente-sugerencias">${r.sugerencias.map((s) =>
      `<button type="button" class="chip-sugerencia" data-sugerencia="${esc(s)}">${esc(s)}</button>`).join("")}</div>` : ""}`;
}

async function preguntarAsistente(pregunta, { mostrarPregunta = true } = {}) {
  if (mostrarPregunta) burbujaAsistente("usuario", `<p>${esc(pregunta)}</p>`);
  const escribiendo = burbujaAsistente("asistente", `<span class="escribiendo" aria-label="Escribiendo"><i></i><i></i><i></i></span>`);
  try {
    const [r] = await Promise.all([
      api("/asistente", { metodo: "POST", datos: { pregunta } }),
      new Promise((listo) => setTimeout(listo, 350)),  // una pausa corta para que se note que «piensa»
    ]);
    escribiendo.innerHTML = htmlRespuesta(r);
    alegrarRobot();
  } catch (error) {
    if (error instanceof ErrorSilencioso) return;
    escribiendo.innerHTML = `<p>${esc(error.message)}</p>`;
    escribiendo.classList.add("burbuja-error");
  }
  // Si la respuesta es larga, se muestra desde su inicio y no desde el final
  mensajesAsistente.scrollTop = Math.min(mensajesAsistente.scrollHeight, Math.max(0, escribiendo.offsetTop - 16));
}

botonAsistente.addEventListener("click", () => (panelAsistente.hidden ? abrirAsistente() : cerrarAsistente()));
$("#cerrar-asistente").addEventListener("click", () => { cerrarAsistente(); botonAsistente.focus(); });
$("#asistente-formulario").addEventListener("submit", (evento) => {
  evento.preventDefault();
  const campo = $("#asistente-pregunta");
  const pregunta = campo.value.trim();
  if (!pregunta) return;
  campo.value = "";
  preguntarAsistente(pregunta);
});
mensajesAsistente.addEventListener("click", (evento) => {
  const sugerencia = evento.target.closest("[data-sugerencia]");
  if (sugerencia) return preguntarAsistente(sugerencia.dataset.sugerencia);
  const ir = evento.target.closest("[data-ir-vista]");
  if (ir) {
    location.hash = `#/${ir.dataset.irVista}`;
    if (matchMedia("(max-width: 560px)").matches) cerrarAsistente();
  }
});
panelAsistente.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape") { cerrarAsistente(); botonAsistente.focus(); }
});

iniciar();
