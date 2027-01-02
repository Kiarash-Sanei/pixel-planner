'use client';

import { useEffect, useRef } from 'react';
import type { Face } from './assistant';

export type Mood = Face | 'asleep';

// One letter per pixel of its body. The eyes, mouth, arms and feet are drawn on top, so they can move.
const BODY = ['..b..b..', '.bbbbbb.', 'bbbbbbbb', 'bbbbbbbb', 'bbbbbbbb', 'bbbbbbbb', 'bbbbbbbb', '.bbbbbb.'];
const MOUTHS: Record<Mood, [x: number, y: number, width: number, height: number][]> = {
  calm: [[2.5, 6, 3, 0.7]],
  happy: [[2, 5.6, 0.8, 0.8], [2.8, 6.2, 2.4, 0.8], [5.2, 5.6, 0.8, 0.8]],
  proud: [[2, 5.6, 4, 0.7], [2.6, 6.3, 2.8, 0.8]],
  sad: [[2, 6.5, 0.8, 0.8], [2.8, 5.9, 2.4, 0.8], [5.2, 6.5, 0.8, 0.8]],
  surprised: [[3.2, 5.6, 1.6, 1.6]],
  sleepy: [[3, 6.2, 2, 0.6]],
  asleep: [[3.4, 6.1, 1.2, 0.9]],
};

/** The character. It breathes, blinks, looks at the pointer and shows how it feels. */
export default function Figure({ mood, walking, talking }: { mood: Mood; walking: boolean; talking: boolean }) {
  const figure = useRef<SVGSVGElement>(null);
  const pupils = useRef<SVGGElement>(null);

  useEffect(() => {
    let frame = 0;
    const look = (event: PointerEvent) => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const box = figure.current?.getBoundingClientRect();
        if (!box) return;
        const x = event.clientX - box.left - box.width / 2;
        const y = event.clientY - box.top - box.height / 2;
        const far = Math.max(60, Math.hypot(x, y));
        pupils.current?.setAttribute('transform', `translate(${(x / far * 0.5).toFixed(2)} ${(y / far * 0.5).toFixed(2)})`);
      });
    };
    window.addEventListener('pointermove', look, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', look);
    };
  }, []);

  return (
    <svg ref={figure} className={`buddy-figure is-${mood}${walking ? ' walking' : ''}${talking ? ' talking' : ''}`} viewBox="-1.5 -2 11 12" shapeRendering="crispEdges" aria-hidden="true">
      <g className="figure-feet">
        <rect className="foot" x="1" y="8" width="2" height="1" />
        <rect className="foot" x="5" y="8" width="2" height="1" />
      </g>
      <g className="figure-body">
        <rect className="arm arm-left" x="-1" y="4.5" width="1" height="2" />
        <rect className="arm arm-right" x="8" y="4.5" width="1" height="2" />
        {BODY.flatMap((row, y) => [...row].map((pixel, x) => pixel === 'b' && <rect key={`${x}-${y}`} x={x} y={y} width="1.03" height="1.03" />))}
        <g className="figure-eyes">
          <rect className="eye" x="1" y="3" width="2" height="2" />
          <rect className="eye" x="5" y="3" width="2" height="2" />
          <g ref={pupils}>
            <rect className="ink" x="1.5" y="3.5" width="1" height="1" />
            <rect className="ink" x="5.5" y="3.5" width="1" height="1" />
          </g>
        </g>
        <g className="figure-closed">
          <rect className="ink" x="1" y="4.1" width="2" height="0.5" />
          <rect className="ink" x="5" y="4.1" width="2" height="0.5" />
        </g>
        <g className="figure-mouth">{MOUTHS[mood].map(([x, y, width, height]) => <rect key={`${x}-${y}`} className="ink" x={x} y={y} width={width} height={height} />)}</g>
      </g>
      {mood === 'proud' && <g className="figure-sparks"><rect x="-1.2" y="0" width="0.8" height="0.8" /><rect x="8.4" y="-0.8" width="0.8" height="0.8" /><rect x="3.6" y="-1.8" width="0.8" height="0.8" /></g>}
      {mood === 'asleep' && <g className="figure-sleep"><path d="M7.4 -0.2h1.4L7.4 1.2h1.4" /></g>}
    </svg>
  );
}
