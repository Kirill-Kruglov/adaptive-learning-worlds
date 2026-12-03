import assert from 'node:assert/strict';
import test from 'node:test';
import { isPrivateIPv4, privateAddressesByInterface, selectLanHost } from '../scripts/lan-host.mjs';

const interfaces = {
  lo: [{ address: '127.0.0.1', family: 'IPv4', internal: true }],
  wifi0: [{ address: '192.168.1.25', family: 'IPv4', internal: false }],
  vpn0: [{ address: '10.8.0.4', family: 4, internal: false }],
  tailscale0: [{ address: '100.90.80.70', family: 'IPv4', internal: false }],
  public0: [{ address: '203.0.113.9', family: 'IPv4', internal: false }],
};

test('RFC1918 validation excludes loopback, wildcard, CGNAT and public addresses', () => {
  for (const address of ['10.0.0.1', '172.16.0.1', '172.31.255.254', '192.168.5.2']) {
    assert.equal(isPrivateIPv4(address), true, address);
  }
  for (const address of ['0.0.0.0', '127.0.0.1', '172.32.0.1', '100.90.80.70', '203.0.113.9', 'invalid']) {
    assert.equal(isPrivateIPv4(address), false, address);
  }
  assert.deepEqual(privateAddressesByInterface(interfaces), [
    { name: 'wifi0', address: '192.168.1.25' },
    { name: 'vpn0', address: '10.8.0.4' },
  ]);
});

test('an assigned explicit override wins over the default route', () => {
  assert.equal(selectLanHost({
    interfaces,
    requested: '192.168.1.25',
    defaultInterface: 'vpn0',
  }), '192.168.1.25');
});

test('wildcard, public and unassigned overrides fail before binding', () => {
  for (const requested of ['0.0.0.0', '203.0.113.9', '192.168.1.99']) {
    assert.throws(
      () => selectLanHost({ interfaces, requested, defaultInterface: 'wifi0' }),
      /assigned RFC1918 IPv4 address/,
      requested,
    );
  }
});

test('automatic selection follows an RFC1918 default-route interface, including a VPN', () => {
  assert.equal(selectLanHost({
    interfaces,
    defaultInterface: 'vpn0',
  }), '10.8.0.4');
});

test('automatic selection uses a sole private address and rejects ambiguity', () => {
  const wifiOnly = { wifi0: interfaces.wifi0, public0: interfaces.public0 };
  assert.equal(selectLanHost({ interfaces: wifiOnly }), '192.168.1.25');
  assert.throws(
    () => selectLanHost({ interfaces }),
    /Could not select one private LAN address/,
  );
});
