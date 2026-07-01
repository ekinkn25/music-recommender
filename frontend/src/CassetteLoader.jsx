// src/CassetteLoader.jsx — Retro kaset.
// props: spinning (donsun mu?), size (genislik px)
export default function CassetteLoader({ spinning = false, size = 240 }) {
  const reelClass = spinning ? "reel spinning" : "reel";
  return (
    <svg width={size} viewBox="0 0 680 360" role="img" aria-label="kaset">
      <rect x="150" y="48" width="380" height="244" rx="22" fill="#E6D6B0" stroke="#7a5c33" strokeWidth="3"/>
      <rect x="160" y="58" width="360" height="224" rx="16" fill="none" stroke="#cdb98a" strokeWidth="1.5"/>

      <circle cx="174" cy="72" r="4" fill="#7a5c33"/>
      <circle cx="506" cy="72" r="4" fill="#7a5c33"/>
      <circle cx="174" cy="268" r="4" fill="#7a5c33"/>
      <circle cx="506" cy="268" r="4" fill="#7a5c33"/>

      <rect x="184" y="68" width="312" height="48" rx="6" fill="#F4EEDB" stroke="#b89b63" strokeWidth="1.5"/>
      <rect x="192" y="74" width="296" height="8" rx="2" fill="#C0432B"/>
      <rect x="266" y="74" width="74" height="8" fill="#E0852F"/>
      <rect x="340" y="74" width="74" height="8" fill="#E0B23B"/>
      <rect x="414" y="74" width="74" height="8" rx="2" fill="#2E8B82"/>
      <line x1="200" y1="96" x2="430" y2="96" stroke="#8a6d3b" strokeWidth="2.5"/>
      <line x1="200" y1="106" x2="372" y2="106" stroke="#a88c52" strokeWidth="2"/>

      <rect x="192" y="132" width="296" height="118" rx="10" fill="#241f18" stroke="#4a3a22" strokeWidth="1.5"/>
      <line x1="262" y1="210" x2="418" y2="210" stroke="#6b573a" strokeWidth="3"/>

      <g className={reelClass}>
        <circle cx="262" cy="188" r="50" fill="#C9A86A" stroke="#8a6d3b" strokeWidth="2"/>
        <circle cx="262" cy="188" r="43" fill="none" stroke="#b08f50" strokeWidth="3"/>
        <circle cx="262" cy="188" r="36" fill="none" stroke="#bd9a58" strokeWidth="2"/>
        <circle cx="262" cy="188" r="22" fill="#3a2c18"/>
        <line x1="240" y1="188" x2="284" y2="188" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <line x1="262" y1="166" x2="262" y2="210" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <line x1="246" y1="172" x2="278" y2="204" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <line x1="246" y1="204" x2="278" y2="172" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <circle cx="262" cy="188" r="7" fill="#C0432B"/>
      </g>

      <g className={reelClass}>
        <circle cx="418" cy="188" r="50" fill="#C9A86A" stroke="#8a6d3b" strokeWidth="2"/>
        <circle cx="418" cy="188" r="43" fill="none" stroke="#b08f50" strokeWidth="3"/>
        <circle cx="418" cy="188" r="36" fill="none" stroke="#bd9a58" strokeWidth="2"/>
        <circle cx="418" cy="188" r="22" fill="#3a2c18"/>
        <line x1="396" y1="188" x2="440" y2="188" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <line x1="418" y1="166" x2="418" y2="210" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <line x1="402" y1="172" x2="434" y2="204" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <line x1="402" y1="204" x2="434" y2="172" stroke="#E6D6B0" strokeWidth="4" strokeLinecap="round"/>
        <circle cx="418" cy="188" r="7" fill="#C0432B"/>
      </g>

      <circle cx="200" cy="268" r="11" fill="#F4EEDB" stroke="#8a6d3b" strokeWidth="1.5"/>
      <text x="200" y="272" textAnchor="middle" fontSize="13" fill="#7a5c33">A</text>
      <rect x="300" y="262" width="80" height="16" rx="3" fill="#1a1610"/>
    </svg>
  );
}