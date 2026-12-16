// Runs on the audio thread: turns microphone samples into 24 kHz, 16-bit mono,
// the format Voice Live expects, and posts 100 ms at a time.
class Microphone extends AudioWorkletProcessor {
  constructor() {
    super();
    this.step = sampleRate / 24000;
    this.sum = 0;
    this.count = 0;
    this.next = this.step;
    this.read = 0;
    this.out = new Int16Array(2400);
    this.filled = 0;
  }
  process([input]) {
    const samples = input[0];
    if (!samples) return true;
    for (const sample of samples) {
      this.sum += sample;
      this.count += 1;
      this.read += 1;
      if (this.read < this.next) continue;
      const value = Math.max(-1, Math.min(1, this.sum / this.count)); // averaging limits aliasing
      this.sum = this.count = 0;
      this.next += this.step;
      this.out[this.filled++] = value * 32767;
      if (this.filled === this.out.length) {
        this.port.postMessage(this.out.slice().buffer);
        this.filled = 0;
      }
    }
    return true;
  }
}
registerProcessor("microphone", Microphone);
