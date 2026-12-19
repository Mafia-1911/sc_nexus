"use client";

import { useEffect, useRef } from "react";
import * as THREE from "three";
import { Line2 } from "three/addons/lines/Line2.js";
import { LineGeometry } from "three/addons/lines/LineGeometry.js";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";

import land from "./land-dots.json";

/** Landing hero: a dotted globe with the main container lanes into Chattogram, ships moving on
 *  them, a pulse at the port and the road and rail corridor to Dhaka. Decorative (the page text
 *  carries the meaning). Land: Natural Earth 1:110m (public domain), scripts/landing_globe_dots.py. */

type Place = { name: string; lat: number; lon: number };

const CTG: Place = { name: "Chattogram", lat: 22.31, lon: 91.8 };
const DHAKA: Place = { name: "Dhaka", lat: 23.73, lon: 90.41 };
// Transhipment hubs and mainline ports that feed Chattogram (illustrative, not volumes).
const ORIGINS: Place[] = [
  { name: "Shanghai", lat: 31.23, lon: 121.47 },
  { name: "Busan", lat: 35.1, lon: 129.04 },
  { name: "Singapore", lat: 1.26, lon: 103.84 },
  { name: "Port Klang", lat: 3.0, lon: 101.39 },
  { name: "Colombo", lat: 6.95, lon: 79.84 },
  { name: "Nhava Sheva", lat: 18.95, lon: 72.95 },
  { name: "Jebel Ali", lat: 25.01, lon: 55.06 },
  { name: "Rotterdam", lat: 51.95, lon: 4.14 },
];
const CENTER_LON = 84; // the story view: Bay of Bengal in front, lanes from both sides
const TILT = THREE.MathUtils.degToRad(17);
const SWAY = THREE.MathUtils.degToRad(24); // gentle back-and-forth instead of a full spin
const SWAY_PERIOD_S = 48;

function vec(lat: number, lon: number, r = 1): THREE.Vector3 {
  const la = THREE.MathUtils.degToRad(lat);
  const lo = THREE.MathUtils.degToRad(lon);
  return new THREE.Vector3(r * Math.cos(la) * Math.cos(lo), r * Math.sin(la), -r * Math.cos(la) * Math.sin(lo));
}

/** Great-circle arc from a to b, lifted off the surface in proportion to its length. */
function arc(a: Place, b: Place, steps: number, lift?: number): THREE.Vector3[] {
  const u = vec(a.lat, a.lon);
  const v = vec(b.lat, b.lon);
  const w = u.angleTo(v);
  const h = lift ?? 0.025 + 0.2 * (w / Math.PI);
  const out: THREE.Vector3[] = [];
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const p = u
      .clone()
      .multiplyScalar(Math.sin((1 - t) * w) / Math.sin(w))
      .add(v.clone().multiplyScalar(Math.sin(t * w) / Math.sin(w)));
    out.push(p.normalize().multiplyScalar(1.003 + h * Math.sin(Math.PI * t)));
  }
  return out;
}

type Theme = { dark: boolean; land: THREE.Color; highlight: THREE.Color; body: THREE.Color; rim: THREE.Color; lane: THREE.Color; port: THREE.Color; ship: THREE.Color };

function readTheme(): Theme {
  const css = getComputedStyle(document.documentElement);
  const get = (name: string, fallback: string) => new THREE.Color(css.getPropertyValue(name).trim() || fallback);
  const bg = get("--bg", "#f3f8fa");
  const dark = bg.getHSL({ h: 0, s: 0, l: 0 }).l < 0.3;
  const primary = get("--primary", "#0b7a80");
  const surface = get("--surface", "#ffffff");
  const text = get("--text", "#0a2233");
  return {
    dark,
    land: dark ? primary.clone().lerp(text, 0.15) : primary.clone().lerp(text, 0.25),
    highlight: get("--series-2", "#e5603f"),
    body: dark ? surface.clone().lerp(primary, 0.05) : surface.clone().lerp(primary, 0.15),
    rim: dark ? primary.clone() : primary.clone().lerp(surface, 0.35),
    lane: dark ? primary.clone() : primary.clone().lerp(text, 0.1),
    port: get("--series-2", "#e5603f"),
    ship: get("--accent-sand", "#bd8400"),
  };
}

const DOT_VERT = /* glsl */ `
  attribute float hl;
  uniform float uSize;
  varying float vHl;
  varying float vFacing;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vec3 n = normalize(normalMatrix * position);
    vFacing = dot(n, normalize(-mv.xyz));
    vHl = hl;
    gl_PointSize = uSize * (1.0 + hl * 0.5);
    gl_Position = projectionMatrix * mv;
  }`;
const DOT_FRAG = /* glsl */ `
  uniform vec3 uColor;
  uniform vec3 uHighlight;
  uniform float uOpacity;
  varying float vHl;
  varying float vFacing;
  void main() {
    float d = length(gl_PointCoord - 0.5);
    if (d > 0.5) discard;
    float a = smoothstep(0.5, 0.3, d) * uOpacity * clamp(vFacing * 1.6, 0.0, 1.0);
    gl_FragColor = vec4(mix(uColor, uHighlight, vHl), a);
    #include <colorspace_fragment>
  }`;
const BODY_VERT = /* glsl */ `
  varying vec3 vN;
  varying vec3 vV;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vN = normalize(normalMatrix * normal);
    vV = normalize(-mv.xyz);
    gl_Position = projectionMatrix * mv;
  }`;
const BODY_FRAG = /* glsl */ `
  uniform vec3 uBody;
  uniform vec3 uRim;
  uniform float uRimMix;
  varying vec3 vN;
  varying vec3 vV;
  void main() {
    float f = pow(1.0 - clamp(dot(vN, vV), 0.0, 1.0), 2.5);
    float l = clamp(dot(vN, normalize(vec3(-0.45, 0.55, 0.7))), 0.0, 1.0); // soft key light, top left
    vec3 c = uBody * (0.9 + 0.14 * l);
    gl_FragColor = vec4(mix(c, uRim, f * uRimMix), 1.0);
    #include <colorspace_fragment>
  }`;
const HALO_FRAG = /* glsl */ `
  uniform vec3 uRim;
  uniform float uStrength;
  varying vec3 vN;
  varying vec3 vV;
  void main() {
    float f = smoothstep(0.0, 0.5, -dot(vN, vV));
    gl_FragColor = vec4(uRim, pow(f, 2.2) * uStrength);
    #include <colorspace_fragment>
  }`;
const SHIP_VERT = /* glsl */ `
  uniform float uSize;
  varying float vFacing;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.0);
    vFacing = dot(normalize(normalMatrix * position), normalize(-mv.xyz));
    gl_PointSize = uSize;
    gl_Position = projectionMatrix * mv;
  }`;
const SHIP_FRAG = /* glsl */ `
  uniform vec3 uColor;
  varying float vFacing;
  void main() {
    float d = length(gl_PointCoord - 0.5);
    if (d > 0.5) discard;
    float core = smoothstep(0.22, 0.12, d);
    float glow = smoothstep(0.5, 0.15, d) * 0.45;
    gl_FragColor = vec4(uColor, max(core, glow) * clamp(vFacing * 2.0, 0.0, 1.0));
    #include <colorspace_fragment>
  }`;

export default function Globe() {
  const host = useRef<HTMLDivElement>(null);
  const labels = useRef<(HTMLSpanElement | null)[]>([]);

  useEffect(() => {
    const el = host.current;
    if (!el) return;
    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "low-power" });
    } catch {
      return; // no WebGL: the soft gradient behind stays as the visual
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setClearColor(0x000000, 0);
    const canvas = renderer.domElement;
    canvas.setAttribute("aria-hidden", "true");
    canvas.style.cssText = "position:absolute;inset:0;width:100%;height:100%;opacity:0;transition:opacity 900ms ease;touch-action:pan-y;cursor:grab";
    el.prepend(canvas);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);
    camera.position.set(0, 0, 4.55);
    const tilt = new THREE.Group();
    tilt.rotation.x = TILT;
    const globe = new THREE.Group();
    tilt.add(globe);
    scene.add(tilt);
    const baseYaw = -THREE.MathUtils.degToRad(CENTER_LON) - Math.PI / 2;
    globe.rotation.y = baseYaw;

    // Body and halo
    const uniformsBody = { uBody: { value: new THREE.Color() }, uRim: { value: new THREE.Color() }, uRimMix: { value: 0.5 } };
    const body = new THREE.Mesh(
      new THREE.SphereGeometry(0.995, 72, 48),
      new THREE.ShaderMaterial({ uniforms: uniformsBody, vertexShader: BODY_VERT, fragmentShader: BODY_FRAG }),
    );
    globe.add(body);
    const uniformsHalo = { uRim: { value: new THREE.Color() }, uStrength: { value: 0.5 } };
    const halo = new THREE.Mesh(
      new THREE.SphereGeometry(1.16, 64, 32),
      new THREE.ShaderMaterial({
        uniforms: uniformsHalo,
        vertexShader: BODY_VERT,
        fragmentShader: HALO_FRAG,
        side: THREE.BackSide,
        transparent: true,
        depthWrite: false,
      }),
    );
    tilt.add(halo); // the halo does not turn with the globe

    // Land dots, Bangladesh highlighted
    const n = land.n;
    const pos = new Float32Array(n * 3);
    const hl = new Float32Array(n);
    const bd = vec(23.7, 90.3);
    for (let i = 0; i < n; i++) {
      const p = vec(land.d[2 * i] / land.q, land.d[2 * i + 1] / land.q, 1.002);
      pos.set([p.x, p.y, p.z], i * 3);
      hl[i] = p.clone().normalize().angleTo(bd) < THREE.MathUtils.degToRad(3.2) ? 1 : 0;
    }
    const dotGeo = new THREE.BufferGeometry();
    dotGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    dotGeo.setAttribute("hl", new THREE.BufferAttribute(hl, 1));
    const uniformsDots = {
      uSize: { value: 2.4 },
      uColor: { value: new THREE.Color() },
      uHighlight: { value: new THREE.Color() },
      uOpacity: { value: 0.9 },
    };
    const dotMat = new THREE.ShaderMaterial({ uniforms: uniformsDots, vertexShader: DOT_VERT, fragmentShader: DOT_FRAG, transparent: true, depthWrite: false });
    globe.add(new THREE.Points(dotGeo, dotMat));

    // Lanes: a faint base line and flowing dashes towards Chattogram
    const lineMats: LineMaterial[] = [];
    const flowMats: LineMaterial[] = [];
    const paths: THREE.Vector3[][] = [];
    const addLine = (pts: THREE.Vector3[], width: number, opacity: number, dashed: boolean) => {
      const geo = new LineGeometry();
      geo.setPositions(pts.flatMap((p) => [p.x, p.y, p.z]));
      const mat = new LineMaterial({ linewidth: width, transparent: true, opacity, depthWrite: false, dashed, dashSize: 0.045, gapSize: 0.085 });
      const line = new Line2(geo, mat);
      if (dashed) line.computeLineDistances();
      globe.add(line);
      return mat;
    };
    for (const o of ORIGINS) {
      const pts = arc(o, CTG, 96);
      paths.push(pts);
      lineMats.push(addLine(pts, 1.1, 0.32, false));
      flowMats.push(addLine(pts, 2.2, 0.95, true));
    }
    const corridorPts = arc(CTG, DHAKA, 24, 0.012);
    const corridorMat = addLine(corridorPts, 3, 1, true);
    corridorMat.dashSize = 0.006;
    corridorMat.gapSize = 0.004;

    // Ships: two per lane, at different points along it
    const shipCount = ORIGINS.length * 2;
    const shipPos = new Float32Array(shipCount * 3);
    const shipGeo = new THREE.BufferGeometry();
    shipGeo.setAttribute("position", new THREE.BufferAttribute(shipPos, 3));
    const uniformsShip = { uSize: { value: 9 }, uColor: { value: new THREE.Color() } };
    const shipMat = new THREE.ShaderMaterial({ uniforms: uniformsShip, vertexShader: SHIP_VERT, fragmentShader: SHIP_FRAG, transparent: true, depthWrite: false });
    globe.add(new THREE.Points(shipGeo, shipMat));
    const phase = ORIGINS.flatMap((_, i) => [(i * 0.37) % 1, (i * 0.37 + 0.5) % 1]);
    const placeShips = (t: number) => {
      for (let s = 0; s < shipCount; s++) {
        const path = paths[Math.floor(s / 2)];
        const f = (phase[s] + t / (26 + (s % 5) * 3)) % 1;
        const k = f * (path.length - 1);
        const a = path[Math.floor(k)];
        const b = path[Math.min(path.length - 1, Math.floor(k) + 1)];
        const p = a.clone().lerp(b, k - Math.floor(k));
        shipPos.set([p.x, p.y, p.z], s * 3);
      }
      shipGeo.attributes.position.needsUpdate = true;
    };

    // Port pulse and markers
    const ctg = vec(CTG.lat, CTG.lon, 1.006);
    const dhaka = vec(DHAKA.lat, DHAKA.lon, 1.006);
    const rings = [0, 1].map(() => {
      const ring = new THREE.Mesh(
        new THREE.RingGeometry(0.018, 0.024, 48),
        new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }),
      );
      ring.position.copy(ctg);
      ring.lookAt(ctg.clone().multiplyScalar(2));
      globe.add(ring);
      return ring;
    });
    const markerMats = [ctg, dhaka].map((p, i) => {
      const mat = new THREE.MeshBasicMaterial({ depthWrite: false, transparent: true });
      const dot = new THREE.Mesh(new THREE.CircleGeometry(i === 0 ? 0.013 : 0.009, 32), mat);
      dot.position.copy(p);
      dot.lookAt(p.clone().multiplyScalar(2));
      globe.add(dot);
      return mat;
    });

    let dark = false;
    const applyTheme = () => {
      const t = readTheme();
      dark = t.dark;
      uniformsBody.uBody.value.copy(t.body);
      uniformsBody.uRim.value.copy(t.rim);
      uniformsHalo.uRim.value.copy(t.rim);
      uniformsBody.uRimMix.value = t.dark ? 0.42 : 0.4;
      uniformsHalo.uStrength.value = t.dark ? 0.42 : 0.2;
      uniformsDots.uColor.value.copy(t.land);
      uniformsDots.uHighlight.value.copy(t.highlight);
      uniformsDots.uOpacity.value = t.dark ? 0.85 : 0.75;
      uniformsShip.uColor.value.copy(t.ship);
      const blend = t.dark ? THREE.AdditiveBlending : THREE.NormalBlending;
      for (const m of [...lineMats, ...flowMats]) {
        m.color.copy(t.lane);
        m.blending = blend;
        m.needsUpdate = true;
      }
      corridorMat.color.copy(t.port);
      for (const r of rings) (r.material as THREE.MeshBasicMaterial).color.copy(t.port);
      markerMats[0].color.copy(t.port);
      markerMats[1].color.copy(t.port);
      shipMat.blending = blend;
      shipMat.needsUpdate = true;
    };
    applyTheme();

    // Size
    let width = 0;
    let height = 0;
    const resize = () => {
      width = el.clientWidth;
      height = el.clientHeight;
      if (!width || !height) return;
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      const px = renderer.getPixelRatio();
      for (const m of [...lineMats, ...flowMats, corridorMat]) m.resolution.set(width * px, height * px);
      uniformsDots.uSize.value = Math.max(1.6, Math.min(width, height) / 190) * px;
      uniformsShip.uSize.value = Math.max(6, Math.min(width, height) / 52) * px;
    };
    resize();

    // Labels follow their points (HTML overlay, hidden when the point turns away)
    const world = new THREE.Vector3();
    const toCam = new THREE.Vector3();
    const placeLabels = () => {
      [ctg, dhaka].forEach((p, i) => {
        const label = labels.current[i];
        if (!label) return;
        world.copy(p);
        globe.localToWorld(world);
        toCam.copy(camera.position).sub(world).normalize();
        const facing = world.clone().normalize().dot(toCam);
        const s = world.project(camera);
        label.style.opacity = facing > 0.25 ? "1" : "0";
        label.style.transform = `translate(${((s.x + 1) / 2) * width}px, ${((1 - s.y) / 2) * height}px)`;
      });
    };

    // Drag to turn (horizontal only; vertical scrolling stays with the page)
    let dragX: number | null = null;
    let userYaw = 0;
    let spin = 0;
    const onDown = (e: PointerEvent) => {
      dragX = e.clientX;
      canvas.setPointerCapture(e.pointerId);
      canvas.style.cursor = "grabbing";
    };
    const onMove = (e: PointerEvent) => {
      if (dragX === null) return;
      const dx = e.clientX - dragX;
      dragX = e.clientX;
      userYaw += dx * 0.006;
      spin = dx * 0.006;
      if (reduce) render(0);
    };
    const onUp = (e: PointerEvent) => {
      dragX = null;
      if (canvas.hasPointerCapture(e.pointerId)) canvas.releasePointerCapture(e.pointerId);
      canvas.style.cursor = "grab";
    };
    canvas.addEventListener("pointerdown", onDown);
    canvas.addEventListener("pointermove", onMove);
    canvas.addEventListener("pointerup", onUp);
    canvas.addEventListener("pointercancel", onUp);

    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let elapsed = 0;
    const render = (dt: number) => {
      elapsed += dt;
      if (dragX === null) {
        userYaw += spin;
        spin *= 0.94; // a flick keeps turning a little
        userYaw *= 0.995; // and the story view comes back
      }
      const sway = reduce ? 0 : SWAY * Math.sin((elapsed / SWAY_PERIOD_S) * Math.PI * 2);
      globe.rotation.y = baseYaw + sway + userYaw;
      if (!reduce) {
        for (const m of flowMats) m.dashOffset -= dt * 0.11;
        corridorMat.dashOffset -= dt * 0.02;
        rings.forEach((r, i) => {
          const f = (elapsed / 2.4 + i * 0.5) % 1;
          r.scale.setScalar(1 + f * 2.6);
          (r.material as THREE.MeshBasicMaterial).opacity = (1 - f) * (dark ? 0.9 : 0.75);
        });
      } else {
        rings.forEach((r) => ((r.material as THREE.MeshBasicMaterial).opacity = 0.6));
      }
      placeShips(reduce ? 4 : elapsed);
      renderer.render(scene, camera);
      placeLabels();
      if (canvas.style.opacity !== "1") canvas.style.opacity = "1";
    };

    // Run only while visible on screen and the tab is in front
    let frame = 0;
    let last = 0;
    let onScreen = true;
    const loop = (now: number) => {
      const dt = last ? Math.min((now - last) / 1000, 0.05) : 0;
      last = now;
      render(dt);
      frame = requestAnimationFrame(loop);
    };
    const start = () => {
      if (reduce || frame || !onScreen || document.hidden) return;
      last = 0;
      frame = requestAnimationFrame(loop);
    };
    const stop = () => {
      cancelAnimationFrame(frame);
      frame = 0;
    };
    const io = new IntersectionObserver(([entry]) => {
      onScreen = entry.isIntersecting;
      if (onScreen) start();
      else stop();
    });
    io.observe(el);
    const onVisibility = () => (document.hidden ? stop() : start());
    document.addEventListener("visibilitychange", onVisibility);
    const ro = new ResizeObserver(() => {
      resize();
      if (reduce || !frame) render(0);
    });
    ro.observe(el);
    // Theme: the toggle sets data-theme; the system setting can change too
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const onTheme = () => {
      applyTheme();
      if (reduce || !frame) render(0);
    };
    const mo = new MutationObserver(onTheme);
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme", "class"] });
    mq.addEventListener("change", onTheme);

    render(0);
    start();

    return () => {
      stop();
      io.disconnect();
      ro.disconnect();
      mo.disconnect();
      mq.removeEventListener("change", onTheme);
      document.removeEventListener("visibilitychange", onVisibility);
      canvas.removeEventListener("pointerdown", onDown);
      canvas.removeEventListener("pointermove", onMove);
      canvas.removeEventListener("pointerup", onUp);
      canvas.removeEventListener("pointercancel", onUp);
      scene.traverse((obj) => {
        const mesh = obj as THREE.Mesh;
        mesh.geometry?.dispose();
        const mat = mesh.material as THREE.Material | THREE.Material[] | undefined;
        if (Array.isArray(mat)) mat.forEach((m) => m.dispose());
        else mat?.dispose();
      });
      renderer.dispose();
      canvas.remove();
    };
  }, []);

  return (
    <div ref={host} className="absolute inset-0">
      {[CTG, DHAKA].map((p, i) => (
        <span
          key={p.name}
          ref={(node) => {
            labels.current[i] = node;
          }}
          aria-hidden
          className="pointer-events-none absolute left-0 top-0 opacity-0 transition-opacity duration-500"
        >
          <span
            className={`absolute whitespace-nowrap rounded-full border border-border bg-surface/90 px-2 py-0.5 text-[11px] font-medium text-text shadow-sm backdrop-blur ${
              i === 0 ? "left-2 top-1.5" : "-translate-x-full -translate-y-full -left-2 -top-1.5"
            }`}
          >
            {i === 0 ? "Chattogram port" : "Dhaka"}
          </span>
        </span>
      ))}
    </div>
  );
}
