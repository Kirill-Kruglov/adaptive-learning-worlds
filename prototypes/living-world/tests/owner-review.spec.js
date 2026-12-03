import { expect, test } from '@playwright/test';
import { exportFixture } from './browser-helpers.js';

test.skip(!process.env.POND_OWNER_REVIEW_URL, 'Requires a running local owner-review bundle.');

for (const engine of ['pixi', 'phaser']) {
  test(engine + ': caregiver art switch preserves activities and semantic observations', async ({ page }) => {
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.goto('/?engine=' + engine);
    const scene = page.locator('#scene');
    const frog = page.locator('#frog-target');
    const leaf = page.locator('#leaf-target');
    await expect(scene).toHaveAttribute('data-pack', 'placeholder');
    await expect(scene).toHaveAttribute('data-ready', 'true');
    const targetBounds = (target) => target.evaluate((element) => {
      const { x, y, width, height } = element.getBoundingClientRect();
      const sceneRect = element.closest('#scene').getBoundingClientRect();
      return [x - sceneRect.x, y - sceneRect.y, width, height];
    });
    const frogBounds = await targetBounds(frog);
    await leaf.press('ArrowRight');
    const leafBounds = await targetBounds(leaf);
    await page.getByRole('button', { name: 'Pond play', exact: true }).click();
    await page.getByRole('button', { name: 'Pattern path' }).click();
    await page.getByRole('button', { name: 'ABC starter' }).click();
    await page.getByRole('button', { name: 'Add frog' }).click();
    const row = page.getByRole('list', { name: 'Pattern row' });
    const kinds = () => row.locator('[data-kind]').evaluateAll((tiles) => tiles.map((tile) => tile.dataset.kind));
    const before = await kinds();
    const frogPicture = row.locator('img[data-art-kind=frog]').first();
    const stonePicture = row.locator('img[data-art-kind=stone]').first();
    const placeholderStone = await stonePicture.getAttribute('src');
    const placeholderFrog = await frogPicture.getAttribute('src');
    await page.getByRole('button', { name: 'Caregiver' }).click();
    const select = page.getByLabel('Owner review art');
    const images = [];
    for (const skin of ['a', 'b']) {
      await select.selectOption(skin);
      await expect(scene).toHaveAttribute('data-pack', skin);
      expect(await kinds()).toEqual(before);
      expect(await stonePicture.getAttribute('src')).toBe(placeholderStone);
      await expect(frogPicture).toHaveAttribute('src', /^data:image\/png/);
      expect(await targetBounds(frog)).toEqual(frogBounds);
      expect(await targetBounds(leaf)).toEqual(leafBounds);
      await frog.press('Enter');
      await page.locator('#light').click();
      await page.locator('#underwater-art summary').click();
      await expect(page.getByRole('img', { name: /Underwater illustration/ })).toBeVisible();
      await page.locator('#underwater-art summary').click();
      images.push(await page.locator('#art canvas:visible').evaluate((canvas) => canvas.toDataURL()));
      await page.locator('#light').click();
    }
    expect(images[0]).not.toEqual(images[1]);
    await select.selectOption('placeholder');
    await expect(scene).toHaveAttribute('data-pack', 'placeholder');
    expect(await kinds()).toEqual(before);
    await expect(frogPicture).toHaveAttribute('src', placeholderFrog);
    await page.getByRole('button', { name: 'Ripples', exact: true }).click();
    await page.getByRole('button', { name: 'Out of reach', exact: true }).click();
    await expect(page.getByRole('img', { name: 'The ripple stops short of the leaf.' })).toBeVisible();
    const { observations } = await exportFixture(page);
    const worldActions = observations.filter((record) => ['frog', 'leaf'].includes(record.object_id));
    expect(worldActions.map(({ object_id }) => object_id)).toEqual(['leaf', 'frog', 'frog']);
    expect(worldActions[0].payload).toMatchObject({ from: { x: 312, y: 406 }, to: { x: 344, y: 406 } });
    expect(errors).toEqual([]);
  });
}
