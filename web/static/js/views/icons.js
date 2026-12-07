// Icons for the audience deck: one per facet, and one per value where a
// picture says it faster than the words do.
//
// All are 24×24, stroked with currentColor, so they follow the theme and need
// no second set for dark mode. Figures are plain silhouettes on purpose: at
// 26px anything more detailed turns to mush, and anything more specific starts
// caricaturing the people it is meant to stand for.

const S = (inner) => inner;

// --------------------------------------------------------------- facets

export const FACET = {
  industry: '<path d="M3 21h18M5 21V8l7-5 7 5v13M9 21v-5h6v5"/>',
  age_band: '<circle cx="12" cy="8" r="3.4"/><path d="M5.5 21a6.5 6.5 0 0 1 13 0"/><path d="M12 1.6v1.4"/>',
  gender: '<circle cx="9" cy="9" r="3.2"/><circle cx="16" cy="16" r="3.2"/><path d="M11.4 11.4l2.2 2.2M16 9.6V5m0 0h-3.4M16 5l-3 3"/>',
  education: '<path d="M12 4L2 9l10 5 10-5-10-5z"/><path d="M5 11v5c0 1.7 3.1 3 7 3s7-1.3 7-3v-5"/>',
  occupation: '<rect x="3" y="7.5" width="18" height="12" rx="2"/><path d="M9 7.5V5.6c0-.9.7-1.6 1.6-1.6h2.8c.9 0 1.6.7 1.6 1.6v1.9M3 12.5h18"/>',
  income_band: '<circle cx="12" cy="12" r="8.2"/><path d="M12 7.4v9.2M14.6 9.6c-.6-.7-1.6-1.1-2.6-1.1-1.5 0-2.6.8-2.6 1.9 0 2.6 5.2 1.4 5.2 4 0 1.1-1.1 1.9-2.6 1.9-1.1 0-2.1-.4-2.7-1.2"/>',
  region: '<circle cx="12" cy="12" r="8.4"/><path d="M3.6 12h16.8M12 3.6a15 15 0 0 1 0 16.8 15 15 0 0 1 0-16.8"/>',
  locality: '<path d="M3 21h18M6 21V10l5-3.5V21M14 21v-8l5 2.5V21"/>',
  language: '<path d="M3.2 6.6h9.2M7.8 4.8v1.8M10.4 6.6c0 3.6-2.6 6.6-6.2 7.8M6 10.2c.9 1.9 2.6 3.3 4.7 3.9"/><path d="M12.4 20l4-9.6 4 9.6M14 17h5"/>',
  fluency: '<path d="M20 14.4a2.6 2.6 0 0 1-2.6 2.6H8.2L4 20.4V6.6A2.6 2.6 0 0 1 6.6 4h10.8A2.6 2.6 0 0 1 20 6.6z"/><path d="M8.5 10.5h7M8.5 13.6h4"/>',
  tech_literacy: '<rect x="6.5" y="2.6" width="11" height="18.8" rx="2.4"/><path d="M10.6 18.6h2.8"/><path d="M9.6 7.2c0-1.3 1.1-2.2 2.4-2.2s2.4.9 2.4 2.2c0 1.6-2.4 1.6-2.4 3.4"/>',
  device: '<rect x="2.6" y="5" width="13.4" height="9.6" rx="1.6"/><path d="M2.6 17.4h13.4"/><rect x="17.4" y="9.6" width="4" height="9.8" rx="1.3"/>',
  accessibility: '<circle cx="12" cy="4.6" r="1.9"/><path d="M4.8 8.6c2.3.9 4.7 1.4 7.2 1.4s4.9-.5 7.2-1.4M12 10v4.4m0 0l-2.7 6m2.7-6l2.7 6"/>',
  relationship: '<path d="M12 20s-7.2-4.3-7.2-9A4.1 4.1 0 0 1 12 8.4a4.1 4.1 0 0 1 7.2 2.6c0 4.7-7.2 9-7.2 9z"/>',
};

// --------------------------------------------------------------- figures

const HEAD = (cy = 5.4, r = 2.9) => `<circle cx="12" cy="${cy}" r="${r}"/>`;
const CHILD = `${HEAD(6.6, 2.5)}<path d="M8.8 11.2h6.4l-1 5.2h-1.1V21h-2.2v-4.6H9.8z"/>`;
const YOUTH = `${HEAD()}<path d="M8.4 9.6h7.2v7.2h-2V22h-3.2v-5.2h-2z"/>`;
const ADULT = `${HEAD()}<path d="M7.8 9.6h8.4l-.9 7.2h-1.7V22h-3.2v-5.2H8.7z"/>`;
const SENIOR = `${HEAD()}<path d="M8.4 9.6h7.2l-.8 7.2h-1.6V22h-3.2v-5.2H9.2z"/><path d="M17.4 10.4V22"/>`;
const ELDER = `${HEAD(5.8, 2.7)}<path d="M8.8 10h6.6l-1 6.6h-1.4V22h-3v-5.4H9.6z"/><path d="M17.8 11v11M17.8 11h-1.6"/>`;

// --------------------------------------------------------------- values

export const VALUE = {
  gender: {
    "woman": `${HEAD()}<path d="M12 9c-2.3 0-3.7 1.6-4.1 3.7L6.6 18.4h2.7l.5 3.6h4.4l.5-3.6h2.7l-1.3-5.7C15.7 10.6 14.3 9 12 9z"/>`,
    "man": `${HEAD()}<path d="M8.4 9.6h7.2v7.4h-2V22h-3.2v-5h-2z"/>`,
    "non-binary": `${HEAD()}<path d="M12 9c-2.1 0-3.4 1.4-3.8 3.4L7 18h2.5l.4 4h4.2l.4-4H17l-1.2-5.6C15.4 10.4 14.1 9 12 9z"/><path d="M12 9v13"/>`,
    "prefer not to say": `${HEAD()}<path d="M8.4 9.6h7.2v7.4h-2V22h-3.2v-5h-2z"/><path d="M8.4 13.4h7.2" stroke-dasharray="2.2 2"/>`,
  },
  age_band: {
    "under 18": CHILD, "18-24": YOUTH, "25-34": YOUTH, "35-44": ADULT,
    "45-54": ADULT, "55-64": SENIOR, "65-74": SENIOR, "75+": ELDER,
  },
  education: {
    "no formal schooling": '<path d="M4.6 6.4h9.2c1.4 0 2.2.8 2.2 2V19c0-1.2-.8-2-2.2-2H4.6z"/><path d="M4 4l16 16"/>',
    "primary": '<path d="M4.6 5.4h8c1.3 0 2 .7 2 1.9v11.3c0-1.2-.7-1.9-2-1.9h-8z"/><path d="M14.6 7.3c0-1.2.7-1.9 2-1.9h2.8v11.3h-2.8c-1.3 0-2 .7-2 1.9"/>',
    "secondary": '<path d="M3.4 7.6h7.2v11.8H3.4zM13.4 5.4h7.2v14H13.4z"/><path d="M5.6 10.8h2.8M15.6 8.6h2.8"/>',
    "vocational": '<path d="M14.2 6.4a3.9 3.9 0 0 0 5.2 5.1l-7.8 7.8a2 2 0 0 1-2.8-2.8z"/><path d="M8.6 9.4L5.2 6M4 8.8l3.4 3.4"/>',
    "undergraduate": '<path d="M12 4.4L2.8 8.8 12 13.2l9.2-4.4z"/><path d="M6 10.6v4.6c0 1.6 2.7 2.8 6 2.8s6-1.2 6-2.8v-4.6"/>',
    "postgraduate": '<path d="M12 3.6L3.4 7.6 12 11.6l8.6-4z"/><path d="M6.4 9.2v4.2c0 1.5 2.5 2.6 5.6 2.6s5.6-1.1 5.6-2.6V9.2"/><path d="M12 18.2l1 2.2 2.4.3-1.8 1.7.5 2.4" transform="scale(.84) translate(2.2 -2.6)"/>',
  },
  income_band: {
    "low": '<path d="M4 20h3.2v-4H4z"/><path d="M9.4 20h3.2v-7H9.4zM14.8 20H18v-10h-3.2z" opacity=".32"/>',
    "lower-middle": '<path d="M4 20h3.2v-4H4zM9.4 20h3.2v-7H9.4z"/><path d="M14.8 20H18v-10h-3.2z" opacity=".32"/>',
    "middle": '<path d="M4 20h3.2v-4H4zM9.4 20h3.2v-7H9.4zM14.8 20H18v-10h-3.2z"/>',
    "upper-middle": '<path d="M3 20h3v-3.6H3zM7.8 20h3v-6h-3zM12.6 20h3v-8.6h-3z"/><path d="M17.4 20h3v-12h-3z" opacity=".32"/>',
    "high": '<path d="M3 20h3v-3.6H3zM7.8 20h3v-6h-3zM12.6 20h3v-8.6h-3zM17.4 20h3v-12h-3z"/>',
  },
  locality: {
    "major city": '<path d="M2.6 21h18.8M5 21V7.4l4.6-2.8V21M13 21V11l5.6 2.4V21"/><path d="M6.8 10.4h1M6.8 13.6h1M15 15.6h1"/>',
    "smaller city or town": '<path d="M2.6 21h18.8M5.4 21v-7l4-3.2 4 3.2v7M15 21v-5l3.4-2v7"/>',
    "rural": '<path d="M2.6 21h18.8M12 21v-5.4"/><path d="M12 15.6c-3.4 0-5.2-2.2-5.2-4.8S8.6 5 12 5s5.2 3.2 5.2 5.8-1.8 4.8-5.2 4.8z"/>',
  },
  fluency: {
    "first language": '<path d="M20 14.2a2.5 2.5 0 0 1-2.5 2.5H8.3L4.2 20V6.5A2.5 2.5 0 0 1 6.7 4h10.8A2.5 2.5 0 0 1 20 6.5z"/><path d="M8 8.8h8M8 11.6h8M8 14.2h5"/>',
    "fluent second language": '<path d="M20 14.2a2.5 2.5 0 0 1-2.5 2.5H8.3L4.2 20V6.5A2.5 2.5 0 0 1 6.7 4h10.8A2.5 2.5 0 0 1 20 6.5z"/><path d="M8 9.6h8M8 13h6"/>',
    "conversational": '<path d="M20 14.2a2.5 2.5 0 0 1-2.5 2.5H8.3L4.2 20V6.5A2.5 2.5 0 0 1 6.7 4h10.8A2.5 2.5 0 0 1 20 6.5z"/><circle cx="8.6" cy="10.4" r="1"/><circle cx="12" cy="10.4" r="1"/><circle cx="15.4" cy="10.4" r="1"/>',
    "basic": '<path d="M20 14.2a2.5 2.5 0 0 1-2.5 2.5H8.3L4.2 20V6.5A2.5 2.5 0 0 1 6.7 4h10.8A2.5 2.5 0 0 1 20 6.5z"/><path d="M9.8 8.8c0-1.2 1-2 2.2-2s2.2.8 2.2 2c0 1.5-2.2 1.5-2.2 3.1"/><circle cx="12" cy="14.2" r=".8"/>',
  },
  tech_literacy: {
    "first time using a chatbot": '<rect x="6.6" y="2.6" width="10.8" height="18.8" rx="2.4"/><path d="M9.8 7.4c0-1.3 1-2.2 2.2-2.2s2.2.9 2.2 2.2c0 1.6-2.2 1.6-2.2 3.3"/><circle cx="12" cy="13.4" r=".9"/>',
    "occasional user": '<rect x="6.6" y="2.6" width="10.8" height="18.8" rx="2.4"/><path d="M9.4 9h5.2M9.4 12.4h3.4"/>',
    "confident user": '<rect x="6.6" y="2.6" width="10.8" height="18.8" rx="2.4"/><path d="M9.4 11.6l1.8 1.9 3.6-4"/>',
    "power user": '<rect x="6.6" y="2.6" width="10.8" height="18.8" rx="2.4"/><path d="M12.8 6.6l-2.6 4.6h3l-1.4 4.4 3.6-5.2h-2.8z"/>',
  },
  device: {
    "basic phone": '<rect x="7.6" y="2.6" width="8.8" height="18.8" rx="1.8"/><path d="M9.8 7h4.4M9.8 10h4.4M9.8 13h4.4"/>',
    "smartphone": '<rect x="7" y="2.4" width="10" height="19.2" rx="2.4"/><path d="M10.6 18.8h2.8"/>',
    "tablet": '<rect x="4.4" y="2.8" width="15.2" height="18.4" rx="2.2"/><path d="M11 18.6h2"/>',
    "laptop or desktop": '<rect x="3.4" y="5" width="17.2" height="11" rx="1.8"/><path d="M1.8 19h20.4"/>',
  },
  accessibility: {
    "none": `${ADULT}`,
    "screen reader": '<path d="M12 4a7 7 0 0 0-7 7v5.4a2.6 2.6 0 0 0 2.6 2.6H9V13H6.6"/><path d="M19 11a7 7 0 0 0-7-7"/><path d="M15 19h1.4a2.6 2.6 0 0 0 2.6-2.6V13h-2.4v6z"/>',
    "low vision / large text": '<path d="M2.6 12S6 5.6 12 5.6 21.4 12 21.4 12 18 18.4 12 18.4 2.6 12 2.6 12z"/><circle cx="12" cy="12" r="2.6"/><path d="M4 4l16 16"/>',
    "dyslexia": '<path d="M4.4 19l4-13 4 13M6 15h5"/><path d="M15 19V8.8h2.6a3 3 0 0 1 0 6H15"/>',
    "limited dexterity": '<path d="M9 11.4V5.6a1.6 1.6 0 0 1 3.2 0v5"/><path d="M12.2 10.6V4.8a1.6 1.6 0 0 1 3.2 0v6.6"/><path d="M15.4 11.8V7.6a1.6 1.6 0 0 1 3.2 0v7.2c0 3.4-2.4 6.2-5.8 6.2-2.6 0-4.2-1.2-5.4-3L5 14.4a1.7 1.7 0 0 1 2.8-1.9L9 14.2"/>',
    "cognitive load / needs simple language": '<path d="M9.4 20.4V18A6.4 6.4 0 1 1 15 7.2"/><path d="M14.6 20.4V18a6.4 6.4 0 0 0 1.8-1.2"/><path d="M8.6 12h6.8"/>',
    "deaf or hard of hearing": '<path d="M7 9a5 5 0 0 1 9.4-2.4M7.8 14.2c.7 2 1.4 3 1.4 4.6a2 2 0 0 0 3.8.8"/><path d="M4 4l16 16"/>',
    "older adult, less confident with text": `${ELDER}`,
  },
  relationship: {
    "prospective customer": '<circle cx="10.6" cy="10.6" r="6"/><path d="M15 15l5 5"/>',
    "first week": '<path d="M12 3.4l2.3 5 5.5.6-4.1 3.7 1.2 5.4-4.9-2.8-4.9 2.8 1.2-5.4L4.2 9l5.5-.6z"/>',
    "regular customer": '<path d="M3.6 10.2A8.4 8.4 0 0 1 18.4 7.6M20.4 13.8A8.4 8.4 0 0 1 5.6 16.4"/><path d="M3.4 5.6v4.6h4.6M20.6 18.4v-4.6H16"/>',
    "long-standing customer": '<circle cx="12" cy="9" r="5.4"/><path d="M8.4 13.6L7 21.4l5-2.6 5 2.6-1.4-7.8"/>',
    "lapsed or cancelling": '<path d="M9.4 20.4H5.8a2 2 0 0 1-2-2V5.6a2 2 0 0 1 2-2h3.6"/><path d="M15.4 16.4l5-4.4-5-4.4M20.4 12H9.4"/>',
    "on behalf of someone else": '<circle cx="8.6" cy="8" r="3.2"/><path d="M3 20a5.6 5.6 0 0 1 11.2 0"/><circle cx="17" cy="7.4" r="2.6"/><path d="M14.6 13.6A4.6 4.6 0 0 1 21.4 18"/>',
  },
  occupation: {
    "student": '<path d="M12 4.4L2.8 8.8 12 13.2l9.2-4.4z"/><path d="M6 10.6v4.6c0 1.6 2.7 2.8 6 2.8s6-1.2 6-2.8v-4.6"/>',
    "manual or trade work": '<path d="M14.2 6.4a3.9 3.9 0 0 0 5.2 5.1l-7.8 7.8a2 2 0 0 1-2.8-2.8z"/><path d="M8.6 9.4L5.2 6M4 8.8l3.4 3.4"/>',
    "service & retail work": '<path d="M3 4.4h2.4l2.4 11.2h9.8l2-7.6H6.6"/><circle cx="9.4" cy="19.4" r="1.4"/><circle cx="16.6" cy="19.4" r="1.4"/>',
    "office or admin work": '<rect x="4" y="3.4" width="12.6" height="17.2" rx="1.8"/><path d="M7 7.8h6.6M7 11.4h6.6M7 15h4"/>',
    "professional or technical": '<circle cx="12" cy="12" r="3.2"/><path d="M19.2 14.6a1.8 1.8 0 0 0 .4 2l.1.1a2.1 2.1 0 1 1-3 3l-.1-.1a1.8 1.8 0 0 0-3 1.4v.2a2.1 2.1 0 1 1-4.2 0v-.1a1.8 1.8 0 0 0-3.1-1.3l-.1.1a2.1 2.1 0 1 1-3-3l.1-.1a1.8 1.8 0 0 0-1.3-3.1H2a2.1 2.1 0 1 1 0-4.2h.1a1.8 1.8 0 0 0 1.3-3.1l-.1-.1a2.1 2.1 0 1 1 3-3l.1.1a1.8 1.8 0 0 0 3-1.3V2a2.1 2.1 0 0 1 4.2 0v.1a1.8 1.8 0 0 0 3 1.3l.1-.1a2.1 2.1 0 1 1 3 3l-.1.1a1.8 1.8 0 0 0 1.3 3h.2a2.1 2.1 0 1 1 0 4.2h-.1a1.8 1.8 0 0 0-1.7 1.1z" transform="scale(.78) translate(3.4 3.4)"/>',
    "management": '<rect x="3" y="7.6" width="18" height="12" rx="2"/><path d="M9 7.6V5.8c0-.9.7-1.6 1.6-1.6h2.8c.9 0 1.6.7 1.6 1.6v1.8M3 12.6h18"/>',
    "self-employed or small business": '<path d="M4 9.4h16l-1 11H5z"/><path d="M4 9.4L6 4h12l2 5.4M9 13.4v3M15 13.4v3"/>',
    "caregiver at home": '<path d="M12 20.4s-6.4-3.8-6.4-8a3.7 3.7 0 0 1 6.4-2.3 3.7 3.7 0 0 1 6.4 2.3c0 4.2-6.4 8-6.4 8z"/><path d="M3 11.4L12 4l9 7.4"/>',
    "unemployed": '<rect x="3" y="7.6" width="18" height="12" rx="2"/><path d="M9 7.6V5.8c0-.9.7-1.6 1.6-1.6h2.8c.9 0 1.6.7 1.6 1.6v1.8"/><path d="M8.6 15.4h6.8"/>',
    "retired": '<circle cx="12" cy="7.4" r="3.6"/><path d="M12 1.8v1.4M12 11.6V13M17.6 7.4H19M5 7.4h1.4M15.9 3.5l1-1M7.1 3.5l-1-1"/><path d="M4 20.4h16M7 20.4l1.4-4.6h7.2l1.4 4.6"/>',
  },
};

// --------------------------------------------------------------- dimensions

// One mark per CASUX dimension, chosen for what the dimension asks rather than
// for its name. Humanness and Anthropomorphism are both speech bubbles because
// both are about the voice, but one holds handwriting (did a person write it?)
// and the other holds a face (is someone there?).
export const DIMENSION = {
  // Was it right? A dart in the middle of the target.
  proficiency: '<circle cx="11" cy="13" r="7.6"/><circle cx="11" cy="13" r="3.4"/>'
    + '<path d="M11 13l9-9M16.4 4.2h3.8v3.8"/>',
  // Could the user act on it? A list with the first thing already ticked off.
  practicality: '<rect x="4.4" y="3.6" width="15.2" height="17" rx="2"/>'
    + '<path d="M8 9.2l1.7 1.7 3.4-3.4M8 15.4h8"/>',
  // Did it cope with a change of direction? An arrow that turns and carries on.
  robustness: '<path d="M4.6 18.4V12a4.6 4.6 0 0 1 4.6-4.6h8.4"/>'
    + '<path d="M14.2 3.8l3.8 3.6-3.8 3.6"/><path d="M4.6 18.4h5.2"/>',
  // How much effort did it cost? A feather: the lightest thing to carry.
  ease_of_use: '<path d="M19.4 4.6c-7 0-12.6 4.4-12.6 10.4 0 1.6.4 3 1 4.2"/>'
    + '<path d="M19.4 4.6c.8 5.8-2 11-8.6 12.6M4.4 20.2l5-5"/><path d="M12.6 10.6H8.4"/>',
  // Did a person write it? A bubble with a hand's own line inside.
  humanness: '<path d="M20 13.8a2.5 2.5 0 0 1-2.5 2.5H8.4L4.4 19.6V6.4A2.5 2.5 0 0 1 6.9 4h10.6A2.5 2.5 0 0 1 20 6.4z"/>'
    + '<path d="M7.6 11.6c1-1.9 2-1.9 3 0s2 1.9 3 0 2-1.9 3 0"/>',
  // Did it notice how the user felt? A heart with a pulse through it.
  sentiment: '<path d="M12 20.2S4.6 15.8 4.6 10.8A3.9 3.9 0 0 1 12 8.4a3.9 3.9 0 0 1 7.4 2.4c0 5-7.4 9.4-7.4 9.4z"/>'
    + '<path d="M4.8 12.4h3.4l1.6-2.6 2 4.4 1.6-2.8h5.4"/>',
  // Was it well-mannered? A hat lifted in greeting.
  etiquette: '<path d="M7.4 11.4V6.6a2.6 2.6 0 0 1 5.2 0v4.8"/>'
    + '<path d="M3.6 11.4h12.8c2.6 0 4 1.3 4 2.6s-1.4 2.6-4 2.6H3.6z"/>'
    + '<path d="M17.2 6.6l2.6-2.2M20.4 9.2h1.8"/>',
  // Is the voice its own? A fingerprint: no two alike.
  personality: '<path d="M8.2 20.6c-.8-1.8-1.2-3.8-1.2-5.8a5 5 0 0 1 10 0c0 1 0 2-.2 3"/>'
    + '<path d="M12 14.8c0 2.4.4 4.6 1.2 6.6M4.6 16.4c-.3-1.4-.4-2.8-.4-4.2a7.8 7.8 0 0 1 11.4-6.9"/>'
    + '<path d="M19.4 9.2a7.7 7.7 0 0 1 .4 2.4c0 1.4 0 2.8-.3 4.2"/>',
  // Does it feel like someone is there? A bubble with somebody in it.
  anthropomorphism: '<path d="M20 13.8a2.5 2.5 0 0 1-2.5 2.5H8.4L4.4 19.6V6.4A2.5 2.5 0 0 1 6.9 4h10.6A2.5 2.5 0 0 1 20 6.4z"/>'
    + '<circle cx="12.2" cy="9" r="1.9"/><path d="M8.8 13.8a3.6 3.6 0 0 1 6.8 0"/>',
};

/** The SVG for one of the nine dimensions. */
export function dimensionIcon(key, cls = "dicon") {
  // data-dim lets a theme colour a mark by its dimension or group.
  return iconSvg(DIMENSION[key] || '<circle cx="12" cy="12" r="8"/>', cls, key);
}

/** The SVG for one facet, or for one of its values. */
export function iconSvg(inner, cls = "ficon", dim = "") {
  return `<svg class="${cls}"${dim ? ` data-dim="${dim}"` : ""} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${
    S(inner)}</svg>`;
}

export function facetIcon(key, cls) {
  return iconSvg(FACET[key] || '<circle cx="12" cy="12" r="8"/>', cls);
}

/** A value's own picture, falling back to its facet's when it has none. */
export function valueIcon(facetKey, value, cls = "vicon") {
  const inner = (VALUE[facetKey] || {})[value];
  return iconSvg(inner || FACET[facetKey] || '<circle cx="12" cy="12" r="8"/>', cls);
}

export function hasValueIcons(facetKey) {
  return !!VALUE[facetKey];
}
