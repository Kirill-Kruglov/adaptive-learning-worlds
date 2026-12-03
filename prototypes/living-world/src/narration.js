export const narration = {
  language: 'en-US',
  spokenPrompt: 'Tap the frog, or tap the water. You can move the golden leaf.',
  waterModel: {
    animated: 'Tap the water and watch the rings spread outward. The pond shows a simplified example of ripples.',
    reduced: 'Tap the water. A still ring marks where a ripple begins. In real water, ripples can spread outward.',
  },
  story: 'Imagine the frog is greeting the moon. What might it say?',
  audioNote: 'The frog sound is a short synthetic placeholder.',
};

export const waterModelPrompt = (reduced) => reduced ? narration.waterModel.reduced : narration.waterModel.animated;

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
      if (!enabled || context?.state !== 'running') return;
      cueOscillator?.stop();
      const oscillator = context.createOscillator();
      cueOscillator = oscillator;
      const level = context.createGain();
      const now = context.currentTime;
      const end = now + (cue === 'frog' ? 0.22 : 0.13);
      oscillator.type = cue === 'frog' ? 'triangle' : 'sine';
      oscillator.frequency.setValueAtTime(cue === 'frog' ? 150 : 430, now);
      oscillator.frequency.exponentialRampToValueAtTime(cue === 'frog' ? 78 : 190, end);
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
