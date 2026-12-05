import { build } from "esbuild";
import { createHash } from "node:crypto";
import { copyFile, mkdir, readFile, rm, writeFile } from "node:fs/promises";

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

await writeFile("dist/assets/styles.css", `${await readFile("dist/assets/styles.css", "utf8")}\n${await readFile("src/laboratory.css", "utf8")}`);

const assetIdentity = async (path) => createHash("sha256").update(await readFile(path)).digest("hex").slice(0, 16);
const [scriptIdentity, styleIdentity] = await Promise.all([
  assetIdentity("dist/assets/app.js"),
  assetIdentity("dist/assets/styles.css")
]);
const index = await readFile("dist/index.html", "utf8");
await writeFile(
  "dist/index.html",
  index
    .replace('href="assets/styles.css"', `href="assets/styles.css?v=${styleIdentity}"`)
    .replace('src="assets/app.js"', `src="assets/app.js?v=${scriptIdentity}"`)
);
