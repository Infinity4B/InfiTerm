// ZLE counts code points; the textarea uses UTF-16 indices. Even isolated
// surrogate halves count as one in both systems. Only pairs need conversion.
const surrogatePair = /[\uD800-\uDBFF][\uDC00-\uDFFF]/;
export const cpLength = (s) => surrogatePair.test(s) ? [...s].length : s.length;
export const cpToIndex = (s, cp) => surrogatePair.test(s) ? [...s].slice(0, cp).join('').length : s.slice(0, cp).length;
