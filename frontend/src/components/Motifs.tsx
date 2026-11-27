// Decorative line art inspired by Yale's Collegiate Gothic architecture (pointed arches, tracery, ivy).
// Purely decorative: hidden from screen readers.

export function ArchWindow({ className = '' }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 200 300" fill="none" aria-hidden="true">
      <path d="M10 298V120C10 55 55 12 100 2c45 10 90 53 90 118v178" stroke="currentColor" strokeWidth="1.2" />
      <path d="M24 298V124C24 68 62 30 100 18c38 12 76 50 76 106v174" stroke="currentColor" strokeWidth="0.8" opacity=".6" />
      <path d="M100 18v280M24 170h152M24 236h152" stroke="currentColor" strokeWidth="0.6" opacity=".45" />
      <path d="M62 170V124c0-22 16-40 38-50 22 10 38 28 38 50v46" stroke="currentColor" strokeWidth="0.8" opacity=".6" />
      <circle cx="100" cy="92" r="12" stroke="currentColor" strokeWidth="0.8" opacity=".7" />
      <path d="M100 80v24M88 92h24" stroke="currentColor" strokeWidth="0.6" opacity=".6" />
    </svg>
  )
}

export function ArcadeBorder({ className = '' }: { className?: string }) {
  // a row of small pointed arches, used as a divider
  const arches = Array.from({ length: 24 })
  return (
    <svg className={className} viewBox="0 0 480 24" preserveAspectRatio="none" fill="none" aria-hidden="true">
      {arches.map((_, i) => (
        <path key={i} d={`M${i * 20} 24V14c0-6 5-11 10-13 5 2 10 7 10 13v10`} stroke="currentColor" strokeWidth="0.8" />
      ))}
    </svg>
  )
}

export function Crest({ className = '' }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 64 76" fill="none" aria-hidden="true">
      <path d="M4 4h56v30c0 20-13 32-28 38C17 66 4 54 4 34V4Z" stroke="currentColor" strokeWidth="1.4" />
      <path d="M14 22c6-3 12-3 18 0 6-3 12-3 18 0v18c-6-3-12-3-18 0-6-3-12-3-18 0V22Z" stroke="currentColor" strokeWidth="1.1" />
      <path d="M32 22v18" stroke="currentColor" strokeWidth="1.1" />
    </svg>
  )
}
