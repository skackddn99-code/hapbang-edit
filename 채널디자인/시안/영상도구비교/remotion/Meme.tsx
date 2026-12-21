import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Img, continueRender, delayRender, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {parseSrt, Caption} from '@remotion/captions';
// SRT 한 줄 → 띄어쓰기 단위 단어로 나눠 시간을 고르게 배분, 단어마다 톡 튀어나옴(밈 강조 자막)
export const Meme: React.FC = () => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const [caps, setCaps] = useState<Caption[] | null>(null);
  const [h] = useState(() => delayRender('srt'));
  useEffect(() => { fetch(staticFile('meme.srt')).then((r) => r.text()).then((t) => { setCaps(parseSrt({input: t}).captions); continueRender(h); }); }, [h]);
  const ms = (f / fps) * 1000;
  const cur = caps?.find((c) => ms >= c.startMs && ms < c.endMs);
  const words = cur ? cur.text.trim().split(/\s+/) : [];
  const per = cur ? (cur.endMs - cur.startMs) * 0.6 / words.length : 0;
  return (
    <AbsoluteFill style={{fontFamily: '"Malgun Gothic", sans-serif'}}>
      <Img src={staticFile('bg.jpg')} style={{width: 1920, height: 1080, objectFit: 'cover'}} />
      <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 150}}>
        <div style={{display: 'flex', gap: 40}}>
          {cur && words.map((w, i) => {
            const st = cur.startMs + i * per;
            if (ms < st) return null;
            const s = spring({frame: Math.round(((ms - st) / 1000) * fps), fps, config: {damping: 9, stiffness: 180}});
            return <span key={i} style={{fontSize: 96, fontWeight: 900, color: i === words.length - 1 ? '#ffe14d' : '#fff',
              WebkitTextStroke: '6px #000', paintOrder: 'stroke fill', textShadow: '0 6px 0 #000, 0 0 12px rgba(0,0,0,0.8)', display: 'inline-block',
              transform: `scale(${0.4 + 0.6 * s}) rotate(${(1 - s) * (i % 2 ? 8 : -8)}deg)`}}>{w}</span>;
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
