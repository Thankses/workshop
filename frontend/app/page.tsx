import type { CSSProperties } from "react";

const pageStyle: CSSProperties = {
  minHeight: "100dvh",
  margin: 0,
  display: "grid",
  placeItems: "center",
  background: "#fdfcfa",
};

const logoStyle: CSSProperties = {
  display: "block",
  width: 120,
  height: 120,
  objectFit: "contain",
  pointerEvents: "none",
  userSelect: "none",
};

export default function HomePage() {
  return (
    <main style={pageStyle}>
      <img src="/brand/logo.png" alt="Thankses" width={120} height={120} draggable={false} style={logoStyle} />
    </main>
  );
}
