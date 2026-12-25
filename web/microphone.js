// Turns the microphone's sound into 16-bit audio at the rate the server wants, 40 ms at a time.
class Microphone extends AudioWorkletProcessor {
  constructor({ processorOptions }) {
    super();
    this.ratio = sampleRate / processorOptions.rate;
    this.out = new Int16Array(processorOptions.rate * 0.04);
    this.filled = 0;
    this.sum = this.count = this.passed = 0;
  }

  process([[input]]) {
    if (!input) return true;
    for (const sample of input) {
      // Averaging what falls between two output samples also softens what is too high to keep.
      this.sum += sample; this.count++; this.passed++;
      while (this.passed >= this.ratio) {
        const value = Math.max(-1, Math.min(1, this.count ? this.sum / this.count : sample));
        this.passed -= this.ratio;
        if (this.passed < this.ratio) this.sum = this.count = 0;
        this.out[this.filled++] = value * 32767;
        if (this.filled === this.out.length) {
          this.port.postMessage(this.out.buffer, [this.out.buffer]);
          this.out = new Int16Array(this.out.length || 640);
          this.filled = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("microphone", Microphone);
