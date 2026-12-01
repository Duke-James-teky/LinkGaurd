const PARTICLES = [
  { left: '8%', top: '22%', size: 2, delay: '0s', duration: '14s' },
  { left: '17%', top: '68%', size: 3, delay: '2.2s', duration: '18s' },
  { left: '26%', top: '38%', size: 1.5, delay: '5s', duration: '16s' },
  { left: '38%', top: '82%', size: 2, delay: '1.4s', duration: '20s' },
  { left: '48%', top: '16%', size: 2.5, delay: '3.8s', duration: '15s' },
  { left: '57%', top: '58%', size: 1.5, delay: '6.4s', duration: '19s' },
  { left: '66%', top: '30%', size: 2, delay: '0.8s', duration: '17s' },
  { left: '74%', top: '74%', size: 3, delay: '4.6s', duration: '21s' },
  { left: '83%', top: '44%', size: 1.5, delay: '2.8s', duration: '13s' },
  { left: '91%', top: '18%', size: 2, delay: '7.2s', duration: '18s' },
  { left: '12%', top: '88%', size: 1.5, delay: '5.6s', duration: '22s' },
  { left: '44%', top: '48%', size: 1, delay: '9s', duration: '24s' },
]

const NODES = [
  [12, 30],
  [30, 18],
  [46, 40],
  [64, 22],
  [82, 36],
  [70, 62],
  [34, 70],
  [18, 56],
]

export default function AmbientBackground({ dense = false }) {
  return (
    <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
      <div className="absolute inset-0 cyber-grid opacity-70" />

      <div className="absolute -left-40 top-[-12%] h-[34rem] w-[34rem] rounded-full bg-signal-blue/10 blur-[120px]" />
      <div className="absolute -right-32 top-[8%] h-[30rem] w-[30rem] rounded-full bg-accent-500/10 blur-[110px]" />
      <div className="absolute bottom-[-18%] left-1/3 h-[26rem] w-[36rem] rounded-full bg-signal-mint/[0.06] blur-[130px]" />

      {dense ? (
        <svg className="absolute right-[-6%] top-[6%] h-[38rem] w-[38rem] opacity-[0.18]" viewBox="0 0 100 100">
          {NODES.map(([x1, y1], index) =>
            NODES.slice(index + 1).map(([x2, y2]) => {
              const distance = Math.hypot(x2 - x1, y2 - y1)
              if (distance > 34) return null
              return (
                <line
                  key={`${x1}-${y1}-${x2}-${y2}`}
                  x1={x1}
                  y1={y1}
                  x2={x2}
                  y2={y2}
                  stroke="rgba(34,211,238,0.5)"
                  strokeWidth="0.18"
                />
              )
            }),
          )}
          {NODES.map(([cx, cy]) => (
            <circle key={`${cx}-${cy}`} cx={cx} cy={cy} r="0.7" fill="#67e8f9" />
          ))}
        </svg>
      ) : null}

      {PARTICLES.map((particle, index) => (
        <span
          key={index}
          className="absolute rounded-full bg-accent-300/70 animate-drift"
          style={{
            left: particle.left,
            top: particle.top,
            width: particle.size,
            height: particle.size,
            animationDelay: particle.delay,
            animationDuration: particle.duration,
            boxShadow: '0 0 10px rgba(103,232,249,0.8)',
          }}
        />
      ))}

      <div className="absolute inset-x-0 bottom-0 h-56 bg-gradient-to-t from-ink-950 via-ink-950/70 to-transparent" />
    </div>
  )
}
