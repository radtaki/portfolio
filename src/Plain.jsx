import { ABOUT, NOW, AS_OF, CHAPTERS, VIDEOS, YT_WORKFLOW, YT_LESSON, TRIBHUJ, EVENTS, COMPETITION, FUNNEL, AD_CAMPAIGN, TRIBHUJ_LESSON, PROJECTS, LINKS, PROFILE } from "./content.js";

/* Everything on the site as text, for people in a hurry */
const ANIMALS = [["dog by a850366", "0972e51c873e4956a5da30e7668cd5d5"], ["dog by quander", "9abfce885a834399b2c3ccaed51cd474"], ["cat by erinaekasyaharani", "fc6e597a81ce4dc291dcca6a9e6888ba"], ["cow by Kapi777", "cfacf56db7934b6cb7382fd1c3e428f1"], ["crow by alexanders823", "d5a9b0df4da3493688b63ce42c8a83e2"], ["pigeon by FourthGreen", "5884a0f5200c44ceaa7d0399bea577f9"]];

export default function Plain({ onClose }) {
  const a = AD_CAMPAIGN;
  const links = [["Email", LINKS.email && `mailto:${LINKS.email}`], ["YouTube", LINKS.youtube], ["Instagram", LINKS.instagram], ["LinkedIn", LINKS.linkedin], ["Tribhuj on Instagram", TRIBHUJ.instagram]].filter((l) => l[1]);
  return (
    <div className="plain">
      <article>
        <h1>{PROFILE.name}</h1>
        <p className="lead">{PROFILE.role}. {PROFILE.location}.</p>
        {ABOUT.map((p) => <p key={p}>{p}</p>)}
        <h2>YouTube</h2>
        {CHAPTERS.slice(0, 4).map((c) => <p key={c.title}><b>{c.title}</b> {c.body}</p>)}
        <p className="fine">YouTube numbers as of {AS_OF.youtube}.</p>
        <ul>{VIDEOS.map((v) => <li key={v.id}><a href={`https://www.youtube.com/watch?v=${v.id}`} target="_blank" rel="noreferrer">{v.title}</a></li>)}</ul>
        <h3>How I make a video</h3>
        <dl>{YT_WORKFLOW.map((w) => <div key={w.title}><dt>{w.title}</dt><dd>{w.body}</dd></div>)}</dl>
        <p>{YT_LESSON}</p>
        <h2>IBA</h2>
        <p>{CHAPTERS[4].title} {CHAPTERS[4].body}</p>
        <h2>Tribhuj</h2>
        <p>{TRIBHUJ.intro} {TRIBHUJ.next}.</p>
        <p>{COMPETITION.intro} {COMPETITION.edge}</p>
        <p>300+ students mentored, 1.2K Facebook page followers and 500 Instagram followers, as of {AS_OF.now}.</p>
        <h3>What I ran for students</h3>
        <dl>{EVENTS.map((e) => <div key={e.title}><dt>{e.title}</dt><dd>{e.body} {e.count ? `${e.count}+ ${e.unit}.` : ""}</dd></div>)}</dl>
        <h3>How students found it</h3>
        <dl>{FUNNEL.map((s) => <div key={s.stage}><dt>{s.title}</dt><dd>{s.body}</dd></div>)}</dl>
        <h3>{a.title}</h3>
        <p>{a.line} {a.currency}{a.spend}K spent, {a.currency}{a.revenue}K in revenue.</p>
        <p>{TRIBHUJ_LESSON}</p>
        <h2>Things I've built</h2>
        <dl>{PROJECTS.map((p) => <div key={p.name}><dt>{p.href ? <a href={p.href} target="_blank" rel="noreferrer">{p.name}</a> : p.name}</dt><dd>{p.line}</dd></div>)}</dl>
        <h2>Right now</h2>
        <ul>{NOW.map((n) => <li key={n}>{n}</li>)}</ul>
        <h2>Contact</h2>
        <ul>{links.map(([n, h]) => <li key={n}><a href={h} target="_blank" rel="noreferrer">{n}</a></li>)}</ul>
        <p className="fine">
          Animals in the 3D street, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a> on Sketchfab, simplified: {ANIMALS.map(([who, id], i) => <span key={id}>{i ? ", " : ""}<a href={`https://sketchfab.com/3d-models/${id}`} target="_blank" rel="noreferrer">{who}</a></span>)}. Movements: <a href="http://mocap.cs.cmu.edu" target="_blank" rel="noreferrer">CMU motion capture</a>. Props and skies: <a href="https://polyhaven.com" target="_blank" rel="noreferrer">Poly Haven</a>.
        </p>
      </article>
      {onClose && <button className="plain__x" onClick={onClose}>Back to the street</button>}
    </div>
  );
}
