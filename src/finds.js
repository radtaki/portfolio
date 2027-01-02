/* One small thing to find in every room. They are all really in the pictures.
   at: where it is across the room's picture (0 to 1), r: how close a tap has to be, in degrees.
   Their photographs, in this order, are in finds.webp */
export const FINDS = {
  home: { name: "a wooden elephant", at: [0.7203, 0.4345], r: 4 },
  cinema: { name: "a ticket somebody dropped", at: [0.988, 0.672], r: 5 },
  dark: { name: "the teapot", at: [0.2035, 0.654], r: 5 },
  studio: { name: "an old cine camera", at: [0.392, 0.556], r: 4 },
  iba: { name: "the chalk", at: [0.479, 0.5465], r: 3.5 },
  tribhuj: { name: "a white pot", at: [0.1685, 0.51], r: 4 },
  events: { name: "the microphone", at: [0.4035, 0.505], r: 4 },
  ads: { name: "a megaphone", at: [0.5445, 0.5675], r: 4 },
  bazaar: { name: "a cash till", at: [0.8355, 0.546], r: 4 },
  tea: { name: "the brass kettle", at: [0.5545, 0.517], r: 4 },
};
export const KEYS = Object.keys(FINDS);

const KEY = "taki-ride";
export function saved() {
  try { return { found: [], best: 0, ...JSON.parse(localStorage.getItem(KEY)) }; } catch { return { found: [], best: 0 }; }
}
export function save(v) {
  try { localStorage.setItem(KEY, JSON.stringify(v)); } catch {} // no storage in the preview
}
/* what the street calls you */
export const rank = (k) => (k >= 0.9 ? "Mama" : k >= 0.6 ? "Puller" : k >= 0.3 ? "Regular" : "Passenger");
