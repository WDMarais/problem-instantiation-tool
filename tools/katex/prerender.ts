// Static KaTeX rendering for the self-contained sheet pipeline.
//
// KaTeX is pinned in deno.json (npm:katex@0.16.11); this script is the only
// thing that touches it. Its modes:
//
//   deno run -A --config tools/katex/deno.json tools/katex/prerender.ts style
//       → prints the KaTeX stylesheet with every font inlined as a base64
//         woff2 data URI, wrapped in a <style> tag.
//
//   deno run ... prerender.ts render   (JSON [{tex, display}] on stdin)
//       → prints the rendered-HTML array (order preserved). A tex that fails
//         comes back as a "KaTeX FAIL:" marker so the Python caller can raise.
//
//   deno run ... prerender.ts serve
//       → the render mode, kept running: each line on stdin is a JSON job
//         array, answered by one line on stdout (JSON escapes newlines, so a
//         line is a whole reply). Saves starting Deno for every page.
//
//   deno run ... prerender.ts dist
//       → prints the package's dist directory, where the stylesheet and fonts
//         are, for a site that serves them as files rather than inlining them.
//
// createRequire resolves a real filesystem path into the Deno-materialised
// node_modules, so the CSS + fonts read with plain Deno.readFile — no unstable
// import attributes, no vendored assets.

import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import katex from "katex";

const require = createRequire(import.meta.url);
const distDir = dirname(require.resolve("katex"));

// woff2 first, then the woff/ttf alternatives up to ; or } — keep only woff2.
const FONT_SRC = /src:url\(fonts\/([^)]+\.woff2)\)\s*format\("woff2"\)[^;}]*/g;

function toBase64(bytes: Uint8Array): string {
  let bin = "";
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin);
}

async function emitStyle(): Promise<string> {
  const css = await Deno.readTextFile(join(distDir, "katex.min.css"));
  const names = new Set<string>();
  for (const m of css.matchAll(FONT_SRC)) names.add(m[1]);
  const b64 = new Map<string, string>();
  for (const name of names) {
    b64.set(name, toBase64(await Deno.readFile(join(distDir, "fonts", name))));
  }
  const inlined = css.replace(
    FONT_SRC,
    (_full, name) => `src:url(data:font/woff2;base64,${b64.get(name)}) format("woff2")`,
  );
  return `<style>${inlined}</style>`;
}

function renderJobs(jobs: { tex: string; display: boolean }[]): string[] {
  return jobs.map((j) => {
    try {
      return katex.renderToString(j.tex, {
        throwOnError: true,
        displayMode: j.display,
        // term ticks on memo lines (worksheets/paper.py _TERM_TICK_TEX), nothing else
        trust: (ctx) => ctx.command === "\\htmlClass" && ctx.class === "mt",
      });
    } catch (e) {
      return `KaTeX FAIL: ${j.tex} :: ${(e as Error).message}`;
    }
  });
}

// Deno.stdout.write may take only part of a large reply into a full pipe
async function writeAll(bytes: Uint8Array): Promise<void> {
  let n = 0;
  while (n < bytes.length) n += await Deno.stdout.write(bytes.subarray(n));
}

const mode = Deno.args[0];
const enc = new TextEncoder();
if (mode === "style") {
  await Deno.stdout.write(enc.encode(await emitStyle()));
} else if (mode === "render") {
  const input = await new Response(Deno.stdin.readable).text();
  await Deno.stdout.write(enc.encode(JSON.stringify(renderJobs(JSON.parse(input)))));
} else if (mode === "serve") {
  let buf = "";
  for await (const chunk of Deno.stdin.readable.pipeThrough(new TextDecoderStream())) {
    buf += chunk;
    let nl: number;
    while ((nl = buf.indexOf("\n")) >= 0) {
      const line = buf.slice(0, nl);
      buf = buf.slice(nl + 1);
      const reply = JSON.stringify(renderJobs(JSON.parse(line))) + "\n";
      await writeAll(enc.encode(reply));
    }
  }
} else if (mode === "dist") {
  await Deno.stdout.write(enc.encode(distDir));
} else {
  console.error("usage: prerender.ts style|render|serve|dist");
  Deno.exit(2);
}
