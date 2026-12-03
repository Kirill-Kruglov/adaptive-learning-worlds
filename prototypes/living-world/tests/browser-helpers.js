import { readFile } from 'node:fs/promises';
import { expect } from '@playwright/test';

export const center = (box) => ({ x: box.x + box.width / 2, y: box.y + box.height / 2 });

export async function exportFixture(page) {
  const caregiver = page.getByRole('button', { name: 'Caregiver' });
  if (await caregiver.getAttribute('aria-expanded') === 'false') await caregiver.click();
  await expect(page.getByRole('heading', { name: 'Water model' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Make-believe' })).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Export local JSON' }).click();
  return JSON.parse(await readFile(await (await download).path(), 'utf8'));
}
