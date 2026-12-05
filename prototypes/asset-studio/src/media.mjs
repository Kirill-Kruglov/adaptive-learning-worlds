export const maxMediaBytes = 12 * 1024 * 1024;

const matches = (bytes, offset, text) => bytes.subarray(offset, offset + text.length).toString('latin1') === text;
export const types = Object.freeze({
  'image/png': { kind: 'image', extension: 'png' },
  'image/jpeg': { kind: 'image', extension: 'jpg' },
  'image/webp': { kind: 'image', extension: 'webp' },
  'image/gif': { kind: 'animation', extension: 'gif' },
  'audio/wav': { kind: 'audio', extension: 'wav' },
  'audio/mpeg': { kind: 'audio', extension: 'mp3' },
  'audio/ogg': { kind: 'audio', extension: 'ogg' },
  'video/webm': { kind: 'video', extension: 'webm' },
  'video/mp4': { kind: 'video', extension: 'mp4' },
});
export const extensionFor = (type) => types[type]?.extension;

export function inspectMedia(bytes, mediaType, kind) {
  const valid = {
    'image/png': () => matches(bytes, 0, '\x89PNG\r\n\x1a\n'),
    'image/jpeg': () => bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff,
    'image/webp': () => matches(bytes, 0, 'RIFF') && matches(bytes, 8, 'WEBP'),
    'image/gif': () => matches(bytes, 0, 'GIF87a') || matches(bytes, 0, 'GIF89a'),
    'audio/wav': () => matches(bytes, 0, 'RIFF') && matches(bytes, 8, 'WAVE'),
    'audio/mpeg': () => matches(bytes, 0, 'ID3') || (bytes[0] === 0xff && (bytes[1] & 0xe0) === 0xe0),
    'audio/ogg': () => matches(bytes, 0, 'OggS'),
    'video/webm': () => matches(bytes, 0, '\x1a\x45\xdf\xa3'),
    'video/mp4': () => matches(bytes, 4, 'ftyp'),
  };
  if (!Object.hasOwn(valid, mediaType) || !valid[mediaType]() || bytes.length > maxMediaBytes) return null;
  const native = types[mediaType].kind;
  if (!kind || kind === native) return native;
  if (mediaType === 'image/webp' && kind === 'animation') return kind;
  return null;
}
