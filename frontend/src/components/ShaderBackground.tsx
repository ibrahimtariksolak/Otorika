"use client";

import { useEffect, useRef } from "react";

/**
 * Ana sayfa karşılamasının arka planı: yavaşça akan sıcak bir bulutsu ve
 * üstünde titreşen yıldızlar, ara sıra çapraz kayan bir parıltı.
 *
 * LİSANS: Bu shader Otorika için SIFIRDAN yazıldı (MIT, depo lisansı).
 * Önceki sürüm 21st.dev'deki "animated-shader-hero" bileşeninden
 * uyarlanmıştı; o bileşenin sayfası "License: unknown" diyor ve 21st.dev
 * şartları içeriğin izinsiz yeniden dağıtımını yasaklıyor -- açık kaynak
 * bir depoda tutulamazdı. Kullanılan teknikler (fbm gürültü, ızgara
 * hücresine hash'lenmiş yıldızlar) genel bilgidir; buradaki kod ve
 * yapı özgündür. Başka bir kaynaktan shader kopyalamayın: lisansı
 * açıkça MIT/CC0 gibi uyumlu değilse depoya giremez.
 *
 * Davranış:
 *  - WebGL1 (geniş destek), tek tam ekran üçgen, DPR en fazla 1.5 ve
 *    yarım çözünürlükte çizim: tam ekran gürültü shader'ı GPU'yu zorlar.
 *  - Sekme gizliyken ya da bölüm ekran dışındayken döngü durur.
 *  - prefers-reduced-motion: tek sabit kare.
 *  - Merkez vinyeti: başlığın bindiği orta alan koyu kalır, parlaklık
 *    kenarlarda; metnin kontrastı CSS katmanına değil kaynağa bağlı.
 *  - WebGL yoksa kanvas çizilmez, kapsayıcının düz koyu zemini görünür.
 */

const VERTEX_SRC = `attribute vec2 a_pos;
void main() { gl_Position = vec4(a_pos, 0.0, 1.0); }`;

const FRAGMENT_SRC = `precision mediump float;
uniform vec2 u_res;
uniform float u_t;

// Sitenin paleti (globals.css): kahve-siyah, kiremit, turuncu, krem.
const vec3 C_DEEP  = vec3(0.090, 0.071, 0.059);
const vec3 C_EMBER = vec3(0.761, 0.251, 0.165);
const vec3 C_AMBER = vec3(0.878, 0.584, 0.263);
const vec3 C_CREAM = vec3(0.945, 0.902, 0.839);

float hash(vec2 p) {
  p = fract(p * vec2(443.897, 441.423));
  p += dot(p, p.yx + 19.19);
  return fract((p.x + p.y) * p.x);
}

float vnoise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(i);
  float b = hash(i + vec2(1.0, 0.0));
  float c = hash(i + vec2(0.0, 1.0));
  float d = hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float sum = 0.0;
  float amp = 0.55;
  mat2 turn = mat2(0.8, 0.6, -0.6, 0.8);
  for (int k = 0; k < 5; k++) {
    sum += amp * vnoise(p);
    p = turn * p * 2.02 + 3.7;
    amp *= 0.5;
  }
  return sum;
}

// Bir yıldız katmanı: her ızgara hücresinde en fazla bir yıldız.
float stars(vec2 p, float density, float t) {
  vec2 cell = floor(p);
  vec2 local = fract(p) - 0.5;
  float h = hash(cell);
  if (h > density) return 0.0;
  vec2 offset = vec2(hash(cell + 7.1), hash(cell + 13.3)) - 0.5;
  float d = length(local - offset * 0.7);
  float twinkle = 0.55 + 0.45 * sin(t * (1.0 + 2.5 * h) + h * 40.0);
  return smoothstep(0.09, 0.0, d) * twinkle;
}

void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5 * u_res) / min(u_res.x, u_res.y);
  float t = u_t;

  // Akan bulutsu: iki kat alan bükmesi, yavaş yatay sürüklenme.
  vec2 q = uv * 1.6 + vec2(t * 0.025, 0.0);
  vec2 warp = vec2(fbm(q + vec2(0.0, t * 0.04)), fbm(q + vec2(5.2, -t * 0.03)));
  float neb = fbm(q + 1.8 * warp);
  neb = smoothstep(0.35, 1.05, neb);

  vec3 col = C_DEEP;
  col = mix(col, C_EMBER * 0.55, neb * 0.85);
  col = mix(col, C_AMBER * 0.75, pow(neb, 3.0) * 0.6);

  // Yıldızlar: farklı yoğunluk ve hızda üç katman (paralaks).
  vec2 sp = uv + vec2(t * 0.01, 0.0);
  float s = stars(sp * 22.0, 0.10, t) * 0.9
          + stars(sp * 38.0 + 11.0, 0.08, t * 1.3) * 0.6
          + stars(sp * 64.0 + 29.0, 0.06, t * 1.7) * 0.4;
  col += C_CREAM * s;

  // Kayan parıltı: ~9 saniyede bir çapraz geçen ince bir iz.
  float cycle = fract(t / 9.0);
  vec2 dir = normalize(vec2(1.0, -0.35));
  vec2 head = vec2(-1.2, 0.55) + dir * cycle * 3.2;
  vec2 rel = uv - head;
  float along = dot(rel, dir);
  float across = abs(rel.x * dir.y - rel.y * dir.x);
  // Kuyruk: başta 1, 0.45 geride 0. (smoothstep kenarları ters verilirse
  // kuyruk sönmez, ekranı boydan boya kesen bir çizgi olur.)
  float trail = smoothstep(-0.45, 0.0, along) * step(along, 0.0)
              * smoothstep(0.005, 0.0, across) * (1.0 - cycle);
  col += C_AMBER * trail * 1.4;

  // Merkez vinyeti: orta alan (başlık) sakin ve koyu.
  float v = smoothstep(0.08, 0.95, length(uv * vec2(0.85, 1.15)));
  col *= mix(0.28, 1.0, v);

  gl_FragColor = vec4(col, 1.0);
}`;

export function ShaderBackground({ className }: { className?: string }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const gl = canvas.getContext("webgl", { antialias: false });
    if (!gl) return;

    function compile(type: number, src: string) {
      const sh = gl!.createShader(type);
      if (!sh) return null;
      gl!.shaderSource(sh, src);
      gl!.compileShader(sh);
      if (!gl!.getShaderParameter(sh, gl!.COMPILE_STATUS)) {
        // Sessizce boş kanvas bırakmak yerine nedeni yaz; zemin rengi yine görünür.
        console.error("ShaderBackground derlenemedi:", gl!.getShaderInfoLog(sh));
        gl!.deleteShader(sh);
        return null;
      }
      return sh;
    }

    const vs = compile(gl.VERTEX_SHADER, VERTEX_SRC);
    const fs = compile(gl.FRAGMENT_SHADER, FRAGMENT_SRC);
    const program = gl.createProgram();
    const buffer = gl.createBuffer();
    if (!vs || !fs || !program || !buffer) return;
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      console.error("ShaderBackground bağlanamadı:", gl.getProgramInfoLog(program));
      return;
    }
    gl.useProgram(program);

    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(program, "a_pos");
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

    const uRes = gl.getUniformLocation(program, "u_res");
    const uT = gl.getUniformLocation(program, "u_t");

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let raf = 0;
    let visible = true;
    const start = performance.now();

    function resize() {
      if (!canvas || !gl) return;
      const scale = Math.min(window.devicePixelRatio || 1, 1.5) * 0.5;
      canvas.width = Math.max(1, Math.round(canvas.clientWidth * scale));
      canvas.height = Math.max(1, Math.round(canvas.clientHeight * scale));
      gl.viewport(0, 0, canvas.width, canvas.height);
    }

    function draw(now: number) {
      if (!gl || !canvas) return;
      gl.uniform2f(uRes, canvas.width, canvas.height);
      // Azaltılmış harekette dolu görünen sabit bir an.
      gl.uniform1f(uT, reduceMotion ? 20.0 : (now - start) / 1000 + 20.0);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    }

    function loop(now: number) {
      draw(now);
      raf = requestAnimationFrame(loop);
    }
    function startLoop() {
      if (reduceMotion || raf || document.hidden || !visible) return;
      raf = requestAnimationFrame(loop);
    }
    function stopLoop() {
      if (raf) cancelAnimationFrame(raf);
      raf = 0;
    }
    function onResize() {
      resize();
      draw(performance.now());
    }
    function onVisibility() {
      if (document.hidden) stopLoop();
      else startLoop();
    }

    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      if (visible) startLoop();
      else stopLoop();
    });
    observer.observe(canvas);

    resize();
    draw(performance.now());
    startLoop();
    window.addEventListener("resize", onResize);
    document.addEventListener("visibilitychange", onVisibility);

    return () => {
      stopLoop();
      observer.disconnect();
      window.removeEventListener("resize", onResize);
      document.removeEventListener("visibilitychange", onVisibility);
      gl.deleteProgram(program);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      gl.deleteBuffer(buffer);
    };
  }, []);

  return <canvas ref={canvasRef} aria-hidden className={`block h-full w-full ${className ?? ""}`} />;
}
