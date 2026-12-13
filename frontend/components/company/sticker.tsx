import { useId } from "react";

const TROPHY = {
  gold: ["#FFD84D", "#F5B301", "#B77900"],
  sapphire: ["#9CC0FF", "#2F6BFF", "#1A3FA8"],
  ruby: ["#FF8A8E", "#D9141A", "#8E0A12"],
  diamond: ["#E9FBFF", "#7C5CFF", "#3FD0F0"],
} as const;

function artwork(kind: string, variant: string, id: string): string {
  const outline =
    'fill="#fff" stroke="#fff" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"';
  if (kind === "coffee") {
    return (
      `<g ${outline}><path d="M22 40h48v22a22 22 0 0 1-22 22h-4a22 22 0 0 1-22-22z"/><path d="M70 46h5a9 9 0 0 1 0 18h-6" fill="none"/><ellipse cx="46" cy="88" rx="30" ry="5"/><path d="M36 30q-4-6 0-12M48 30q-4-6 0-12M60 30q-4-6 0-12" fill="none"/></g>` +
      '<ellipse cx="46" cy="88" rx="30" ry="5" fill="#F4E6D3"/><path d="M70 46h5a9 9 0 0 1 0 18h-6" fill="none" stroke="#D9141A" stroke-width="6" stroke-linecap="round"/>' +
      '<path d="M22 40h48v22a22 22 0 0 1-22 22h-4a22 22 0 0 1-22-22z" fill="#D9141A"/><ellipse cx="46" cy="40" rx="24" ry="5" fill="#5B3A29"/>' +
      '<path d="M46 74c-9-6-12-11-12-15a6 6 0 0 1 12-2a6 6 0 0 1 12 2c0 4-3 9-12 15z" fill="#FFE3E0"/>' +
      '<path d="M36 30q-4-6 0-12M48 30q-4-6 0-12M60 30q-4-6 0-12" fill="none" stroke="#C9B8A6" stroke-width="3" stroke-linecap="round"/>'
    );
  }
  if (kind === "pizza") {
    return (
      `<g ${outline}><path d="M50 92L12 30Q50 10 88 30z"/></g>` +
      '<path d="M50 92L12 30Q50 10 88 30z" fill="#FFC93C"/><path d="M12 30Q50 10 88 30" fill="none" stroke="#E39A3B" stroke-width="11" stroke-linecap="round"/>' +
      '<circle cx="38" cy="44" r="6.500" fill="#D9141A"/><circle cx="61" cy="46" r="6.500" fill="#D9141A"/><circle cx="50" cy="67" r="5.500" fill="#D9141A"/>' +
      '<circle cx="50" cy="35" r="3" fill="#0B6B4E"/><circle cx="30" cy="34" r="2.500" fill="#0B6B4E"/><circle cx="70" cy="36" r="2.500" fill="#0B6B4E"/>'
    );
  }
  if (kind === "trophy") {
    const colors = TROPHY[variant as keyof typeof TROPHY] ?? TROPHY.gold;
    return (
      `<defs><linearGradient id="${id}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${colors[0]}"/><stop offset=".55" stop-color="${colors[1]}"/><stop offset="1" stop-color="${colors[2]}"/></linearGradient></defs>` +
      `<g ${outline}><path d="M30 16h40v24a20 20 0 0 1-40 0z"/><path d="M30 22H18a12 12 0 0 0 12 20M70 22h12a12 12 0 0 1-12 20" fill="none"/><rect x="43" y="58" width="14" height="14"/><rect x="28" y="72" width="44" height="12" rx="3"/></g>` +
      `<path d="M30 22H18a12 12 0 0 0 12 20M70 22h12a12 12 0 0 1-12 20" fill="none" stroke="url(#${id})" stroke-width="6" stroke-linecap="round"/>` +
      `<path d="M30 16h40v24a20 20 0 0 1-40 0z" fill="url(#${id})"/><rect x="43" y="58" width="14" height="14" fill="${colors[1]}"/><rect x="28" y="72" width="44" height="12" rx="3" fill="${colors[2]}"/>` +
      '<path d="M50 24l3.600 7.400 8 1.100-5.800 5.600 1.400 8L50 42.200l-7.200 3.900 1.400-8-5.800-5.600 8-1.100z" fill="#fff" fill-opacity=".85"/>' +
      '<path d="M36 22v14" stroke="#fff" stroke-opacity=".55" stroke-width="3" stroke-linecap="round"/>' +
      (variant === "diamond"
        ? `<path d="M86 12v10M81 17h10M14 56v8M10 60h8" stroke="${colors[2]}" stroke-width="3" stroke-linecap="round"/>`
        : "")
    );
  }
  return (
    `<g ${outline}><rect x="20" y="44" width="60" height="42" rx="6"/><rect x="15" y="32" width="70" height="16" rx="5"/></g>` +
    '<rect x="20" y="44" width="60" height="42" rx="6" fill="#0066D6"/><rect x="15" y="32" width="70" height="16" rx="5" fill="#3B8EEA"/><rect x="45" y="32" width="10" height="54" fill="#FFC93C"/>' +
    '<path d="M50 32c-6-14-22-12-18-4s14 6 18 4zM50 32c6-14 22-12 18-4s-14 6-18 4z" fill="#D9141A"/>'
  );
}

export function Sticker({ kind, variant = "" }: { kind: string; variant?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <i
      className="stk"
      data-stk={variant ? `${kind}-${variant}` : kind}
      dangerouslySetInnerHTML={{
        __html: `<svg viewBox="0 0 100 100" aria-hidden="true">${artwork(kind, variant, id)}</svg>`,
      }}
    />
  );
}
