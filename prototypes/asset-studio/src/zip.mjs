import { crc32, deflateRawSync, inflateRawSync } from 'node:zlib';

export function readZip(archive, limit) {
  const entries = new Map();
  let offset = 0;
  let total = 0;
  while (offset + 30 <= archive.length && archive.readUInt32LE(offset) === 0x04034b50) {
    const flags = archive.readUInt16LE(offset + 6);
    const method = archive.readUInt16LE(offset + 8);
    const packed = archive.readUInt32LE(offset + 18);
    const length = archive.readUInt32LE(offset + 22);
    const nameSize = archive.readUInt16LE(offset + 26);
    const nameEnd = offset + 30 + nameSize;
    const start = nameEnd + archive.readUInt16LE(offset + 28);
    const end = start + packed;
    total += length;
    if (flags & 9 || ![0, 8].includes(method) || end > archive.length || total > limit || entries.size >= 161) {
      throw new Error('Studio could not verify the package archive.');
    }
    const name = archive.subarray(offset + 30, nameEnd).toString('utf8');
    const input = archive.subarray(start, end);
    const bytes = method === 0 ? input : inflateRawSync(input, { maxOutputLength: Math.max(1, length) });
    if (entries.has(name) || bytes.length !== length || crc32(bytes) !== archive.readUInt32LE(offset + 14)) {
      throw new Error('The package contains an invalid file entry.');
    }
    entries.set(name, bytes);
    offset = end;
  }
  if (offset + 4 > archive.length || archive.readUInt32LE(offset) !== 0x02014b50) throw new Error('The package directory could not be verified.');
  return entries;
}

// Stable names, order, compression and DOS timestamps for identical approved inputs.
export function createZip(files) {
  const data = [];
  const directory = [];
  let offset = 0;
  let directorySize = 0;
  for (const { name, bytes } of files) {
    const filename = Buffer.from(name);
    const compressed = deflateRawSync(bytes, { level: 6 });
    const crc = crc32(bytes);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50);
    local.writeUInt16LE(20, 4);
    local.writeUInt16LE(0x800, 6);
    local.writeUInt16LE(8, 8);
    local.writeUInt16LE(33, 12);
    local.writeUInt32LE(crc, 14);
    local.writeUInt32LE(compressed.length, 18);
    local.writeUInt32LE(bytes.length, 22);
    local.writeUInt16LE(filename.length, 26);

    const central = Buffer.alloc(46);
    central.writeUInt32LE(0x02014b50);
    central.writeUInt16LE(20, 4);
    central.writeUInt16LE(20, 6);
    central.writeUInt16LE(0x800, 8);
    central.writeUInt16LE(8, 10);
    central.writeUInt16LE(33, 14);
    central.writeUInt32LE(crc, 16);
    central.writeUInt32LE(compressed.length, 20);
    central.writeUInt32LE(bytes.length, 24);
    central.writeUInt16LE(filename.length, 28);
    central.writeUInt32LE(offset, 42);
    data.push(local, filename, compressed);
    directory.push(central, filename);
    offset += local.length + filename.length + compressed.length;
    directorySize += central.length + filename.length;
  }
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50);
  end.writeUInt16LE(files.length, 8);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(directorySize, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...data, ...directory, end]);
}
