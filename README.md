# Implementación Vectorizada de Regresión Lineal en WebGPU y Evaluación de Rendimiento frente a TensorFlow

Proyecto final académico de maestría.

## Objetivo general

Implementar un algoritmo de regresión lineal vectorizada utilizando WebGPU y WGSL, y comparar su rendimiento frente a TensorFlow.

## Estado actual

**Etapa 4 completada: implementación matemática de la regresión lineal simple en WebGPU.**
La aplicación incluye:
1. Una página inicial descriptiva.
2. Una sección de diagnóstico de WebGPU con inspección de adaptador, dispositivo, features y límites.
3. Una sección interactiva de suma vectorial paralela en WGSL ($C = A + B$).
4. Una sección de regresión lineal simple ($y = mx + b$) ejecutada íntegramente en WebGPU/WGSL (cálculo de $\bar{x}$, $\bar{y}$, $m$ y $b$ mediante 4 pasos de cómputo con reducción paralela) y validada numéricamente frente a JavaScript en CPU (10 y 1,000 observaciones).

Todavía no incluye descenso de gradiente, TensorFlow ni benchmarking formal. Las etapas siguientes están en [docs/ROADMAP.md](docs/ROADMAP.md).

## Tecnologías

Usadas actualmente:

- Node.js y npm: ejecutan las herramientas y administran dependencias.
- TypeScript: JavaScript con tipos para detectar errores antes de ejecutar.
- Vite: servidor de desarrollo y empaquetador.
- HTML y CSS: estructura y estilo de la interfaz.
- WebGPU y WGSL: cómputo paralelo en GPU mediante shaders de cómputo.

Previstas para etapas posteriores:

- TensorFlow.js (comparación).
- Python (implementación de referencia).
- Typst con plantilla Springer LNCS (artículo científico).

## Requisitos

- Node.js 20.19 o superior.
- npm.
- Un navegador moderno (Chrome o Edge).

Versiones con las que se desarrolló: ver [docs/ENVIRONMENT.md](docs/ENVIRONMENT.md).

## Cómo ejecutar la aplicación

Desde la terminal de Visual Studio Code, en la carpeta del proyecto:

```powershell
cd C:\proyecto_final
npm install        # solo la primera vez: descarga las dependencias
npm run dev        # inicia el servidor de desarrollo
```

Abre en el navegador la dirección que muestra Vite, normalmente <http://localhost:5173/>.
Para detener el servidor, presiona `Ctrl + C`.

## Comandos disponibles

| Comando | Qué hace |
|---|---|
| `npm run dev` | Inicia el servidor de desarrollo con recarga automática. |
| `npm run typecheck` | Verifica los tipos de TypeScript sin generar archivos. |
| `npm run build` | Verifica los tipos y genera la versión final en `dist/`. |
| `npm run preview` | Sirve localmente la versión generada por `build`. |

## Estructura

Consulta [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

