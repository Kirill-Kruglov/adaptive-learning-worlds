import { crc32, deflateSync } from 'node:zlib';
import { digest } from './storage.mjs';

const palettes = [
  [[19, 28, 55], [44, 53, 92], [93, 112, 135], [29, 60, 79], [235, 199, 124], [246, 154, 112], [151, 141, 176], [239, 220, 171]],
  [[32, 27, 49], [74, 51, 89], [156, 114, 131], [57, 62, 88], [236, 179, 131], [209, 108, 121], [179, 145, 161], [245, 210, 166]],
  [[22, 40, 45], [45, 76, 73], [110, 141, 113], [34, 61, 67], [232, 195, 121], [212, 137, 96], [156, 159, 118], [245, 215, 155]],
];

function artwork(x, y, seed, phase) {
  const moonX = .72 + (seed % 7) / 100;
  if ((x - moonX) ** 2 + ((y - .25) * .67) ** 2 < .045 ** 2) return 7;
  const ridge = .57 + .08 * Math.sin(x * 7.5 + seed / 4) + .025 * Math.cos(x * 24);
  if (y > .72 + .041 * Math.cos(x * 9 + phase)) return 3;
  if (y > ridge) return 2;
  const lampX = .44 + .016 * Math.sin(phase);
  const lantern = Math.abs(x - lampX);
  if (lantern < .026 && Math.abs(y - .51) < .067) return 4;
  if (lantern < .038 && (Math.abs(y - .435) < .012 || Math.abs(y - .58) < .011)) return 5;
  if (lantern * lantern + ((y - .51) * .62) ** 2 < .10 ** 2) return 6;
  if (y < .42 && Math.sin(x * 445 + seed) * Math.cos(y * 673) > .998) return 7;
  return y < .32 ? 0 : 1;
}

const u16 = (value) => { const result = Buffer.alloc(2); result.writeUInt16LE(value); return result; };
const u32be = (value) => { const result = Buffer.alloc(4); result.writeUInt32BE(value); return result; };

function pngChunk(name, bytes) {
  const crcData = Buffer.concat([Buffer.from(name), bytes]);
  return Buffer.concat([u32be(bytes.length), crcData, u32be(crc32(crcData))]);
}

export function mockPng(seed = 1, width = 480, height = 300) {
  const palette = palettes[seed % palettes.length];
  const cells = Buffer.alloc((width * 3 + 1) * height);
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const offset = y * (width * 3 + 1) + x * 3 + 1;
      const px = x / width;
      const py = y / height;
      const tone = artwork(px, py, seed, 0);
      const grain = (x * 17 + y * 13 + x * y % 17) % 9 - 4;
      const bloom = Math.max(0, 1 - Math.hypot((px - .44) * 3.4, (py - .49) * 2.6));
      const highlight = tone === 6 || tone === 1 ? bloom * 18 : 0;
      for (let channel = 0; channel < 3; channel++) {
        cells[offset + channel] = Math.round(Math.min(255, Math.max(0, palette[tone][channel] + grain + highlight)));
      }
    }
  }
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    pngChunk('IHDR', Buffer.concat([u32be(width), u32be(height), Buffer.from([8, 2, 0, 0, 0])])),
    pngChunk('IDAT', deflateSync(cells)),
    pngChunk('IEND', Buffer.alloc(0)),
  ]);
}

export function mockGif(seed = 1) {
  const width = 112;
  const height = 72;
  const frames = [Buffer.from('GIF89a'), u16(width), u16(height), Buffer.from([0x82, 0, 0]),
    Buffer.from(palettes[seed % palettes.length].flat()), Buffer.from('21ff0b4e45545343415045322e300301000000', 'hex')];
  for (let frame = 0; frame < 8; frame++) {
    const phase = frame / 8 * Math.PI * 2;
    const codes = [];
    for (let position = 0; position < width * height; position++) {
      if (position % 4 === 0) codes.push(8);
      codes.push(artwork((position % width) / width, Math.floor(position / width) / height, seed, phase));
    }
    codes.push(9);
    const bytes = Buffer.alloc(Math.ceil(codes.length / 2));
    for (let i = 0; i < codes.length; i++) bytes[i >> 1] |= codes[i] << ((i % 2) * 4);
    frames.push(Buffer.from('21f9040410000000', 'hex'), Buffer.from([0x2c]), u16(0), u16(0), u16(width), u16(height), Buffer.from([0, 3]));
    for (let start = 0; start < bytes.length; start += 255) {
      const chunk = bytes.subarray(start, start + 255);
      frames.push(Buffer.from([chunk.length]), chunk);
    }
    frames.push(Buffer.from([0]));
  }
  return Buffer.concat([...frames, Buffer.from([0x3b])]);
}

export function mockWav(seed = 1) {
  const rate = 16000;
  const frames = rate * 2;
  const header = Buffer.alloc(44);
  header.write('RIFF');
  header.writeUInt32LE(36 + frames * 2, 4);
  header.write('WAVEfmt ', 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(1, 22);
  header.writeUInt32LE(rate, 24);
  header.writeUInt32LE(rate * 2, 28);
  header.writeUInt16LE(2, 32);
  header.writeUInt16LE(16, 34);
  header.write('data', 36);
  header.writeUInt32LE(frames * 2, 40);
  const audio = Buffer.alloc(frames * 2);
  for (let index = 0; index < frames; index++) {
    const position = index / rate;
    const t = position % .5;
    const frequency = 260 + (seed % 6) * 23 + Math.floor(position / .5) * 78;
    const envelope = Math.min(t * 80, 1) * Math.exp(-t * 9);
    audio.writeInt16LE(Math.round(Math.sin(2 * Math.PI * frequency * t) * envelope * 6000), index * 2);
  }
  return Buffer.concat([header, audio]);
}

export function mockOutput(kind, request, hashes, slots) {
  const hash = digest(JSON.stringify([kind, request.prompt, request.parameters, hashes, request.target_slot]));
  const seed = request.parameters.seed ?? Number.parseInt(hash.slice(0, 7), 16);
  return slots.map((slot) => {
    const variant = seed + (slot === 'detail' ? 1 : 0);
    const build = {
      image: ['image/png', () => mockPng(variant, slot === 'detail' ? 240 : 480, slot === 'detail' ? 150 : 300)],
      animation: ['image/gif', () => mockGif(variant)],
      audio: ['audio/wav', () => mockWav(variant)],
    }[kind];
    return { slot, media_type: build[0], bytes: build[1](), seed: variant };
  });
}
