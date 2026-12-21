import React, {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// 강조 자막 B(격한 반응) — 사용자 확정 2026-12-12. Variety.tsx VarietyB와 같은 모양, 배경 없음(투명), 길이·문구는 props.
const useFont = () => {
  const [h] = useState(() => delayRender('font'));
  useEffect(() => { new FontFace('BlackHan', `url(${staticFile('fonts/BlackHanSans-Regular.ttf')})`).load().then((f) => { document.fonts.add(f); continueRender(h); }); }, [h]);
};
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
export type EmphProps = {text: string; frames: number};
export const EmphB: React.FC<EmphProps> = ({text}) => {
  useFont(); const f = useCurrentFrame(); const {fps, durationInFrames: n} = useVideoConfig();
  const s = spring({frame: f - 2, fps, config: {damping: 12, stiffness: 260}});
  const amp = interpolate(f, [2, 22, 75], [14, 3, 2], clamp);
  const dx = Math.sin(f * 2.7) * amp, dy = Math.cos(f * 3.9) * amp * 0.7;
  const out = interpolate(f, [n - 7, n], [1, 0], clamp);
  const layers: [string, number][] = [['#ffffff', 26], ['#160000', 12]];
  return (<AbsoluteFill>
    <AbsoluteFill style={{background: `radial-gradient(ellipse at center, transparent 55%, rgba(160,0,0,${0.35 * out}) 100%)`}} />
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <div style={{opacity: out, transform: `translate(${dx}px, ${dy}px) scale(${0.6 + 0.4 * s}) rotate(-6deg) skewX(-6deg)`}}>
        <div style={{position: 'relative', fontFamily: 'BlackHan', fontSize: 150, lineHeight: 1, whiteSpace: 'nowrap'}}>
          {layers.map(([c, w], i) => (<span key={i} style={{position: i ? 'absolute' : 'relative', left: 0, top: 0, color: c, WebkitTextStroke: `${w}px ${c}`,
            filter: i === 0 ? 'drop-shadow(6px 8px 0 rgba(0,0,0,0.6))' : undefined}}>{text}</span>))}
          <span style={{position: 'absolute', left: 0, top: 0, color: '#ff2b2b'}}>{text}</span>
        </div>
      </div>
    </AbsoluteFill></AbsoluteFill>);
};
