import { icons as pondIcons } from '../icons.js';

const symbol = (body) => `<svg viewBox="0 0 24 24" width="22" height="22" stroke="currentColor" fill="none"
  stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;

const paths = {
  water: '<path d="M3 7.5c3-3.4 6-3.4 9 0s6 3.4 9 0M3 12.5c3-3.4 6-3.4 9 0s6 3.4 9 0M3 17.5c3-3.4 6-3.4 9 0s6 3.4 9 0"/>',
  wave: '<path d="M5 16c-2-2-3-5 0-7s4 2 5 0c2-7 5-6 7-2l3 2 1 4-3 2 1 4-5-1-4 3-2-4zM7 13q4 3 7-2"/>',
  sprout: '<path d="M12 21V10m0 3C6 13 4 9 4 5c5 0 8 2 8 8Zm0-3c0-5 3-7 8-7 0 5-3 7-8 7ZM8 21h8"/>',
  bird: '<path d="M3 15c4 0 6-3 7-6a5 5 0 0 1 9 0l2 2-2 1c-1 5-4 7-8 7H8l-5 2 2-4zM11 19v3m4-4 1 3"/><circle cx="16" cy="9" r=".6" fill="currentColor"/>',
  lantern: '<path d="M9 5V4a3 3 0 0 1 6 0v1M6 9l2-4h8l2 4M6 9h12l-1 9H7L6 9Zm0 9h12l1 3H5l1-3Zm4-7 4 5m0-5-4 5"/>',
  berries: '<path d="M11 7c0-3 3-5 6-5 0 4-3 5-6 5Zm0 0C7 7 5 5 5 3c4 0 6 1 6 4Z"/><circle cx="7.5" cy="12" r="4"/><circle cx="16.5" cy="12" r="4"/><circle cx="12" cy="18" r="4"/>',
  basket: '<path d="M3 9h18l-2 10H5L3 9Zm4 0 3-5m7 5-3-5m-6 8 1 4m3-4v4m4-4-1 4"/>',
  music: '<path d="M9 18V6l11-3v12M9 8l11-3"/><ellipse cx="6" cy="18" rx="3" ry="2"/><ellipse cx="17" cy="15" rx="3" ry="2"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/>',
  map: '<path d="m2.5 5 6-2 7 2 6-2v16l-6 2-7-2-6 2V5Zm6-2v16m7-14v16"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="m10 3 4 0 .8 2.7 2 .9 2.6-1.2 2 3.5-2 1.9v2.4l2 1.9-2 3.5-2.6-1.2-2 .9-.8 2.7h-4l-.8-2.7-2-.9-2.6 1.2-2-3.5 2-1.9v-2.4l-2-1.9 2-3.5 2.6 1.2 2-.9L10 3z"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  overview: '<path d="M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5"/><circle cx="12" cy="12" r="2"/>',
  bag: '<path d="M4 8h16l1 13H3L4 8Zm4 0V6a4 4 0 0 1 8 0v2m-6 5h4"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  up: '<path d="M12 18V5M6 11l6-6 6 6"/>',
  down: '<path d="M12 5v13m-6-6 6 6 6-6"/>',
  left: '<path d="M19 12H5m7-6-7 6 7 6"/>',
  right: '<path d="M5 12h14m-7-6 7 6-7 6"/>',
  replay: '<path d="M3 4v6h6M4 10a8 8 0 1 1 0 6"/>',
};

export const icons = { ...pondIcons, ...Object.fromEntries(Object.entries(paths).map(([key, value]) => [key, symbol(value)])) };
