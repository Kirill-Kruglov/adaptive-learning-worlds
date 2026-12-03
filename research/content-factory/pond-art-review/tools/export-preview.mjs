// Package the same preview as a single, fully offline HTML file.
import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = new URL('../', import.meta.url);
const runtime = new URL('../../../../prototypes/living-world/', import.meta.url);
const require = createRequire(new URL('package.json', runtime));
const viteRequire = createRequire(require.resolve('vite/package.json'));
const { rolldown } = await import(pathToFileURL(viteRequire.resolve('rolldown')));

const [output] = process.argv.slice(2);
if (!output) throw new Error('Supply a destination path for the standalone HTML.');
const read = (path) => readFile(new URL(path, root), 'utf8');
async function webp(path) {
  return `data:image/webp;base64,${(await readFile(new URL(path, root))).toString('base64')}`;
}

const manifest = JSON.parse(await read('assets/manifest.json'));
const textures = { a: {}, b: {} };
for (const file of Object.keys(manifest.files)) {
  const [pack, filename] = file.split('/');
  textures[pack][filename.slice(0, -5)] = await webp(`assets/${file}`);
}

const bundle = await rolldown({ input: fileURLToPath(new URL('preview.js', root)), platform: 'browser' });
let code;
try {
  const result = await bundle.generate({ format: 'iife' });
  code = result.output[0].code;
} finally {
  await bundle.close();
}

const styles = await Promise.all([readFile(new URL('src/style.css', runtime), 'utf8'), read('preview.css')]);
const inline = `<style>${styles.join('\n')}</style>\n<script>
globalThis.pondReviewFiles = ${JSON.stringify({ textures, frames: manifest.frames })};
${code.replaceAll('</script', '<\\/script')}
</script>`;
const source = await read('index.html');
const html = source.replace(/  <link rel="stylesheet".*\n/g, '')
  .replace(/  <script type="module".*\n/, '')
  .replace('</body>', () => `${inline}\n</body>`);
const environments = await webp('contact-sheets/environments.webp');
const sprites = await webp('contact-sheets/sprites.webp');
await writeFile(output, html
  .replace('href="./contact-sheets/environments.webp"', `href="${environments}" download="pond-environments.webp"`)
  .replace('href="./contact-sheets/sprites.webp"', `href="${sprites}" download="pond-sprites.webp"`));
console.log(output);
