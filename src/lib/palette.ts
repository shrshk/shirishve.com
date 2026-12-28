// Source of truth for colour. src/styles/site.css mirrors these values.
// Run `npm run check:contrast` after any change here.

export const colors = { bg: '#161514', ink: '#EFECE7', soft: '#A39E96', accent: '#E8833A' } as const;

const AA = 4.5;

const pairs = [
  { role: 'Text', fg: colors.ink, bg: colors.bg },
  { role: 'Soft text', fg: colors.soft, bg: colors.bg },
  { role: 'Accent', fg: colors.accent, bg: colors.bg },
];

function luminance(hex: string): number {
  const n = parseInt(hex.slice(1), 16);
  const [r, g, b] = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}

export function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

export function contrastReport() {
  return pairs.map((p) => {
    const ratio = contrast(p.fg, p.bg);
    return { ...p, ratio, need: AA, pass: ratio >= AA };
  });
}
