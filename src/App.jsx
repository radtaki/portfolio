import { useCallback, useEffect, useRef, useState } from "react";
import { STOPS, ROOMS } from "./stops.js";
import { VIDEOS } from "./content.js";
import { thumb } from "./thumbs.js";
import { bell, pluck, splash, found, tick, quiet } from "./bell.js";
import { FINDS, KEYS, saved, save, rank } from "./finds.js";
import sheet from "./finds.webp";
import Plain from "./Plain.jsx";

const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const LAST = STOPS.length - 1, touch = matchMedia("(pointer: coarse)").matches;

const PETALS = [[13, 41, "#ff7a00"], [11, 29, "#ff9500"], [8, 17, "#ffbe0b"]];
const Marigold = () => (
  <svg viewBox="-50 -50 100 100" aria-hidden="true">
    {PETALS.map(([n, r, c]) => <g key={r} fill={c} stroke="#b84300" strokeWidth="1.6">{Array.from({ length: n }, (_, i) => <ellipse key={i} cx={r * 0.78} rx={r * 0.38} ry={r * 0.3} transform={`rotate(${(i / n) * 360})`} />)}<circle r={r * 0.72} stroke="none" /></g>)}
  </svg>
);
const Photo = ({ k }) => <i className="photo" style={{ backgroundImage: `url(${sheet})`, backgroundPosition: `${(KEYS.indexOf(k) / (KEYS.length - 1)) * 100}% 0` }} />;

export default function App() {
  const cv = useRef(null), ride = useRef(null), fade = useRef(null), marks = useRef(null);
  const [state, setState] = useState("loading"); // loading | ready | failed
  const [pct, setPct] = useState(0);
  const [stop, setStop] = useState(0);
  const [room, setRoom] = useState(null);
  const [dark, setDark] = useState(false);
  const [item, setItem] = useState(-1);
  const [opening, setOpening] = useState(false);
  const [video, setVideo] = useState(null);
  const [turned, setTurned] = useState(false); // has found out that you can look around
  const [text, setText] = useState(location.hash === "#text");
  // the game: marigolds off the road, and one thing to find in every room
  const mem = useRef(null);
  mem.current ??= saved();
  const [picked, setPicked] = useState(0);
  const [got, setGot] = useState(mem.current.found);
  const [tip, setTip] = useState(null); // steer | cow | lost
  const [mute, setMute] = useState(false);
  const [miss, setMiss] = useState(0);
  const busy = video != null || text;

  useEffect(() => {
    let dead = false;
    (async () => {
      try {
        const { Ride } = await import("./world/ride.js");
        if (dead) return;
        const r = (ride.current = new Ride(cv.current, {
          still,
          onStop: (i) => {
            setStop(i);
            if (i) setTip((t) => (t === "steer" && i > 1 ? null : t));
            const d = ride.current.road;
            if (i === LAST && d?.count && !d.done) {
              d.done = true;
              d.fall = Math.min(260, d.count * 3); // they all come down again
              mem.current.best = Math.max(mem.current.best, d.count);
              save(mem.current);
            }
          },
          onPick: (n, row) => (setPicked(n), pluck(row), n > 4 && setTip((t) => (t === "steer" ? null : t))),
          onSplash: (n) => (setPicked(n), splash()),
          onCow: (v) => setTip(v ? "cow" : null),
          onRoom: (k) => (setRoom(k), setItem(-1), setOpening(false), setMiss(0)),
          onFade: (v) => fade.current && (fade.current.style.opacity = v),
        }));
        // little lamps over the things you can open
        r.cb.onFrame = () => {
          const el = marks.current;
          if (!el) return;
          const m = Object.fromEntries(r.marks());
          for (const b of el.children) {
            const p = m[b.dataset.k];
            const on = p && p[0] > 12 && p[0] < r.w - 12 && p[1] > 12 && p[1] < r.h - 12;
            b.style.visibility = on ? "visible" : "hidden";
            if (on) b.style.transform = `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)`;
          }
        };
        if (import.meta.env.DEV || location.hostname === "localhost") window.ride = r;
        await r.load((p) => !dead && setPct(p));
        if (!dead) setState("ready");
      } catch (e) {
        if (dead) return;
        console.error(e);
        setState("failed");
        setText(true);
      }
    })();
    return () => {
      dead = true;
      ride.current?.destroy();
    };
  }, []);
  useEffect(() => {
    if (ride.current) ride.current.paused = busy;
  }, [busy, state]);

  const c = STOPS[stop];
  const enter = useCallback(() => {
    if (!c.room || opening) return;
    setOpening(true);
    setDark(!!c.dark);
    ride.current.enter(c.room, !!c.dark).catch((e) => (console.error(e), setOpening(false)));
  }, [c, opening]);
  const leave = useCallback(() => ride.current.leave(), []);
  const inside = room && ROOMS[room === "studio" && dark ? "dark" : room];
  const spot = room && (room === "studio" && dark ? "dark" : room), find = FINDS[spot];
  const ring = useCallback(() => (bell(), ride.current?.rang()), []);
  const start = () => (ring(), !still && setTip("steer"), ride.current.go(1));
  const again = () => {
    const r = ride.current;
    if (r.room) return r.go(0);
    r.again();
    setPicked(0);
  };
  const take = useCallback(() => {
    if (got.includes(spot)) return;
    const all = [...got, spot];
    mem.current.found = all;
    save(mem.current);
    setGot(all);
    found();
  }, [got, spot]);
  /* a tap in a room: was it the thing? */
  const tap = useCallback((x, y) => {
    const r = ride.current, p = r.spot(find.at);
    if (got.includes(spot)) return;
    if (p && Math.hypot(p[0] - x, p[1] - y) < Math.max(26, (find.r * r.h) / r.fov)) take();
    else tick(), setMiss((m) => m + 1);
  }, [find, got, spot, take]);
  useEffect(() => {
    // after a while, offer to help
    if (!find || got.includes(spot)) return;
    const t = setTimeout(() => setMiss((m) => m + 3), 25000);
    return () => clearTimeout(t);
  }, [spot]);
  const pick = useCallback((i) => {
    setItem(i);
    ride.current.focus(i < 0 ? "in" : inside.spots[i].key);
  }, [inside]);
  const lights = () => {
    const r = ride.current;
    r.rooms.studio.dark = false;
    r.t = r.u = 4; // when you step out again, the street has its lights back too
    setDark(false);
    pick(-1);
  };

  /* scroll, swipe and keys drive the rickshaw; inside, dragging looks around */
  useEffect(() => {
    if (busy || state !== "ready") return;
    const r = ride.current, el = cv.current, n = inside?.spots.length ?? 0;
    const step = (d) => pick(((item + 1 + d + n + 1) % (n + 1)) - 1);
    const wheel = (e) => {
      if (e.target.closest?.(".card")?.scrollHeight > e.target.closest?.(".card")?.clientHeight + 2) return;
      e.preventDefault();
      const d = Math.abs(e.deltaY) > Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
      if (r.room) r.drag(-d * 0.35, 0, false);
      else r.move(Math.max(-0.22, Math.min(0.22, d * (e.deltaMode ? 0.04 : 0.0012))));
    };
    const lr = {}, steer = () => (r.steer = (lr.r ? 1 : 0) - (lr.l ? 1 : 0));
    let g = null;
    const down = (e) => (g = { x: e.clientX, y: e.clientY, lx: e.clientX, ly: e.clientY, moved: false });
    const move = (e) => {
      if (e.pointerType === "mouse") {
        r.point(e.clientX, e.clientY);
        // he rides towards the mouse, unless it is over the card or the buttons
        if (!lr.l && !lr.r) r.steer = e.target === el ? Math.max(-1, Math.min(1, ((e.clientX / r.w) * 2 - 1 - 0.26 * (1 - r.narrow)) / 0.34)) : 0;
        if (!g) el.style.cursor = r.room ? "grab" : r.bellAt(e.clientX, e.clientY) ? "pointer" : "";
      }
      if (!g) return;
      if (!g.moved && Math.hypot(e.clientX - g.x, e.clientY - g.y) > 8) (g.moved = true), (g.side = !r.room && Math.abs(e.clientX - g.x) > Math.abs(e.clientY - g.y));
      // a finger: sideways steers, up and down rides
      if (g.side) return e.pointerType !== "mouse" && (r.steer = Math.max(-1, Math.min(1, (e.clientX - g.x) / 70)));
      if (g.moved && r.room) setTurned(true);
      if (g.moved) r.room ? r.drag(e.clientX - g.lx, e.clientY - g.ly) : r.move((g.ly - e.clientY) * 0.0042);
      g.lx = e.clientX;
      g.ly = e.clientY;
    };
    const up = (e) => {
      if (g && !g.moved) r.room ? tap(e.clientX, e.clientY) : r.bellAt(e.clientX, e.clientY) && ring();
      if (g?.side && e.pointerType !== "mouse") r.steer = 0;
      g = null;
      r.release();
    };
    const drop = () => ((g = null), r.release());
    const key = (e) => {
      if (e.key === "Escape" && r.room) return leave();
      if (e.target.closest?.("a,button") && (e.key === " " || e.key === "Enter")) return;
      const fwd = ["ArrowDown", "ArrowRight", " ", "PageDown"].includes(e.key), back = ["ArrowUp", "ArrowLeft", "PageUp"].includes(e.key);
      const way = { ArrowRight: "r", d: "r", D: "r", ArrowLeft: "l", a: "l", A: "l" }[e.key];
      if (/^b$/i.test(e.key)) ring();
      // on the move, left and right steer
      else if (way && !r.room && (e.key.length === 1 || Math.abs(r.v) > 0.8 || lr.l || lr.r)) (lr[way] = true), steer();
      else if (way && !r.room && e.repeat) return;
      else if (e.key === "Enter" && !r.room) enter();
      else if (fwd || back) r.room ? step(fwd ? 1 : -1) : r.go(Math.round(r.t) + (fwd ? 1 : -1));
      else if (r.room && /^[ad]$/i.test(e.key)) r.drag(e.key.toLowerCase() === "a" ? 160 : -160, 0, false), setTurned(true);
      else return;
      e.preventDefault();
    };
    const lift = (e) => {
      const way = { ArrowRight: "r", d: "r", D: "r", ArrowLeft: "l", a: "l", A: "l" }[e.key];
      if (way && lr[way]) (lr[way] = false), steer();
    };
    window.addEventListener("keyup", lift);
    window.addEventListener("wheel", wheel, { passive: false });
    el.addEventListener("pointerdown", down);
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    window.addEventListener("pointercancel", drop);
    window.addEventListener("keydown", key);
    return () => {
      r.steer = 0;
      window.removeEventListener("keyup", lift);
      window.removeEventListener("wheel", wheel);
      el.removeEventListener("pointerdown", down);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
      window.removeEventListener("pointercancel", drop);
      window.removeEventListener("keydown", key);
    };
  }, [busy, state, enter, leave, pick, item, inside, tap, ring]);
  useEffect(() => {
    const k = (e) => e.key === "Escape" && (video != null || text) && (e.stopImmediatePropagation(), setVideo(null), state === "ready" && setText(false));
    window.addEventListener("keydown", k, true);
    return () => window.removeEventListener("keydown", k, true);
  }, [state, video, text]);

  const total = ride.current?.road?.flowers.length ?? 1, k = picked / total, has = got.includes(spot);
  const it = inside?.spots[item], show = it ?? inside ?? c;
  return (
    <>
      <canvas ref={cv} className="world" aria-hidden="true" />
      <div className="marks" ref={marks} hidden={state !== "ready" || text}>
        {inside ? (
          <>
            {inside.spots.map((s, i) => <button key={room + s.key} data-k={s.key} onClick={() => pick(i)}><i /><span>{s.label}</span></button>)}
            {inside.videos?.map((v, i) => <button key={v.id} data-k={`v${i}`} onClick={() => setVideo(i)}><i /><span>Watch</span></button>)}
          </>
        ) : (
          c.room && <button key="door" data-k="door" className="is-door" onClick={enter} tabIndex={-1} aria-hidden="true"><i /><span>{c.door}</span></button>
        )}
      </div>
      {inside && !turned && !text && <p className="hint" key={room}>Drag to look all the way around</p>}
      {tip && !room && !text && <p className={`hint is-${tip}`}>{tip === "cow" ? <button onClick={ring}>She won't move. Ring the bell</button> : touch ? "Slide left and right to steer. Pick up the marigolds" : "Steer with the mouse or the arrow keys. Pick up the marigolds"}</p>}
      <div className="fade" ref={fade} />
      {state === "loading" && !text && <div className="load"><span>Taki</span><i style={{ transform: `scaleX(${0.04 + pct * 0.96})` }} /></div>}
      {state === "ready" && !text && (
        <main className={room ? "room" : ""}>
          <h1 className="sr">Abid Rad Taki</h1>
          <section className="card" key={room ? room + dark : stop} aria-live="polite">
            <h2>{show.title}</h2>
            {show.body && <p>{show.body} {show.href && <a href={show.href} target="_blank" rel="noreferrer">Open it</a>}</p>}
            {show.list && <ul className="card__list">{show.list.map((x) => <li key={x}>{x}</li>)}</ul>}
            {inside && (
              <div className="card__row">
                {inside.spots.map((s, i) => <button key={s.key} aria-pressed={i === item} onClick={() => pick(i === item ? -1 : i)}>{s.label}</button>)}
              </div>
            )}
            {inside?.videos && (
              <div className="card__vids">
                {inside.videos.map((v, i) => <button key={v.id} onClick={() => setVideo(i)} onPointerEnter={(e) => e.pointerType === "mouse" && ride.current.focus(`v${i}`)} onFocus={() => ride.current.focus(`v${i}`)} aria-label={`Watch ${v.title}`}><img src={thumb(v.id)} alt="" /></button>)}
              </div>
            )}
            {inside?.links && (
              <ul className="card__links">
                {inside.links.map(([n, h]) => <li key={n}>{h ? <a href={h} target="_blank" rel="noreferrer">{n}</a> : <span>{n} <small>link coming</small></span>}</li>)}
              </ul>
            )}
            {find && (
              <p className={has ? "find is-got" : "find"}>
                {has ? <><Photo k={spot} /><span>You found {find.name}.</span></> : (
                  <span>Somewhere in here: <b>{find.name}</b>. Tap it when you see it.{miss > 2 && <> <button onClick={() => (ride.current.face(find.at), setMiss(-9))}>Turn me towards it</button></>}{miss < -5 && <> <button onClick={take}>That's it</button></>}</span>
                )}
              </p>
            )}
            {!inside && stop === LAST && (picked > 0 || got.length > 0) && (
              <div className="score">
                <p><b>{rank(k)}.</b> {picked} of {total} marigolds, {got.length} of {KEYS.length} things found.{k < 0.9 && !still && (k >= 0.6 ? " Pick up 90% and you're Mama, which is what everyone here calls their rickshaw puller." : ` Ride again to make ${rank(k + 0.3)}.`)}</p>
                <div>{KEYS.map((n) => got.includes(n) ? <Photo key={n} k={n} /> : <i key={n} className="photo is-none" />)}</div>
              </div>
            )}
            {inside?.light && <button className="go" onClick={lights}>{inside.light}</button>}
            {inside ? <button className={inside.light ? "back" : "go"} onClick={leave}>Back to the street</button>
              : c.room ? <button className="go" onClick={enter} aria-busy={opening}>{opening ? "Opening the door" : c.door}</button>
              : <button className="go" onClick={start}>Get on</button>}
          </section>
          <nav className="route" aria-label="Stops">
            <ol>
              {STOPS.map((s, i) => (
                <li key={s.name} className={i === stop ? "is-on" : i < stop ? "is-past" : ""}>
                  <button onClick={() => ride.current.go(i)} aria-current={i === stop ? "step" : undefined}>{got.includes(KEYS[i - 1]) ? <Photo k={KEYS[i - 1]} /> : <i />}<span>{s.name}</span></button>
                </li>
              ))}
            </ol>
            <button className="route__btn" onClick={() => (stop < LAST ? (stop === 0 && !picked ? start() : ride.current.go(stop + 1)) : again())}>{stop < LAST ? "Next stop" : "Ride again"}</button>
          </nav>
          <div className="tally">
            {!still && <span key={`f${picked}`} className="is-new"><Marigold /><b>{picked}</b><span className="sr"> marigolds picked up</span></span>}
            <span key={`g${got.length}`} className="is-new"><i /><b>{got.length}<small>/{KEYS.length}</small></b><span className="sr"> things found</span></span>
            <button onClick={() => (quiet(!mute), setMute(!mute))} aria-pressed={mute}>{mute ? "Sound off" : "Sound on"}</button>
          </div>
          <div className="top">
            <button onClick={ring}>Ring the bell</button>
            <button onClick={() => setText(true)}>Read it instead</button>
          </div>
        </main>
      )}
      {text && <Plain onClose={state === "failed" ? null : () => setText(false)} />}
      {video != null && <Video v={VIDEOS[video]} onClose={() => setVideo(null)} back={room ? "Back to the cinema" : "Back to the street"} />}
    </>
  );
}

function Video({ v, onClose, back }) {
  const b = useRef(null);
  useEffect(() => b.current.focus(), []);
  return (
    <div className="vid" role="dialog" aria-modal="true" aria-label={v.title} onClick={(e) => e.target === e.currentTarget && onClose()}>
      <div className="vid__box">
        {/* VITE_PREVIEW is only set for the private preview, where YouTube can't be embedded */}
        {import.meta.env.VITE_PREVIEW ? (
          <a href={`https://www.youtube.com/watch?v=${v.id}`} target="_blank" rel="noreferrer"><img src={thumb(v.id)} alt="" /><span>Watch on YouTube</span></a>
        ) : (
          <iframe src={`https://www.youtube-nocookie.com/embed/${v.id}?autoplay=1`} title={v.title} allow="autoplay; encrypted-media; picture-in-picture" allowFullScreen />
        )}
      </div>
      <p>{v.title}</p>
      <button ref={b} onClick={onClose}>{back}</button>
    </div>
  );
}
