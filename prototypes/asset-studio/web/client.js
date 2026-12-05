export async function request(path, method = 'GET', value) {
  const response = await fetch('/api' + path, method === 'GET' ? undefined : {
    method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(value ?? {}),
  });
  let result;
  try { result = await response.json(); }
  catch { throw new Error('Studio did not return a readable response.'); }
  if (!response.ok) throw new Error(result.error?.message ?? 'Studio could not finish the request.');
  return result;
}

const formats = {
  png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp',
  wav: 'audio/wav', mp3: 'audio/mpeg', ogg: 'audio/ogg', webm: 'video/webm', mp4: 'video/mp4',
};

export async function uploadValue(file) {
  if (!(file instanceof File) || !file.size) throw new Error('Choose a file to import.');
  if (file.size > 12 * 1024 * 1024) throw new Error('Choose a file up to 12 MiB.');
  const media_type = formats[file.name.split('.').at(-1).toLowerCase()];
  if (!media_type) throw new Error('Choose a PNG, JPG, GIF, WebP, WAV, MP3, Ogg, WebM or MP4 file.');
  const data_base64 = await new Promise((accept, reject) => {
    const reader = new FileReader();
    reader.onload = () => accept(reader.result.split(',')[1]);
    reader.onerror = () => reject(new Error('The selected file could not be read.'));
    reader.readAsDataURL(file);
  });
  return { filename: file.name, media_type, data_base64 };
}
