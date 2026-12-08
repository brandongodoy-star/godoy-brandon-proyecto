// Aplica el tema guardado (o el del sistema) antes de pintar, para que la página no parpadee.
// Va en un archivo aparte porque la política de seguridad (CSP) no deja correr scripts escritos dentro del HTML.
try {
  const tema = localStorage.getItem("taller-tema");
  document.documentElement.dataset.theme = tema || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
} catch (error) {}
