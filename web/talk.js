// One call from the browser: the microphone out, the voices back, and what they say as text.
const HEAR_RATE = 16000, SPEAK_RATE = 24000;

export class Problem extends Error {
  constructor(kind) { super(kind); this.kind = kind; }
}

export async function call(language, on) {
  if (!navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode) throw new Problem("browser");
  const sound = new AudioContext();
  sound.resume(); // must happen in the click that started the call
  let microphone, socket, over = false;
  const playing = new Set();

  function stop() {
    if (over) return;
    over = true;
    microphone?.getTracks().forEach((track) => track.stop());
    socket?.close();
    sound.close();
  }

  try {
    try {
      microphone = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 },
      });
    } catch { throw new Problem("microphone"); }

    let reply;
    try { reply = await fetch(`/talk?language=${language}`, { method: "POST" }); } catch { throw new Problem("broken"); }
    if (!reply.ok) throw new Problem((await reply.json().catch(() => ({}))).problem ?? "broken");
    const pass = await reply.json();
    await sound.audioWorklet.addModule(new URL("microphone.js", import.meta.url));
    if (on.cancelled()) throw new Problem("cancelled");

    const meter = sound.createAnalyser();
    meter.fftSize = 512;
    meter.connect(sound.destination);
    const samples = new Float32Array(meter.fftSize);
    let next = 0;

    socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/browser`);
    socket.binaryType = "arraybuffer";
    await new Promise((resolve, reject) => {
      socket.onopen = resolve;
      socket.onerror = () => reject(new Problem("broken"));
    });
    socket.send(JSON.stringify(pass));

    const mouth = new AudioWorkletNode(sound, "microphone", { numberOfOutputs: 0, processorOptions: { rate: HEAR_RATE } });
    mouth.port.onmessage = ({ data }) => socket.readyState === WebSocket.OPEN && socket.send(data);
    sound.createMediaStreamSource(microphone).connect(mouth);

    socket.onmessage = ({ data }) => {
      if (over) return;
      if (typeof data === "string") {
        const message = JSON.parse(data);
        if (message.type === "hush") {
          for (const source of playing) source.stop();
          playing.clear();
          next = 0;
        } else on.message(message);
        return;
      }
      const words = new Int16Array(data);
      const clip = sound.createBuffer(1, words.length, SPEAK_RATE);
      const channel = clip.getChannelData(0);
      for (let i = 0; i < words.length; i++) channel[i] = words[i] / 32768;
      const source = sound.createBufferSource();
      source.buffer = clip;
      source.connect(meter);
      source.onended = () => playing.delete(source);
      // A short cushion hides small gaps in the network.
      if (next < sound.currentTime) next = sound.currentTime + 0.08;
      source.start(next);
      next += clip.duration;
      playing.add(source);
    };
    socket.onclose = () => {
      if (over) return;
      // Let the last words finish.
      setTimeout(() => { stop(); on.end(); }, Math.max(0, next - sound.currentTime) * 1000);
    };

    return {
      stop,
      mute(yes) { microphone.getAudioTracks()[0].enabled = !yes; },
      loudness() {
        meter.getFloatTimeDomainData(samples);
        let sum = 0;
        for (const sample of samples) sum += sample * sample;
        return Math.min(1, Math.sqrt(sum / samples.length) * 5);
      },
    };
  } catch (error) {
    stop();
    throw error;
  }
}
