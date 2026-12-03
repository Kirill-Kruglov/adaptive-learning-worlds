export const narration = {
  language: 'en-US',
  spokenPrompt: 'Tap the frog, or tap the water. You can move the golden leaf.',
  waterModel: {
    animated: 'Tap the water and watch the rings spread outward. A ring can reach the leaf and make it bob in this simplified model.',
    reduced: 'Tap the water. A still ring marks where a ripple begins and its reach in this simplified model.',
  },
  story: 'Imagine the frog is greeting the moon. What might it say?',
  audioNote: 'The frog sound is a short synthetic placeholder.',
};

export const waterModelPrompt = (reduced) => reduced ? narration.waterModel.reduced : narration.waterModel.animated;

const tones = {
  frog: { wave: 'triangle', start: 150, end: 78, seconds: 0.22 },
  water: { wave: 'sine', start: 430, end: 190, seconds: 0.13 },
  lily_pad: { wave: 'sine', start: 580, end: 510, seconds: 0.20 },
  stone: { wave: 'triangle', start: 310, end: 205, seconds: 0.08 },
};

export function createAudio() {
  let context;
  let bus;
  let cueOscillator;
  let enabled = false;
  const speech = window.speechSynthesis;

  return {
    async setEnabled(value) {
      enabled = value;
      if (!value) {
        speech?.cancel();
        if (bus) bus.gain.value = 0;
        return;
      }
      try {
        context ??= new AudioContext();
        if (!bus) {
          bus = context.createGain();
          bus.connect(context.destination);
        }
        bus.gain.value = 0.07;
        await context.resume();
      } catch {
        // The scene and visual feedback work when browser audio is unavailable.
      }
    },
    play(cue) {
      const tone = tones[cue];
      if (!tone || !enabled || context?.state !== 'running') return;
      cueOscillator?.stop();
      const oscillator = context.createOscillator();
      cueOscillator = oscillator;
      const level = context.createGain();
      const now = context.currentTime;
      const end = now + tone.seconds;
      oscillator.type = tone.wave;
      oscillator.frequency.setValueAtTime(tone.start, now);
      oscillator.frequency.exponentialRampToValueAtTime(tone.end, end);
      level.gain.setValueAtTime(0.001, now);
      level.gain.exponentialRampToValueAtTime(0.7, now + 0.02);
      level.gain.exponentialRampToValueAtTime(0.001, end);
      oscillator.connect(level);
      level.connect(bus);
      oscillator.onended = () => {
        oscillator.disconnect();
        level.disconnect();
        if (cueOscillator === oscillator) cueOscillator = undefined;
      };
      oscillator.start(now);
      oscillator.stop(end);
      return () => { if (cueOscillator === oscillator) oscillator.stop(); };
    },
    speak() {
      if (!enabled || !speech) return false;
      const voice = speech.getVoices().find((item) => item.localService && item.lang === narration.language);
      if (!voice) return false;
      const line = new SpeechSynthesisUtterance(narration.spokenPrompt);
      line.voice = voice;
      line.lang = narration.language;
      line.volume = 0.35;
      speech.cancel();
      speech.speak(line);
      return true;
    },
  };
}
