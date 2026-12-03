const icon = (body) => `<svg viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor"
  stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${body}</svg>`;

export const icons = {
  pond: icon('<path d="M2 15c2.6-3 5.3-3 8 0s5.3 3 8 0l4-2M3 20c2.6-3 5.3-3 8 0s5.3 3 8 0M12 12c0-4 1-7 4-9m-4 9C12 7 9 5 6 5"/>'),
  sun: icon('<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2m0-14-2 2M7 17l-2 2"/>'),
  moon: icon('<path d="M20.5 15.5A8.8 8.8 0 0 1 9 3.7a8.8 8.8 0 1 0 11.5 11.8ZM17 3v4m-2-2h4"/>'),
  sound: icon('<path d="M3 9h4l5-4v14l-5-4H3zm13 0q3 3 0 6m2-9q6 6 0 12"/>'),
  silent: icon('<path d="M3 9h4l5-4v14l-5-4H3zm13 1 5 5m0-5-5 5"/>'),
  motion: icon('<path d="M3 8h10m-8 8h7m4-11 5 4-5 4m0 2 3 3-3 3"/>'),
  caregiver: icon('<circle cx="9" cy="8" r="3"/><circle cx="18" cy="10" r="2"/><path d="M3 20v-2a6 6 0 0 1 12 0v2m2-6a4 4 0 0 1 4 4v2"/>'),
  leaf: icon('<path d="M4 19C5 8 10 5 20 4c-1 10-4 15-13 15m-3 1 9-9"/>'),
};
