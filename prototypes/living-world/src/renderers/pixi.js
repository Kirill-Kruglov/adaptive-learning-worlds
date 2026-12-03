import { Application, Sprite, Texture } from 'pixi.js';
import { layers } from '../presentation.js';
import { world } from '../state.js';

export async function createRenderer(mount, images) {
  const app = new Application();
  await app.init({
    width: world.width, height: world.height, resolution: 1,
    preference: 'webgl', preferWebGLVersion: 1, antialias: false, autoStart: false,
  });
  mount.append(app.canvas);
  const textures = Object.fromEntries(Object.entries(images).map(([key, image]) => [key, Texture.from(image)]));
  const sprites = layers.map((layer) => {
    const sprite = new Sprite(textures[layer.startsWith('ring-') ? 'ring' : layer]);
    sprite.anchor.set(0.5);
    app.stage.addChild(sprite);
    return sprite;
  });

  return {
    canvas: app.canvas,
    draw(frame) {
      for (const [index, layer] of layers.entries()) {
        const sprite = sprites[index];
        const item = frame[layer];
        sprite.visible = Boolean(item);
        if (!item) continue;
        sprite.position.set(item.x, item.y);
        sprite.scale.set(item.scale);
        sprite.alpha = item.alpha;
      }
      app.render();
    },
  };
}
