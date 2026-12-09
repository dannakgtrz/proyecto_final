#!/usr/bin/env node
// Arnés reproducible de pruebas y benchmarks WebGPU (Chrome/Chromium + Playwright).
//
// Levanta el servidor de desarrollo de Vite, abre bench.html en Chrome controlado por
// Playwright y ejecuta las suites expuestas en window.__bench (src/bench/benchEntry.ts).
// Los resultados (reales, sin imputación) se guardan en results/automated/.
//
// Uso:
//   node scripts/webgpu-harness.mjs validate              # validación numérica WGSL (exit 1 si falla)
//   node scripts/webgpu-harness.mjs workgroup --reps 10   # barrido de tamaño de workgroup
//   node scripts/webgpu-harness.mjs real --reps 10        # datasets reales (WebGPU + TF.js)
//   node scripts/webgpu-harness.mjs convergence           # curva MSE por época (WGSL vs f64)
//   node scripts/webgpu-harness.mjs env                   # adaptador detectado
// Opciones:
//   --quick             Casos reducidos (prueba de humo del arnés, p. ej. con --software).
//   --software          Fuerza el adaptador de software SwiftShader (sin GPU: solo correctitud).
//   --headed            Abre una ventana visible de Chrome.
//   --browser-path P    Ejecutable de Chrome/Chromium (por defecto: Chrome instalado, canal "chrome").
//   --reps N --warmups N --tfjs webgpu,webgl,cpu --out DIR --tag TEXTO

import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createServer } from "vite";
import { chromium } from "playwright-core";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

function parseArgs(argv) {
  const opts = { suite: argv[0] ?? "validate", quick: false, software: false, headed: false, reps: 5, warmups: 1, tfjs: "webgpu,webgl", out: path.join(ROOT, "results", "automated"), tag: "", browserPath: process.env.CHROME_PATH ?? "" };
  for (let k = 1; k < argv.length; k++) {
    const a = argv[k];
    if (a === "--software") opts.software = true;
    else if (a === "--quick") opts.quick = true;
    else if (a === "--headed") opts.headed = true;
    else if (a === "--reps") opts.reps = Number(argv[++k]);
    else if (a === "--warmups") opts.warmups = Number(argv[++k]);
    else if (a === "--tfjs") opts.tfjs = argv[++k];
    else if (a === "--out") opts.out = path.resolve(argv[++k]);
    else if (a === "--tag") opts.tag = argv[++k];
    else if (a === "--browser-path") opts.browserPath = argv[++k];
    else throw new Error(`Opción desconocida: ${a}`);
  }
  return opts;
}

function toCsv(rows) {
  if (rows.length === 0) return "";
  const cols = [...new Set(rows.flatMap((r) => Object.keys(r)))];
  const esc = (v) => {
    if (v === null || v === undefined) return "";
    const s = typeof v === "number" ? (Number.isInteger(v) ? String(v) : v.toPrecision(9)) : String(v);
    return /[",\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
  };
  return [cols.join(","), ...rows.map((r) => cols.map((c) => esc(r[c])).join(","))].join("\n") + "\n";
}

function median(xs) {
  const s = [...xs].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

// Configuraciones (mismas semillas y η que las Etapas 5–7).
const CROSS_CHECK_CASES = [
  { sampleCount: 1_000, featureCount: 2, epochs: 100, learningRate: 0.1 },
  { sampleCount: 10_000, featureCount: 10, epochs: 100, learningRate: 0.1 },
  { sampleCount: 10_000, featureCount: 100, epochs: 50, learningRate: 0.1 },
  { sampleCount: 100_000, featureCount: 50, epochs: 20, learningRate: 0.1 },
  { sampleCount: 1_000_000, featureCount: 2, epochs: 10, learningRate: 0.1 },
];
const WORKGROUP_CASES = [
  { sampleCount: 10_000, featureCount: 10, epochs: 100, learningRate: 0.1 },
  { sampleCount: 100_000, featureCount: 50, epochs: 50, learningRate: 0.1 },
  { sampleCount: 1_000_000, featureCount: 10, epochs: 50, learningRate: 0.1 },
  { sampleCount: 1_000_000, featureCount: 100, epochs: 30, learningRate: 0.1 },
];
const WORKGROUP_SIZES = [32, 64, 128, 256];
// Debe coincidir con REAL_DATASET_PROTOCOL en python/run_real_datasets.py.
const REAL_PROTOCOL = { names: ["diabetes", "california_housing"], epochs: 1000, learningRate: 0.2 };

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);

  const server = await createServer({ root: ROOT, logLevel: "error", server: { port: 0, strictPort: false } });
  await server.listen();
  const url = `${server.resolvedUrls.local[0]}bench.html`;

  const args = ["--enable-unsafe-webgpu", "--disable-dawn-features=disallow_unsafe_apis"];
  if (process.platform === "linux") args.push("--enable-features=Vulkan");
  if (opts.software) args.push("--use-webgpu-adapter=swiftshader", "--use-angle=swiftshader");
  const launchOpts = { headless: !opts.headed, args };
  if (opts.browserPath) launchOpts.executablePath = opts.browserPath;
  else launchOpts.channel = "chrome";

  const browser = await chromium.launch(launchOpts);
  let exitCode = 0;
  try {
    const page = await browser.newPage();
    page.on("console", (m) => { if (m.type() === "error") console.error(`[navegador] ${m.text()}`); });
    page.on("pageerror", (e) => console.error(`[navegador] ${e.message}`));
    await page.goto(url);
    await page.waitForFunction(() => window.__benchReady === true, null, { timeout: 60_000 });
    page.setDefaultTimeout(0);

    const env = await page.evaluate(() => window.__bench.env());
    const adapterTag = `${env.vendor || "unknown"}-${env.architecture || "unknown"}`.replace(/[^a-z0-9-]/gi, "_");
    console.log(`Adaptador: ${env.vendor} / ${env.architecture} (fallback=${env.is_fallback_adapter}, timestamp-query=${env.timestamp_query})`);
    console.log(`Navegador: ${env.user_agent}`);
    if (env.is_fallback_adapter) {
      console.warn("AVISO: adaptador de software (fallback). Los tiempos NO representan una GPU real; use los resultados solo para correctitud.");
    }

    await mkdir(opts.out, { recursive: true });
    const base = path.join(opts.out, `${opts.suite}_${adapterTag}${opts.tag ? `_${opts.tag}` : ""}_${stamp}`);
    const save = async (suffix, rows) => {
      await writeFile(`${base}${suffix}.csv`, toCsv(rows), "utf-8");
      console.log(`→ ${path.relative(ROOT, `${base}${suffix}.csv`)} (${rows.length} filas)`);
    };
    await writeFile(`${base}_env.json`, JSON.stringify({ ...env, suite: opts.suite, options: { ...opts, out: undefined }, timestamp: new Date().toISOString() }, null, 2));

    if (opts.suite === "env") {
      // Solo diagnóstico.
    } else if (opts.suite === "validate") {
      const math = await page.evaluate(() => window.__bench.mathSuite());
      await save("_math_suite", math);
      for (const r of math) console.log(`  [${r.passed ? "OK " : "FALLO"}] ${r.case_id}: MSE=${Number(r.mse).toExponential(3)} R²=${Number(r.r2).toFixed(6)} |Δβ|max=${Number(r.max_coef_error_vs_true).toExponential(2)}`);
      const xc = await page.evaluate(([c, w]) => window.__bench.crossCheck(c, w), [CROSS_CHECK_CASES, WORKGROUP_SIZES]);
      await save("_cross_check_f64", xc);
      for (const r of xc) console.log(`  [${r.passed ? "OK " : "FALLO"}] N=${r.samples_n} D=${r.features_d} WG=${r.workgroup_size}: |Δβ|rel=${Number(r.max_coef_rel_diff_vs_f64).toExponential(2)} ΔMSE_rel=${Number(r.mse_rel_diff).toExponential(2)} Δhist_rel=${Number(r.max_loss_history_rel_diff).toExponential(2)}`);
      const failed = [...math, ...xc].filter((r) => !r.passed).length;
      console.log(failed === 0 ? `VALIDACIÓN SUPERADA (${math.length + xc.length} casos)` : `VALIDACIÓN FALLIDA: ${failed} casos`);
      exitCode = failed === 0 ? 0 : 1;
    } else if (opts.suite === "workgroup") {
      const cases = opts.quick ? [{ sampleCount: 10_000, featureCount: 10, epochs: 10, learningRate: 0.1 }] : WORKGROUP_CASES;
      const rows = await page.evaluate(([c, w, wu, r]) => window.__bench.workgroupSweep(c, w, wu, r), [cases, WORKGROUP_SIZES, opts.warmups, opts.reps]);
      await save("", rows);
      for (const c of cases) {
        const parts = WORKGROUP_SIZES.map((wg) => {
          const ms = rows.filter((r) => r.run_type === "repetition" && r.samples_n === c.sampleCount && r.features_d === c.featureCount && r.workgroup_size === wg).map((r) => r.ms_per_epoch);
          return `WG${wg}=${median(ms).toFixed(3)}`;
        });
        console.log(`  N=${c.sampleCount} D=${c.featureCount} ms/época (mediana): ${parts.join("  ")}`);
      }
    } else if (opts.suite === "real") {
      const backends = opts.tfjs ? opts.tfjs.split(",").filter(Boolean) : [];
      const rows = await page.evaluate(([p, b, wu, r]) => window.__bench.realDatasets(p.names, p.epochs, p.learningRate, b, wu, r), [REAL_PROTOCOL, backends, opts.warmups, opts.reps]);
      await save("", rows);
      for (const name of REAL_PROTOCOL.names) {
        for (const impl of [...new Set(rows.map((r) => r.implementation))]) {
          const sel = rows.filter((r) => r.dataset === name && r.implementation === impl && r.run_type === "repetition");
          if (sel.length === 0) continue;
          console.log(`  ${name} | ${impl}: MSE=${Number(sel[0].mse).toFixed(6)} (OLS ${Number(sel[0].ols_mse).toFixed(6)}) R²=${Number(sel[0].r2).toFixed(6)} entrenamiento mediana=${median(sel.map((r) => r.gpu_execution_time_ms)).toFixed(2)} ms`);
        }
      }
    } else if (opts.suite === "convergence") {
      const all = [];
      for (const c of [{ sampleCount: 100_000, featureCount: 10, epochs: 100, learningRate: 0.1 }, { sampleCount: 100_000, featureCount: 100, epochs: 100, learningRate: 0.1 }]) {
        all.push(...(await page.evaluate((cc) => window.__bench.convergence(cc), c)));
      }
      await save("", all);
    } else {
      throw new Error(`Suite desconocida: ${opts.suite}`);
    }
  } finally {
    await browser.close();
    await server.close();
  }
  process.exit(exitCode);
}

main().catch((e) => {
  console.error(e);
  process.exit(2);
});
