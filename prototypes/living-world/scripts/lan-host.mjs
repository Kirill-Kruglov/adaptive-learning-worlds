export function isPrivateIPv4(address) {
  const octets = address.split('.').map(Number);
  if (octets.length !== 4 || octets.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) {
    return false;
  }
  return octets[0] === 10
    || (octets[0] === 172 && octets[1] >= 16 && octets[1] <= 31)
    || (octets[0] === 192 && octets[1] === 168);
}

export function privateAddressesByInterface(interfaces) {
  return Object.entries(interfaces).flatMap(([name, addresses]) =>
    (addresses ?? [])
      .filter(({ address, family, internal }) =>
        (family === 'IPv4' || family === 4) && !internal && isPrivateIPv4(address))
      .map(({ address }) => ({ name, address })));
}

export function selectLanHost({ interfaces, requested, defaultInterface }) {
  const candidates = privateAddressesByInterface(interfaces);
  if (requested) {
    if (!isPrivateIPv4(requested) || !candidates.some(({ address }) => address === requested)) {
      throw new Error('POND_PREVIEW_HOST must be an assigned RFC1918 IPv4 address; wildcard and public binds are refused.');
    }
    return requested;
  }

  const routed = candidates.filter(({ name }) => name === defaultInterface);
  if (routed.length === 1) return routed[0].address;
  if (candidates.length === 1) return candidates[0].address;

  throw new Error('Could not select one private LAN address. Set POND_PREVIEW_HOST to an assigned RFC1918 IPv4 address.');
}

export function selectPreviewPort(value) {
  if (value === undefined) return 4173;
  const port = Number(value);
  if (!/^\d+$/.test(value) || port < 1024 || port > 65535) {
    throw new Error('POND_PREVIEW_PORT must be a whole number from 1024 to 65535.');
  }
  return port;
}
