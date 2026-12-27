// The steel tiffin carrier: three boxes for the suspects, and a last one that stays shut.
import * as T from "/web/vendor/three-0.188.min.js";

const RADIUS = 1, HEIGHT = 0.86, STEP = 0.845;
const BOTTOM = 3;
export const COLOURS = ["#ffc60b", "#ffc60b", "#b3261b", "#0c5a43", "#1d429c", "#110f14"];
const still = matchMedia("(prefers-reduced-motion: reduce)");

// Where everything sits in each scene. Boxes are listed top to bottom: [lift, forward, tilt].
const AWAY = [9, 0, 0];
const POSES = [
  { boxes: [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]], lid: [0, 0, 0], frame: 0, turn: -0.16, look: 2.05, near: 1 },
  { boxes: [[0.5, 0, 0.1], [0.3, 0, -0.05], [0.13, 0, 0.04], [0, 0, 0]], lid: [1.5, 0.1, -0.5], frame: 8, turn: 0.12, look: 2.35, near: 0.86 },
  { boxes: [[0.35, 0.7, 0.62], [0, 0, 0], [0, 0, 0], [0, 0, 0]], lid: AWAY, frame: 9, turn: 0.06, look: 2.55, near: 1.25 },
  { boxes: [AWAY, [0.45, 0.7, 0.62], [0, 0, 0], [0, 0, 0]], lid: AWAY, frame: 9, turn: -0.1, look: 1.85, near: 1.25 },
  { boxes: [AWAY, AWAY, [0.55, 0.7, 0.62], [0, 0, 0]], lid: AWAY, frame: 9, turn: 0.1, look: 1.15, near: 1.25 },
  { boxes: [AWAY, AWAY, AWAY, [0, 0, 0]], lid: [-BOTTOM * STEP, 0, 0], frame: 9, turn: -0.12, look: 0.5, near: 1.5 },
];
const CALL = { boxes: [[0.72, 0, 0.2], [0.48, 0, 0.2], [0.24, 0, 0.2], [0, 0, 0]], lid: [1.25, 0, -0.12], frame: 9, turn: 0, look: 2.45, near: 0.76 };

const mix = (a, b, t) => a + (b - a) * t;
const ease = (t) => t * t * (3 - 2 * t);
const blend = (a, b, t) => ({
  boxes: a.boxes.map((box, i) => box.map((v, j) => mix(v, b.boxes[i][j], t))),
  lid: a.lid.map((v, j) => mix(v, b.lid[j], t)),
  frame: mix(a.frame, b.frame, t),
  turn: mix(a.turn, b.turn, t),
  look: mix(a.look, b.look, t),
  near: mix(a.near, b.near, t),
});

function random(seed) {
  return () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
}

function lathe(points, material) {
  return new T.Mesh(new T.LatheGeometry(points.map(([x, y]) => new T.Vector2(x, y)), 96), material);
}

// Steel vessels in many Indian homes carry the owner's name, pricked into the metal dot by dot.
function engraving(name) {
  const draft = document.createElement("canvas");
  draft.width = 512; draft.height = 128;
  const pen = draft.getContext("2d", { willReadFrequently: true });
  pen.textAlign = "center"; pen.textBaseline = "middle";
  let size = 84;
  do pen.font = `800 ${size}px "Anek Title", Anek`; while (pen.measureText(name).width > 420 && (size -= 4) > 30);
  pen.fillText(name, 256, 68);
  const ink = pen.getImageData(0, 0, 512, 128).data;
  const plate = document.createElement("canvas");
  plate.width = 1024; plate.height = 256;
  const punch = plate.getContext("2d");
  punch.fillStyle = "#fff"; // tinted to suit each scene
  for (let y = 0; y < 128; y += 4) for (let x = 0; x < 512; x += 4) {
    if (ink[(y * 512 + x) * 4 + 3] < 120) continue;
    punch.beginPath(); punch.arc(x * 2, y * 2, 3.7, 0, 7); punch.fill();
  }
  const texture = new T.CanvasTexture(plate);
  texture.colorSpace = T.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

function heap(count, geometry, colours, seed, dome, place) {
  const next = random(seed), dummy = new T.Object3D(), colour = new T.Color();
  const mesh = new T.InstancedMesh(geometry, new T.MeshStandardMaterial({ roughness: 0.55 }), count);
  for (let i = 0; i < count; i++) {
    const r = Math.sqrt(next()) * 0.88, angle = next() * 6.283;
    dummy.position.set(Math.cos(angle) * r, 0.6 + dome * (1 - r * r) + next() * 0.05, Math.sin(angle) * r);
    dummy.rotation.set(next() * 6, next() * 6, next() * 6);
    dummy.scale.setScalar(0.8 + next() * 0.45);
    place?.(dummy, next);
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
    mesh.setColorAt(i, colour.set(colours[Math.floor(next() * colours.length)]));
  }
  return mesh;
}

const base = (colour, roughness, y = 0.6) => {
  const mesh = new T.Mesh(new T.CircleGeometry(0.93, 64), new T.MeshPhysicalMaterial({ color: colour, roughness, clearcoat: roughness < 0.4 ? 1 : 0 }));
  mesh.rotation.x = -Math.PI / 2; mesh.position.y = y;
  return mesh;
};

// A full lunch: rice, beans with coconut, and lemon rice for the boy with the sweets.
const FOOD = [
  () => [base("#f3ecda", 0.9), heap(1700, new T.CapsuleGeometry(0.016, 0.055, 3, 6), ["#fffaf0", "#f6eedd", "#fff"], 11, 0.17)],
  () => [
    base("#355d1c", 0.9),
    heap(620, new T.CylinderGeometry(0.038, 0.038, 0.09, 8), ["#4f8f27", "#3e7a1f", "#69a437"], 23, 0.13),
    heap(520, new T.BoxGeometry(0.014, 0.014, 0.07), ["#fffdf4"], 29, 0.17),
    heap(60, new T.SphereGeometry(0.018, 8, 6), ["#2a1a10"], 31, 0.18),
  ],
  () => [
    base("#e8b423", 0.9),
    heap(1500, new T.CapsuleGeometry(0.016, 0.055, 3, 6), ["#f6cf3f", "#eebf2a", "#ffe069"], 41, 0.14),
    heap(46, new T.SphereGeometry(0.045, 10, 8), ["#b5713a", "#9c5a2a"], 43, 0.18),
    heap(14, new T.CircleGeometry(0.07, 10), ["#2f6a2a"], 47, 0.2),
  ],
];

function build(steel) {
  const all = new T.Group();
  const names = [];
  const wall = [
    [0, 0.03], [0.84, 0.03], [0.9, 0], [0.95, 0.03], [0.975, 0.09], [RADIUS, 0.13], [RADIUS, 0.17], [0.985, 0.19], [RADIUS, 0.21],
    [RADIUS, 0.66], [0.985, 0.68], [RADIUS, 0.7], [RADIUS, 0.77], [1.035, 0.79], [1.05, 0.825], [1.035, HEIGHT], [1, HEIGHT],
    [0.965, 0.84], [0.95, 0.8], [0.95, 0.12], [0.9, 0.06], [0, 0.06],
  ];
  const boxes = [0, 1, 2, BOTTOM].map((i) => {
    const box = new T.Group();
    box.add(lathe(wall, steel));
    for (const side of [-1, 1]) {
      const ear = new T.Mesh(new T.TorusGeometry(0.1, 0.022, 10, 28), steel);
      ear.position.set(side * 1.08, 0.5, 0); ear.rotation.x = Math.PI / 2;
      box.add(ear);
    }
    const label = new T.Mesh(
      new T.CylinderGeometry(RADIUS + 0.003, RADIUS + 0.003, 0.43, 48, 1, true, -0.87, 1.74),
      new T.MeshBasicMaterial({ transparent: true, depthWrite: false }),
    );
    label.position.y = 0.435;
    names.push(label.material);
    box.add(label);
    if (i !== BOTTOM) for (const part of FOOD[i]()) box.add(part);
    all.add(box);
    return box;
  });

  const lid = lathe([[1.07, -0.06], [1.075, 0.02], [1.05, 0.06], [0.98, 0.08], [0.9, 0.075], [0.8, 0.11], [0.45, 0.2], [0.2, 0.225], [0, 0.23]], steel);
  const knob = lathe([[0.07, 0.2], [0.06, 0.27], [0.13, 0.31], [0.15, 0.36], [0.11, 0.41], [0, 0.425]], steel);
  lid.add(knob);
  all.add(lid);

  const frame = new T.Group();
  const top = STEP * 4 + 0.1;
  for (const side of [-1, 1]) {
    const strap = new T.Mesh(new T.BoxGeometry(0.035, top + 0.12, 0.2), steel);
    strap.position.set(side * 1.13, top / 2 - 0.06, 0);
    frame.add(strap);
  }
  const arch = new T.CatmullRomCurve3([[-1.13, top - 0.02, 0], [-1.1, top + 0.36, 0], [-0.78, top + 0.72, 0], [0, top + 0.84, 0], [0.78, top + 0.72, 0], [1.1, top + 0.36, 0], [1.13, top - 0.02, 0]].map((p) => new T.Vector3(...p)));
  frame.add(new T.Mesh(new T.TubeGeometry(arch, 80, 0.045, 14), steel));
  const grip = new T.Mesh(new T.CapsuleGeometry(0.085, 0.62, 8, 20), steel);
  grip.rotation.z = Math.PI / 2; grip.position.y = top + 0.84;
  frame.add(grip);
  const foot = new T.Mesh(new T.CylinderGeometry(1.14, 1.14, 0.035, 72), steel);
  foot.position.y = -0.03;
  frame.add(foot);
  all.add(frame);
  return { all, boxes, lid, frame, names };
}

// A room of soft lights whose walls are the page's colour, so the steel picks it up.
function rooms(renderer) {
  const maker = new T.PMREMGenerator(renderer), made = new Map();
  return (colour) => {
    if (!made.has(colour)) {
      const room = new T.Scene(), dark = colour === COLOURS[5];
      const wall = new T.Color(colour).lerp(new T.Color("#55555c"), dark ? 0 : colour === COLOURS[0] ? 0.72 : 0.5);
      room.add(new T.Mesh(new T.SphereGeometry(20, 32, 16), new T.MeshBasicMaterial({ color: wall.clone().multiplyScalar(dark ? 2.2 : 0.62), side: T.BackSide })));
      const lamp = (x, y, z, w, h, power, tint = "#fff") => {
        const panel = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(tint).multiplyScalar(power), side: T.DoubleSide }));
        panel.position.set(x, y, z); panel.lookAt(0, 0, 0); room.add(panel);
      };
      lamp(-9, 5, 7, 4, 13, 7); lamp(10, 3, 5, 2.2, 14, 5); lamp(0, 14, 0, 9, 9, 5); lamp(3, 2, -12, 14, 5, 2);
      lamp(-3, 0, 13, 2.4, 12, 0.02, "#000"); lamp(5.5, 0, 12, 4, 12, 0.02, "#000"); lamp(-13, 0, -2, 5, 14, 0.02, "#000");
      lamp(0, -13, 0, 16, 16, 0.5, colour);
      made.set(colour, maker.fromScene(room, 0.03).texture);
    }
    return made.get(colour);
  };
}

export async function show(canvas, names) {
  const renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: "high-performance" });
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(26, 1, 0.1, 90);
  const steel = new T.MeshStandardMaterial({ color: "#e4e4e6", metalness: 1, roughness: 0.2, side: T.DoubleSide });
  const tiffin = build(steel);
  scene.add(tiffin.all);
  const sun = new T.DirectionalLight("#fff4dd", 2.2);
  sun.position.set(-3, 6, 5);
  scene.add(sun);
  const roomFor = rooms(renderer);

  let wanted = "";
  async function engrave(names) {
    const mine = wanted = names.join();
    try {
      await Promise.all(['"Anek Title"', "Anek"].map((font) => document.fonts.load(`800 80px ${font}`, mine)));
    } catch { /* another font will do */ }
    if (mine !== wanted) return; // another language was picked meanwhile
    tiffin.names.forEach((material, i) => {
      material.map?.dispose();
      material.map = engraving(names[i]);
      material.needsUpdate = true;
    });
  }
  await engrave(names);

  let space = [], picker = 0, callSpace = 0.4, room = 1, gap = { middle: 0.575, width: 0.3 };
  const NEEDS = [0.45, 0.45, 0.57, 0.5, 0.42, 0.42]; // how much of a phone's height each scene's carrier fills
  let goal = 0, at = 0, calling = false, called = 0, speaker = null, loudness = () => 0;
  let width = 0, height = 0, frameId = 0, last = 0, shown = "";
  const raised = [0, 0, 0, 0, 0]; // the four boxes, then the lid for the host

  function size() {
    width = canvas.clientWidth; height = canvas.clientHeight;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    wake();
  }

  function draw(now) {
    frameId = 0;
    const step = Math.min((now - last) / 1000, 0.05); last = now;
    const follow = still.matches ? 1 : 1 - Math.exp(-step * 7);
    at += (goal - at) * follow;
    called += ((calling ? 1 : 0) - called) * (still.matches ? 1 : 1 - Math.exp(-step * 4));
    const from = Math.min(Math.floor(at), POSES.length - 1), to = Math.min(from + 1, POSES.length - 1);
    const pose = blend(blend(POSES[from], POSES[to], ease(at - from)), CALL, ease(called));

    const colour = COLOURS[calling ? 5 : Math.round(Math.min(at, 5))];
    if (colour !== shown) {
      scene.environment = roomFor(colour);
      for (const material of tiffin.names) material.color.set(colour === COLOURS[0] ? "#17130c" : colour === COLOURS[5] ? COLOURS[0] : "#f4ead2");
      shown = colour;
    }

    const sway = still.matches ? 0 : Math.sin(now / 1900) * 0.045;
    const voice = still.matches ? 0 : loudness();
    tiffin.all.rotation.y = pose.turn + sway;
    tiffin.boxes.forEach((box, i) => {
      const [lift, forward, tilt] = pose.boxes[i];
      raised[i] += ((calling && speaker === i ? 1 : 0) - raised[i]) * follow;
      const y = (BOTTOM - i) * STEP + lift;
      box.position.set(0, y + raised[i] * voice * 0.1, forward + raised[i] * 0.75);
      box.rotation.set(tilt + raised[i] * (0.2 + voice * 0.12), 0, raised[i] * voice * 0.05);
      box.visible = lift < 8.5;
    });
    // The last box gives a rattle now and then. It opens only in a call, for the ending.
    const rattle = !still.matches && at > 4.6 && !calling && now % 3400 < 420 ? Math.sin(now / 16) * 0.012 : 0;
    tiffin.boxes[BOTTOM].rotation.z += rattle;
    raised[4] += ((calling && speaker === null ? 1 : 0) - raised[4]) * follow;
    tiffin.lid.position.set(0, 4 * STEP + pose.lid[0] + raised[4] * (0.12 + voice * 0.16), pose.lid[1]);
    tiffin.lid.rotation.set(pose.lid[2], 0, rattle + raised[4] * voice * 0.1);
    tiffin.lid.visible = pose.lid[0] < 8.5;
    tiffin.frame.position.y = pose.frame;
    tiffin.frame.visible = pose.frame < 8;

    // Wide screens put the words on the left. Tall ones put them underneath.
    const tall = width <= 800;
    // A squarish window gets a smaller carrier, so that it stays clear of the words.
    // On a phone it takes the room that the words leave above them.
    const free = mix(space[from] ?? 0.5, space[to] ?? 0.5, ease(at - from));
    // The first scene has the languages at the top, so the carrier hangs below them.
    const under = picker * (1 - ease(Math.min(at, 1))) * (1 - ease(called));
    const share = Math.min(Math.max((free - under - 0.05) / mix(NEEDS[from], NEEDS[to], ease(at - from)), 0.45), 1);
    // With hardly any room in a call, it ends up beyond what the camera sees, and the words have the screen.
    const above = (callSpace - 0.05) / 0.34;
    room += ((above < 0.45 ? 0.25 : Math.min(above, 1)) - room) * follow;
    // In a call on a wide screen it stands between the captions and the clues, and is as big as that gap allows.
    const usual = 12.6 * Math.max(1, 1.75 / camera.aspect);
    const between = (2.95 * pose.near) / (2 * Math.tan((camera.fov * Math.PI) / 360) * camera.aspect * gap.width);
    const wide = mix(usual, Math.max(usual, between), ease(called));
    const distance = (tall ? mix(22.5 / share, 28.5 / room, ease(called)) : wide) / pose.near;
    const seen = 2 * distance * Math.tan((camera.fov * Math.PI) / 360);
    const aside = tall ? 0 : seen * camera.aspect * mix(0.255, gap.middle - 0.5, ease(called));
    const down = tall ? seen * mix(0.46 - 0.23 * share, 0.45 - 0.18 * room, ease(called)) - seen * under : 0;
    camera.position.set(-aside, pose.look + 1.5 - down, distance);
    camera.lookAt(-aside, pose.look - down, 0);
    renderer.render(scene, camera);
    if (!document.hidden && (!hidden || calling)) wake();
  }
  const wake = () => { frameId ||= requestAnimationFrame(draw); };
  let hidden = false;
  addEventListener("resize", size);
  document.addEventListener("visibilitychange", wake);
  size();

  canvas.classList.add("ready");
  return {
    scrollTo(value) { goal = value; wake(); },
    // How much of the window is free above the words of each scene, and how much of the first the languages take, from 0 to 1.
    leave(free, languages) { space = free; picker = languages; wake(); },
    leaveInCall(free, between) { callSpace = free; gap = between; wake(); },
    cover(yes) { hidden = yes; if (!yes) wake(); },
    call(on, meter) { calling = on; speaker = null; loudness = meter ?? (() => 0); wake(); },
    speaking(index) { speaker = index; },
    async engrave(names) { await engrave(names); wake(); },
  };
}
