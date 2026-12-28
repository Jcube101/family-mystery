// One call from the browser: the microphone out, the voices back, and what they say as text.
const HEAR_RATE = 16000, SPEAK_RATE = 24000;

export class Problem extends Error {
  constructor(kind) { super(kind); this.kind = kind; }
}

// A connection can drop for a moment, so each call gets three tries.
const WAITS = [1000, 2500], PATIENCE = 10000;

async function connect(language, sound) {
  let reply;
  try {
    // Asked for again on every try, because a pass works only once.
    reply = await fetch(`/talk?language=${language}`, { method: "POST", signal: AbortSignal.timeout(PATIENCE) });
  } catch { throw new Problem("broken"); }
  if (!reply.ok) throw new Problem((await reply.json().catch(() => ({}))).problem ?? "broken");
  let pass;
  try {
    pass = await reply.json();
    await sound.audioWorklet.addModule(new URL("microphone.js", import.meta.url));
  } catch { throw new Problem("broken"); }

  const socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/browser`);
  socket.binaryType = "arraybuffer";
  await new Promise((resolve, reject) => {
    const failed = () => { clearTimeout(timer); socket.close(); reject(new Problem("broken")); };
    const timer = setTimeout(failed, PATIENCE);
    socket.onopen = () => { clearTimeout(timer); resolve(); };
    socket.onerror = socket.onclose = failed;
  });
  socket.onerror = socket.onclose = null;
  return { socket, pass };
}

async function keepTrying(language, sound, on) {
  for (let tries = 0; ; tries++) {
    try {
      return await connect(language, sound);
    } catch (error) {
      if (error.kind !== "broken" || tries === WAITS.length) throw error;
      if (on.cancelled()) throw new Problem("cancelled");
      on.retrying();
      await new Promise((resolve) => setTimeout(resolve, WAITS[tries]));
      if (on.cancelled()) throw new Problem("cancelled");
    }
  }
}

export async function call(language, on) {
  if (!navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode) throw new Problem("browser");
  const sound = new AudioContext();
  sound.resume(); // must happen in the click that started the call
  let microphone, socket, over = false, answered = false;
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
    } catch { throw new Problem("mic"); }

    let pass;
    ({ socket, pass } = await keepTrying(language, sound, on));
    if (on.cancelled()) throw new Problem("cancelled");

    const meter = sound.createAnalyser();
    meter.fftSize = 512;
    meter.connect(sound.destination);
    const samples = new Float32Array(meter.fftSize);
    let next = 0, spoken = 0; // when the queued sound ends, and when it was last cut off
    let starting = true; // the next sound begins a line, and doesn't carry one on

    socket.send(JSON.stringify(pass));

    const mouth = new AudioWorkletNode(sound, "microphone", { numberOfOutputs: 0, processorOptions: { rate: HEAR_RATE } });
    mouth.port.onmessage = ({ data }) => socket.readyState === WebSocket.OPEN && socket.send(data);
    sound.createMediaStreamSource(microphone).connect(mouth);

    socket.onmessage = ({ data }) => {
      if (over) return;
      answered = true;
      if (typeof data === "string") {
        const message = JSON.parse(data);
        if (message.type === "hush") {
          for (const source of playing) source.stop();
          playing.clear();
          if (next) spoken = Math.min(next, sound.currentTime);
          next = 0;
          starting = true;
        } else if (message.type === "over") finish();
        else {
          if (message.type === "line") starting = true;
          on.message(message);
        }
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
      // A cushion hides gaps in the network. If the sound still runs dry inside a line, one longer pause beats several short ones.
      if (next < sound.currentTime) next = sound.currentTime + (starting ? 0.25 : 0.5);
      starting = false;
      source.start(next);
      next += clip.duration;
      playing.add(source);
    };
    socket.onclose = finish;
    let finishing = false;
    function finish() {
      if (over || finishing) return;
      finishing = true;
      // Let the last words finish.
      setTimeout(() => { if (!over) { stop(); on.end(answered); } }, Math.max(0, next - sound.currentTime) * 1000);
    }

    return {
      stop,
      mute(yes) { microphone.getAudioTracks()[0].enabled = !yes; },
      // How long nobody on the other end has spoken, in seconds. Null until somebody has.
      silence() { return next || spoken ? Math.max(0, sound.currentTime - Math.max(next, spoken)) : null; },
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
