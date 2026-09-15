import { build } from "esbuild";
import { copyFile, mkdir, rm } from "node:fs/promises";

await rm("dist", { recursive: true, force: true });
await mkdir("dist/assets", { recursive: true });
await Promise.all([
  copyFile("index.html", "dist/index.html"),
  copyFile("src/styles.css", "dist/assets/styles.css"),
  build({
    entryPoints: ["src/main.tsx"],
    bundle: true,
    outfile: "dist/assets/app.js",
    format: "esm",
    minify: true,
    sourcemap: true,
    target: ["es2022"],
    jsx: "automatic"
  })
]);
