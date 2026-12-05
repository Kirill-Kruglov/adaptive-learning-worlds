import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

export const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
export const studioId = (kind) => kind + '-' + randomUUID();

async function atomicWrite(path, payload) {
  const temporary = path + '.' + randomUUID() + '.tmp';
  try {
    await writeFile(temporary, payload, { flag: 'wx', mode: 0o600 });
    await rename(temporary, path);
  } finally {
    await rm(temporary, { force: true });
  }
}

export class LocalStorage {
  constructor(root) {
    this.root = root;
    this.index = join(root, 'index.json');
    this.activities = Promise.resolve();
  }

  async open() {
    await Promise.all(['general', 'restricted', 'exports'].map((name) =>
      mkdir(join(this.root, name), { recursive: true, mode: 0o700 })));
    try {
      this.data = JSON.parse(await readFile(this.index, 'utf8'));
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      this.data = { version: 1, projects: {} };
    }
    if (this.data.version !== 1 || !this.data.projects || Array.isArray(this.data.projects)
      || typeof this.data.projects !== 'object') throw new Error('This workspace needs a version of Asset Studio that understands its index.');
    return this;
  }

  async read() {
    await this.activities;
    return structuredClone(this.data);
  }

  mutate(change) {
    const work = this.activities.then(async () => {
      const next = structuredClone(this.data);
      const result = await change(next);
      await atomicWrite(this.index, JSON.stringify(next, null, 2) + '\n');
      this.data = next;
      return structuredClone(result);
    });
    this.activities = work.catch(() => {});
    return work;
  }

  async putMedia(bytes, access = 'general') {
    const hash = digest(bytes);
    if (!['general', 'restricted'].includes(access)) throw new TypeError('Unknown media access class.');
    await atomicWrite(join(this.root, access, hash), bytes);
    return hash;
  }

  media(hash, access = 'general') {
    if (!/^[a-f0-9]{64}$/.test(hash) || !['general', 'restricted'].includes(access)) throw new TypeError('Invalid media reference.');
    return readFile(join(this.root, access, hash));
  }

  async putExport(id, bytes) {
    await atomicWrite(join(this.root, 'exports', id + '.zip'), bytes);
  }

  package(id) {
    return readFile(join(this.root, 'exports', id + '.zip'));
  }
}
