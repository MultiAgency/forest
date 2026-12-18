export const $ = id => document.getElementById(id);
export const wait = ms => new Promise(r => setTimeout(r, ms));
export const motionPreference=matchMedia("(prefers-reduced-motion: reduce)");
