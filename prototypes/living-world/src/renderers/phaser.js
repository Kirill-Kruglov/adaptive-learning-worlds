import Phaser from 'phaser';
import { layers } from '../presentation.js';
import { world } from '../state.js';

export async function createRenderer(mount, images) {
  let game;
  let timeout;
  const scene = await new Promise((resolve, reject) => {
    timeout = setTimeout(() => reject(new Error('Phaser did not initialize')), 8000);
    game = new Phaser.Game({
      type: Phaser.WEBGL, width: world.width, height: world.height, parent: mount,
      antialias: false, banner: false, audio: { noAudio: true },
      input: { keyboard: false, mouse: false, touch: false, gamepad: false },
      scene: { create() { resolve(this); } },
    });
  }).finally(() => clearTimeout(timeout));
  game.loop.sleep();
  for (const [key, image] of Object.entries(images)) {
    scene.textures.addImage(key, image);
  }
  const sprites = layers.map((layer) => scene.add.image(0, 0, layer.startsWith('ring-') ? 'ring' : layer));

  return {
    canvas: game.canvas,
    draw(frame) {
      for (const [index, layer] of layers.entries()) {
        const sprite = sprites[index];
        const item = frame[layer];
        sprite.visible = Boolean(item);
        if (!item) continue;
        sprite.setPosition(item.x, item.y).setScale(item.scale).setAlpha(item.alpha);
      }
      game.step(performance.now(), 1000 / 60);
    },
  };
}
