import { createHash } from 'node:crypto';
import { copyFile, mkdir, readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { build } from 'vite';

export const ownerBuild = { outDir: '.owner-review/dist' };

export async function buildOwnerReview(source) {
  const manifestPath = join(source, 'manifest.json');
  const manifest = JSON.parse(await readFile(manifestPath, 'utf8'));
  if (manifest.version !== 1) throw new Error('Expected the PR #19 art manifest.');
  const textures = ['a', 'b'].flatMap((pack) =>
    ['day', 'night', 'underwater', 'sprites', 'sprites-night'].map((name) => pack + '/' + name + '.webp'));
  for (const path of textures) {
    const data = await readFile(join(source, path));
    const hash = createHash('sha256').update(data).digest('hex');
    if (manifest.files?.[path]?.sha256 !== hash || manifest.files[path].bytes !== data.length) {
      throw new Error('Owner texture does not match the PR #19 manifest: ' + path);
    }
  }

  await build({ mode: 'owner-review', build: ownerBuild, clearScreen: false });
  for (const path of ['manifest.json', ...textures]) {
    const target = join(ownerBuild.outDir, 'assets', 'owner-review', path);
    await mkdir(dirname(target), { recursive: true });
    await copyFile(join(source, path), target);
  }
}
