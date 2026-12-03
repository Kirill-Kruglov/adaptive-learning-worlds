import { initialState, transition } from './state.js';
import { projectFrame } from './presentation.js';

function summary(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return {
    median: sorted[Math.floor(sorted.length / 2)],
    p95: sorted[Math.ceil(sorted.length * 0.95) - 1],
  };
}

function webglInfo(canvas) {
  const gl = canvas.getContext('webgl2') ?? canvas.getContext('webgl');
  const extension = gl?.getExtension('WEBGL_debug_renderer_info');
  return {
    webgl: gl?.getParameter(gl.VERSION) ?? null,
    renderer: extension ? gl.getParameter(extension.UNMASKED_RENDERER_WEBGL) : gl?.getParameter(gl.RENDERER) ?? null,
  };
}

export async function measureScene(renderer, sampleCount = 240) {
  let state = initialState();
  let lastFrame;
  const intervals = [];
  const submission = [];
  const heapBefore = performance.memory?.usedJSHeapSize ?? null;
  await new Promise((resolve) => {
    let index = 0;
    function tick(stamp) {
      const time = index * (1000 / 60);
      if (index % 45 === 0) state = transition(state, { type: 'tap-frog' }, time).state;
      if (index % 40 === 8) state = transition(state, { type: 'tap-water', x: 689, y: 433 }, time).state;
      if (index % 100 === 20) state = transition(state, { type: 'nudge-leaf', dx: 32, dy: 0 }, time).state;
      if (index % 120 === 60) state = transition(state, { type: 'toggle-light' }, time).state;
      const start = performance.now();
      renderer.draw(projectFrame(state, time).frame, state, time);
      submission.push(performance.now() - start);
      if (lastFrame !== undefined) intervals.push(stamp - lastFrame);
      lastFrame = stamp;
      index += 1;
      if (index < sampleCount) requestAnimationFrame(tick);
      else resolve();
    }
    requestAnimationFrame(tick);
  });
  const rest = initialState();
  renderer.draw(projectFrame(rest, 0).frame, rest, 0);
  return {
    samples: sampleCount,
    frameIntervalMs: summary(intervals),
    projectionAndSubmissionMs: summary(submission),
    intervalsOver25ms: intervals.filter((value) => value > 25).length,
    usedJsHeapBeforeBytes: heapBefore,
    usedJsHeapAfterBytes: performance.memory?.usedJSHeapSize ?? null,
    ...webglInfo(renderer.canvas),
  };
}
