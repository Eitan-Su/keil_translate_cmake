// 在同一个等距平面内绘制焊盘、引脚与 PCB 走线，四边共用一组坐标。
const sides = [0, 90, 180, 270]
const pins = Array.from({ length: 14 }, (_, i) => -58.5 + i * 9)
const tracks = [
  [127, -50, 268], [102, -28, 205], [147, -18, 232], [170, 0, 213],
  [124, 20, 180], [104, 14, 140], [152, 14, 346], [176, 0, 375],
  [111, 34, 275], [130, 36, 250], [106, 14, 180], [163, 18, 258],
  [142, 32, 230], [104, 46, 212],
]
const plane = 'matrix(.91 .45 -.91 .45 0 0)'
const body = <rect x="-71" y="-71" width="142" height="142" rx="10" />

export function Chip() {
  return (
    <svg className="chip" viewBox="0 0 550 224" fill="none" aria-hidden>
      <defs>
        <linearGradient id="chipFace" x1="0" y1="0" x2="1" y2=".95">
          <stop stopColor="#98bcff" /><stop offset=".38" stopColor="#6787ff" />
          <stop offset=".74" stopColor="#5158ed" /><stop offset="1" stopColor="#513ed9" />
        </linearGradient>
        <linearGradient id="bevel" x1="0" y1="0" x2="0" y2="1">
          <stop stopColor="#e0efff" /><stop offset="1" stopColor="#8b87ff" />
        </linearGradient>
        <linearGradient id="lower" x1="0" y1="0" x2="1" y2="0">
          <stop stopColor="#798bf9" /><stop offset=".48" stopColor="#424de9" />
          <stop offset=".515" stopColor="#3025bd" /><stop offset="1" stopColor="#555af0" />
        </linearGradient>
        <linearGradient id="pad">
          <stop stopColor="#e8eeff" /><stop offset=".43" stopColor="#fcfeff" />
          <stop offset=".5" stopColor="#c9d9ff" /><stop offset="1" stopColor="#879dff" />
        </linearGradient>
        <linearGradient id="light" x1="0" y1="0" x2="1" y2=".6">
          <stop stopColor="#fff" stopOpacity=".48" /><stop offset="1" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
        <filter id="shadow" x="-55%" y="-65%" width="220%" height="250%">
          <feGaussianBlur stdDeviation="12"/>
        </filter>
      </defs>
      <g transform="translate(290 87)">
        <g transform="translate(0 35)">
          <g transform={plane}>
            {sides.map((side, n) => (
              <g key={side} transform={'rotate(' + side + ')'}>
                {pins.map((y, i) => {
                  const [x, offset, end] = tracks[(i + n * 2) % tracks.length]
                  const highlighted = (i + n) % 5 === 2
                  const turn = Math.abs(offset)
                  return (
                    <g key={y} stroke={highlighted ? '#7490ff' : '#a6baff'} strokeWidth={highlighted ? 1.6 : 1}
                      opacity={highlighted ? '.85' : '.6'}>
                      <path d={['M 85', y, 'H', x, 'l', turn, offset, 'H', end].join(' ')} />
                      <circle cx={end} cy={y + offset} r="3.2" fill={highlighted ? '#637dff' : '#d2ddff'} />
                      {i % 4 === 0 && <circle cx={x} cy={y} r="3.4" strokeWidth="1.5" fill="#e6ecff"/>}
                    </g>
                  )
                })}
              </g>
            ))}
            <rect x="-88" y="-88" width="176" height="176" rx="12" fill="#3842ed" opacity=".29" filter="url(#shadow)" />
            <rect x="-81" y="-81" width="162" height="162" rx="12" fill="#7886fb" opacity=".24" stroke="#6f82ee"/>
          </g>
        </g>
        {sides.map((side, n) => (
          <g key={side} transform={'translate(0 30) ' + plane + ' rotate(' + side + ')'}>
            {pins.map(y => (
              <g key={y} transform={'translate(0 ' + y + ')'}>
                <path d="M65 -3.1H92Q95 -3.1 95 0T92 3.1H65Z" fill="#646ee0" opacity=".7"/>
                <rect x="69" y="-3.6" width="24" height="5.4" rx="1.7" fill="url(#pad)" />
                <rect x="68" y="-4" width="14" height="6.4" rx="1.6" fill={n < 2 ? '#8097ff' : '#d0ddff'} />
              </g>
            ))}
          </g>
        ))}
        <path d="M-125 0L0 -56 125 0V20Q125 24 120 27L7 84Q0 88 -7 84L-120 27Q-125 24 -125 20Z" fill="url(#lower)"/>
        <path d="M-126 15L-8 73Q0 77 8 73L126 15" stroke="#c2d9ff" strokeOpacity=".85" strokeWidth="2"/>
        <path d="M-126 19L-8 77Q0 81 8 77L126 19" stroke="#3442ba" strokeOpacity=".56" strokeWidth="2"/>
        <g transform={plane}>
          <g fill="url(#chipFace)" stroke="url(#bevel)" strokeWidth="2">{body}</g>
          <rect x="-65" y="-65" width="130" height="130" rx="7" stroke="#d9e4ff" strokeOpacity=".45" />
          <path d="M-61 -64H60Q64 -64 64 -59V-49L-65 42V-59Q-65 -64 -61 -64Z" fill="url(#light)" opacity=".5"/>
          <circle cx="-54" cy="54" r="4" fill="#acbcff" />
          <g transform="translate(-50 -52) scale(1.55)" fill="#fff">
            <path d="M16 16Q16 14 18 14H24V50H18Q16 50 16 48Z"/>
            <path d="M27 28 40 14H50L34 32Z" fill="#c8eaff"/>
            <path d="M27 28 34 31 51 50H40L27 36Z"/>
            <circle cx="48" cy="30" r="3.5" fill="#94f2ff" />
          </g>
          <path d="M29 50h28m-28 5h16m3 0h9" stroke="#cedbff" strokeWidth="2.4" strokeLinecap="round" opacity=".6" />
        </g>
      </g>
    </svg>
  )
}
