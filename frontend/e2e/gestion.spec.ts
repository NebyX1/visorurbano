import { execFileSync } from "node:child_process";
import { createHmac, randomBytes } from "node:crypto";
import { expect, test, type Page } from "@playwright/test";

// La cuenta solo existe en DEMO. No se persisten contraseñas, semillas, cookies ni trazas.
test.use({ trace: "off", video: "off", screenshot: "off" });
const grupo = randomBytes(6).toString("hex");
const password = randomBytes(24).toString("hex");
const secret = randomBytes(20);
const alfabeto = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
const binario = Array.from(secret, (b) => b.toString(2).padStart(8, "0")).join(
  "",
);
const base32 = binario
  .match(/.{5}/g)!
  .map((b) => alfabeto[parseInt(b, 2)])
  .join("");
const email = (perfil: string) => perfil + "+" + grupo + "@ensayo.invalid";

test("Minas · iniciar desde calles, ingresar y conservar el padrón de Catastro", async ({
  page,
}) => {
  const lote = randomBytes(6).toString("hex");
  cli("usuarios-demo", "--grupo", lote);
  try {
    await page.goto("/?datos=ide&numero=4063");
    await expect(
      page.getByRole("heading", { name: "Padrón 4063" }),
    ).toBeVisible();
    await boton(page, "Mapa base").click();
    await boton(page, "Calles").click();
    await expect(page.locator(".vuelo-minas")).toHaveCount(0);
    await boton(page, "Trámites").click();
    await expect(page.getByRole("dialog")).toContainText("padrón 4063");
    await page.keyboard.press("Escape");
    await boton(page, "Iniciar trámite").click();
    const acceso = page.getByRole("dialog");
    await acceso
      .getByLabel("Correo electrónico")
      .fill("solicitante+" + lote + "@ensayo.invalid");
    await acceso.getByLabel("Contraseña", { exact: true }).fill(password);
    await acceso.getByRole("button", { name: "Ingresar", exact: true }).click();
    await expect(
      page.getByRole("heading", { name: "Nuevo trámite" }),
    ).toBeVisible();
    await expect(
      page.getByRole("heading", { name: "Padrón 4063" }),
    ).toBeVisible();
    await expect(
      page.getByText(/Trámite de prueba sin validez oficial/),
    ).toBeVisible();
    await page
      .getByLabel("Detalle de la solicitud")
      .fill("Consulta de ensayo sobre el Teatro Lavalleja.");
    const respuesta = page.waitForResponse(
      (r) =>
        r.request().method() === "POST" &&
        r.url().endsWith("/api/v1/expedientes"),
    );
    await boton(page, "Crear borrador").click();
    const creada = await respuesta;
    expect(creada.status()).toBe(201);
    const exp = await creada.json();
    expect(exp.padron).toBe("4063");
    expect(exp.version_normativa).toBeNull();
    await expect(
      page.getByRole("heading", { name: /^Borrador / }),
    ).toBeVisible();
    await boton(page, "Volver al mapa").click();
    await expect(page.locator(".ficha")).toContainText("Teatro Lavalleja");
    await expect(page.locator(".vuelo-minas")).toHaveCount(0);
    await boton(page, "Mapa base").click();
    await boton(page, "Foto aérea").click();
    await expect(
      page.locator(".vuelo-minas img.leaflet-tile-loaded").first(),
    ).toBeInViewport();
    await boton(page, "Iniciar trámite").click();
    await expect(
      page.getByRole("heading", { name: "Padrón 4063" }),
    ).toBeVisible();
  } finally {
    cli("cerrar-grupo-demo", lote);
  }
});

function codigo() {
  const buf = Buffer.alloc(8);
  buf.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
  const digest = createHmac("sha1", secret).update(buf).digest();
  return ((digest.readUInt32BE(digest[19] & 15) & 0x7fffffff) % 1000000)
    .toString()
    .padStart(6, "0");
}
function cli(accion: string, ...args: string[]) {
  execFileSync(
    "docker",
    [
      "compose",
      "exec",
      "-T",
      "-e",
      "VU_DEMO_PASSWORD",
      "-e",
      "VU_DEMO_OTP",
      "backend",
      "flask",
      accion,
      ...args,
    ],
    {
      cwd: "..",
      env: { ...process.env, VU_DEMO_PASSWORD: password, VU_DEMO_OTP: base32 },
      stdio: ["ignore", "ignore", "pipe"],
      windowsHide: true,
    },
  );
}
const boton = (p: Page, nombre: string) =>
  p.getByRole("button", { name: nombre, exact: true });
const captura = async (p: Page, nombre: string) => {
  await p.evaluate(() => document.fonts.ready.then(() => undefined));
  await p.screenshot({
    path: "../docs/manuales/capturas/" + nombre + ".png",
    animations: "disabled",
  });
};

async function abrir(p: Page, numero: string) {
  if (await boton(p, "Volver a la bandeja").isVisible())
    await boton(p, "Volver a la bandeja").click();
  await p.getByRole("searchbox", { name: "Buscar" }).fill(numero);
  await boton(p, "Buscar").click();
  await p.locator(".g-item").filter({ hasText: numero }).click();
  await expect(
    p.getByRole("heading", { name: numero, exact: true }),
  ).toBeVisible();
}

async function actuar(
  p: Page,
  accion: string,
  estado: string,
  motivo?: string,
) {
  await boton(p, accion).click();
  if (motivo) {
    if (accion === "Derivar")
      await p.getByLabel("Área de destino").selectOption({ label: "Obras" });
    if (accion === "Observar")
      await p
        .getByLabel("Documento a corregir")
        .selectOption({ label: "Anexo" });
    await p.getByLabel("Motivo", { exact: true }).fill(motivo);
    await boton(p, "Confirmar").click();
  }
  await expect(p.locator(".g-status")).toHaveText(estado);
}

async function adjuntar(p: Page, nombre: string, version: number) {
  const imagen = await p
    .getByRole("heading", { name: nombre, exact: true })
    .screenshot();
  await p.locator("input[type=file]").setInputFiles({
    name: "anexo.png",
    mimeType: "image/png",
    buffer: imagen,
  });
  await boton(p, "Adjuntar").click();
  await expect(
    p.getByText("Anexo · v" + version, { exact: true }),
  ).toBeVisible();
}

async function probarFormulario(admin: Page, persona: Page, padron: number) {
  const nombre = "Formulario de ensayo " + grupo;
  const titulo = "Superficie solicitada en m²";
  await boton(admin, "Crear trámite").click();
  await admin.getByLabel("Nombre local").fill(nombre);
  await admin
    .getByLabel("Referencia original")
    .fill("Ensayo de campo numérico");
  await admin.locator("select[name=area]").selectOption("Urbanismo");
  await boton(admin, "Agregar campo").click();
  await admin.getByLabel("Clave", { exact: true }).fill("superficie");
  await admin.getByLabel("Etiqueta", { exact: true }).fill(titulo);
  await admin.getByLabel("Tipo de respuesta").selectOption("numero");
  await admin.getByLabel("Obligatorio al presentar").check();
  await admin.getByLabel("Habilitar el trámite").check();
  await admin
    .getByLabel("Motivo del cambio")
    .fill("Verificación local de formulario");
  await boton(admin, "Publicar versión").click();
  const editar = boton(admin, "Editar " + nombre);
  await expect(editar).toBeVisible();
  try {
    await persona.goto("/?padron=" + padron);
    await expect(persona.locator(".account")).toBeVisible();
    await boton(persona, "Iniciar trámite").click();
    await persona
      .getByRole("combobox", { name: "Trámite", exact: true })
      .selectOption({ label: nombre });
    await persona
      .getByLabel("Detalle de la solicitud")
      .fill("Ensayo de superficie");
    await boton(persona, "Crear borrador").click();
    await expect(
      persona.getByRole("heading", { name: /^Borrador / }),
    ).toBeVisible();
    await boton(persona, "Presentar").click();
    await expect(
      persona.getByText(/Antes de continuar, completá/),
    ).toBeVisible();
    await persona.getByLabel(titulo, { exact: true }).fill("38,75");
    await actuar(persona, "Presentar", "Presentado");
    await expect(persona.locator(".g-respuestas dd")).toHaveText("38,75");
  } finally {
    await editar.click();
    await admin.getByLabel("Habilitar el trámite").uncheck();
    await admin.getByLabel("Motivo del cambio").fill("Ensayo completo");
    await boton(admin, "Publicar versión").click();
    await expect(
      admin.locator(".g-entry").filter({ hasText: nombre }),
    ).toContainText("Inactivo");
  }
  await boton(persona, "Volver a la bandeja").click();
  await persona.locator(".g-item").filter({ hasText: nombre }).first().click();
  await expect(persona.locator(".g-respuestas dd")).toHaveText("38,75");
}

async function acuse(p: Page) {
  const documento = p
    .locator(".g-entry")
    .filter({ hasText: "Constancia de recepción" });
  const codigoPublico = await documento.locator("code").innerText();
  const espera = p.waitForEvent("download");
  await documento.getByRole("link").click();
  const archivo = await espera;
  expect(archivo.suggestedFilename()).toBe(codigoPublico + ".pdf");
  expect(await archivo.failure()).toBeNull();
}

async function filtrarEmisiones(
  p: Page,
  numero: string,
  canal: "web" | "ventanilla",
) {
  const respuesta = await p.request.get("/api/v1/expedientes", {
    params: { q: numero },
  });
  expect(respuesta.ok()).toBe(true);
  const expediente = (await respuesta.json()).items[0];
  const dia = new Intl.DateTimeFormat("sv-SE", {
    timeZone: "America/Montevideo",
  }).format(new Date(expediente.fecha));
  await boton(p, "Reportes").click();
  await p.getByRole("searchbox", { name: "Buscar" }).fill(numero);
  await p.getByText("Más filtros", { exact: true }).click();
  await p.getByLabel("Desde", { exact: true }).fill(dia);
  await p.getByLabel("Hasta", { exact: true }).fill(dia);
  await p.locator("select[name=tipo]").selectOption({ label: expediente.tipo });
  await p.locator("select[name=canal]").selectOption(canal);
  await p.getByRole("checkbox", { name: "Con resultado emitido" }).check();
  const informe = p.waitForResponse((r) => {
    const url = new URL(r.url());
    return (
      url.pathname === "/api/v1/reportes" &&
      url.searchParams.get("emitidos") === "1"
    );
  });
  await boton(p, "Buscar").click();
  const reporte = await informe;
  const filtros = new URL(reporte.url()).searchParams;
  expect(filtros.get("q")).toBe(numero);
  expect(filtros.get("desde")).toBe(dia);
  expect(filtros.get("hasta")).toBe(dia);
  expect(filtros.get("tipo")).toMatch(/^[1-9][0-9]*$/);
  expect(filtros.get("canal")).toBe(canal);
  expect((await reporte.json()).canales[canal]).toBe(1);
  for (const nombre of ["CSV", "XLSX"]) {
    await expect(p.getByRole("link", { name: nombre })).toHaveAttribute(
      "href",
      /emitidos=1/,
    );
  }
  await expect(
    p.getByRole("heading", { name: "Emisiones por mes y localidad" }),
  ).toBeVisible();
  await p
    .locator(".g-entry.g-link")
    .filter({ hasText: "Minas" })
    .first()
    .click();
  await expect(p.locator(".g-item")).toHaveCount(1);
  await expect(p.locator(".g-item")).toContainText(numero);
  await expect(p.locator(".g-item")).toContainText(
    canal === "web" ? "En línea" : "Presencial en ventanilla",
  );
  await expect(p.locator("input[name=mes_emision]")).toHaveValue(
    /^\d{4}-\d{2}$/,
  );
  await expect(p.locator("select[name=canal]")).toHaveValue(canal);
  await expect(
    p.getByRole("checkbox", { name: "Con resultado emitido" }),
  ).toBeChecked();
}

test(
  "TRA-02 y TRA-03 · expediente web observado y presencial derivado",
  { tag: "@gestion" },
  async ({ browser, request, baseURL }) => {
    test.setTimeout(150000);
    expect(baseURL).toBe(
      "http://127.0.0.1:" + (process.env.HTTP_PORT || "8189"),
    );
    const ready = await request.get("/api/v1/ready");
    expect((await ready.json()).ensayo).toBe(true);
    const resultados = await (
      await request.get("/api/v1/padrones?q=1234&localidad=Minas")
    ).json();
    const id = resultados.items[0].id;
    const abiertas: Page[] = [];
    async function ingresar(perfil: string, formulario = false) {
      const p = await browser.newPage({
        baseURL,
        locale: "es-UY",
        timezoneId: "America/Montevideo",
        viewport: { width: 1440, height: 900 },
      });
      abiertas.push(p);
      p.setDefaultTimeout(8000);
      if (perfil === "admin") {
        await p.goto("/admin/login");
        await p.getByLabel("Correo electrónico").fill(email(perfil));
        await p.getByLabel("Contraseña", { exact: true }).fill(password);
        const reto = await p
          .locator('label:has(input[name="captcha"])')
          .innerText();
        const suma = reto.match(/(\d) \+ (\d)/)!;
        await p
          .locator('input[name="captcha"]')
          .fill(String(Number(suma[1]) + Number(suma[2])));
        await boton(p, "Continuar").click();
        await p.getByLabel("Código de seis dígitos").fill(codigo());
        await boton(p, "Ingresar").click();
        await expect(p).toHaveURL(/\/admin\/dashboard$/);
      } else {
        await p.goto(formulario ? "/?padron=" + id : "/");
        await boton(p, formulario ? "Iniciar trámite" : "Ingresar").click();
        const dialogo = p.getByRole("dialog");
        await dialogo.getByLabel("Correo electrónico").fill(email(perfil));
        await dialogo.getByLabel("Contraseña", { exact: true }).fill(password);
        if (perfil !== "solicitante") {
          await dialogo.getByLabel(/Código de doble factor/).fill(codigo());
        }
        await dialogo
          .getByRole("button", { name: "Ingresar", exact: true })
          .click();
      }
      await expect(p.locator(".account")).toBeVisible();
      const menu = ["Expedientes", "Avisos"];
      if (formulario) menu.unshift("Nuevo trámite");
      if (perfil.startsWith("director") || perfil === "admin")
        menu.push("Reportes");
      if (perfil === "admin")
        menu.push("Trámites", "Usuarios", "Áreas", "Cartografía", "Auditoría");
      menu.push("Mi perfil");
      await expect(
        p.getByRole("navigation", { name: "Gestión" }).getByRole("button"),
      ).toHaveText(menu);
      return p;
    }
    cli("usuarios-demo", "--grupo", grupo);
    try {
      const persona = await ingresar("solicitante", true);
      await expect(
        persona.getByRole("heading", { name: "Padrón 1234" }),
      ).toBeVisible();
      await expect(persona.getByText("Minas", { exact: true })).toBeVisible();
      await persona
        .getByLabel("Detalle de la solicitud")
        .fill("Consulta de ensayo sobre una reforma en Minas.");
      await boton(persona, "Crear borrador").click();
      const borrador = await persona
        .getByRole("heading", { name: /^Borrador [0-9]+$/ })
        .innerText();
      await boton(persona, "Volver a la bandeja").click();
      await persona
        .locator(".g-item")
        .filter({ hasText: borrador })
        .first()
        .click();
      await expect(
        persona.getByRole("heading", { name: borrador, exact: true }),
      ).toBeVisible();
      const detalle = persona.getByLabel("Detalle de la solicitud");
      await expect(detalle).toBeEditable();
      await expect(detalle).toHaveValue(
        "Consulta de ensayo sobre una reforma en Minas.",
      );
      await expect(
        persona.getByRole("heading", {
          name: "Consulta de viabilidad · Urbanismo",
        }),
      ).toBeVisible();
      await expect(persona.locator(".g-grid")).toContainText(
        "Solicitante de ensayo",
      );
      await expect(persona.locator(".g-grid")).toContainText("1234 · Minas");
      await adjuntar(persona, "Adjuntos", 1);
      await expect(boton(persona, "Presentar")).toBeEnabled();
      await actuar(persona, "Presentar", "Presentado");
      await acuse(persona);
      const numero = await persona
        .getByRole("heading", { name: /^VU-/ })
        .innerText();
      const mesa = await ingresar("ventanilla");
      await abrir(mesa, numero);
      await actuar(mesa, "Recibir", "Recibido");
      const revision = await ingresar("revisor");
      await abrir(revision, numero);
      await actuar(revision, "Revisar", "En revisión");
      await captura(revision, "revision");
      await actuar(
        revision,
        "Observar",
        "Observado",
        "Adjuntá una versión legible del anexo.",
      );
      await abrir(persona, numero);
      await adjuntar(persona, "Historial", 2);
      await actuar(
        persona,
        "Subsanar",
        "En revisión",
        "Adjunto la corrección solicitada.",
      );
      await abrir(revision, numero);
      await expect(
        revision.getByText("Anexo · v2", { exact: true }),
      ).toBeVisible();
      await actuar(
        revision,
        "Elevar",
        "Elevado",
        "Revisé la segunda versión. Recomiendo aprobar la consulta de ensayo.",
      );
      const dir = await ingresar("director");
      await abrir(dir, numero);
      await captura(dir, "direccion");
      await actuar(
        dir,
        "Aprobar",
        "Aprobado",
        "Se acepta la corrección en este ejercicio.",
      );
      await actuar(dir, "Emitir", "Emitido");
      await actuar(dir, "Cerrar", "Cerrado");
      await filtrarEmisiones(dir, numero, "web");
      await boton(persona, "Avisos").click();
      await expect(
        persona
          .locator(".g-entry.g-link")
          .filter({ hasText: numero + " · cerrado" }),
      ).toBeVisible();
      await persona
        .locator(".g-entry.g-link")
        .filter({ hasText: numero + " · cerrado" })
        .click();
      await expect(
        persona.getByRole("heading", { name: numero, exact: true }),
      ).toBeVisible();
      const documento = persona
        .locator(".g-entry")
        .filter({ hasText: "Resultado de trámite" });
      const codigoPublico = await documento.locator("code").innerText();
      const descarga = persona.waitForEvent("download");
      await documento.getByRole("link").click();
      expect((await descarga).suggestedFilename()).toBe(codigoPublico + ".pdf");
      await persona.goto("/verificar");
      await persona.getByLabel("Código de verificación").fill(codigoPublico);
      await persona
        .getByRole("dialog")
        .getByRole("button", { name: "Verificar" })
        .click();
      await expect(
        persona.getByRole("status").filter({ hasText: "Resultado de trámite" }),
      ).toBeVisible();

      await mesa.goto("/?padron=" + id);
      await expect(mesa.locator(".account")).toBeVisible();
      await boton(mesa, "Iniciar trámite").click();
      await expect(
        mesa.getByRole("heading", { name: "Padrón 1234" }),
      ).toBeVisible();
      await mesa
        .getByLabel("Detalle de la solicitud")
        .fill("Consulta asistida de ensayo para el área de Obras.");
      await captura(mesa, "ventanilla");
      await mesa
        .getByLabel("Correo del solicitante")
        .fill(email("solicitante"));
      await boton(mesa, "Crear borrador").click();
      await actuar(mesa, "Presentar", "Presentado");
      await acuse(mesa);
      const numero2 = await mesa
        .getByRole("heading", { name: /^VU-/ })
        .innerText();
      await actuar(mesa, "Recibir", "Recibido");
      await boton(mesa, "Derivar").click();
      await mesa.getByLabel("Área de destino").selectOption({ label: "Obras" });
      await mesa
        .getByLabel("Motivo", { exact: true })
        .fill("Corresponde al área de Obras.");
      await boton(mesa, "Confirmar").click();
      await expect(
        mesa.getByRole("heading", { name: "Expedientes" }),
      ).toBeVisible();
      const obras = await ingresar("revisor-obras");
      await abrir(obras, numero2);
      await actuar(obras, "Revisar", "En revisión");
      await actuar(
        obras,
        "Elevar",
        "Elevado",
        "La propuesta de ensayo carece de detalle.",
      );
      const direccion = await ingresar("director-obras");
      await abrir(direccion, numero2);
      await actuar(
        direccion,
        "Rechazar",
        "Rechazado",
        "La solicitud de prueba no define el destino.",
      );
      await actuar(direccion, "Emitir", "Emitido");
      await actuar(direccion, "Cerrar", "Cerrado");
      await filtrarEmisiones(direccion, numero2, "ventanilla");
      await persona.goto("/");
      await expect(persona.locator(".account")).toBeVisible();
      await boton(persona, "Trámites").click();
      await abrir(persona, numero2);
      await expect(
        persona.getByText("La solicitud de prueba no define el destino."),
      ).toBeVisible();

      const admin = await ingresar("admin");
      const cabecera = admin.getByRole("banner");
      for (const width of [1081, 390, 320, 1440]) {
        await admin.setViewportSize({ width, height: 900 });
        await expect(cabecera).toHaveJSProperty("scrollWidth", width);
        await expect(cabecera.getByAltText("Visor Urbano")).toBeInViewport();
        await expect(
          cabecera.getByAltText("Bloomberg Philanthropies"),
        ).toBeInViewport();
        await expect(cabecera.getByTitle("Cerrar sesión")).toBeInViewport({
          ratio: 1,
        });
      }
      await boton(admin, "Usuarios").click();
      await expect(
        admin.getByRole("heading", { name: "Usuarios y permisos" }),
      ).toBeVisible();
      await admin.getByLabel("Buscar usuarios").fill(email("inexistente"));
      await expect(
        admin.getByText("Sin coincidencias.", { exact: true }),
      ).toBeVisible();
      await admin.getByLabel("Buscar usuarios").fill(email("ventanilla"));
      await admin
        .getByRole("combobox", { name: "Filtrar por rol" })
        .selectOption("ventanilla");
      await expect(
        admin.getByRole("button", { name: "Editar Ventanilla de ensayo" }),
      ).toBeVisible();
      await admin
        .getByRole("button", { name: "Editar Ventanilla de ensayo" })
        .click();
      await expect(admin.getByLabel("Nombre completo")).toHaveValue(
        "Ventanilla de ensayo",
      );
      await boton(admin, "Auditoría").click();
      await expect(
        admin.getByRole("heading", { name: "Últimos 200 eventos" }),
      ).toBeVisible();
      await admin
        .locator(".g-rule summary")
        .filter({ hasText: "Consultar usuario" })
        .first()
        .click();
      await expect(admin.locator(".g-rule[open]")).toContainText("Solicitud");
      await boton(admin, "Cartografía").click();
      await admin
        .getByRole("combobox", { name: "Capa", exact: true })
        .selectOption("padrones");
      await expect(boton(admin, "Guardar estilo")).toBeVisible();
      await captura(admin, "cartografia");
      await boton(admin, "Trámites").last().click();
      await expect(
        admin.getByText("Consulta de viabilidad", { exact: true }),
      ).toBeVisible();
      await captura(admin, "administracion");
      await probarFormulario(admin, persona, id);
      await boton(persona, "Mi perfil").click();
      await expect(
        persona.getByText(email("solicitante"), { exact: true }),
      ).toBeVisible();
      await persona.getByLabel("Contraseña actual").fill(password);
      const nueva = randomBytes(24).toString("hex");
      await persona.getByLabel("Contraseña nueva", { exact: true }).fill(nueva);
      await persona.getByLabel("Confirmar contraseña nueva").fill(nueva);
      await boton(persona, "Guardar contraseña").click();
      await expect(boton(persona, "Ingresar")).toBeVisible();
    } finally {
      await Promise.all(abiertas.map((p) => p.close()));
      cli("cerrar-grupo-demo", grupo);
    }
  },
);
