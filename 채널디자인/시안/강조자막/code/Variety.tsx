import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Img, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

// 예능 강조 자막 시안 A~D. 글꼴: 구글 폰트 공식 저장소 OFL 1.1 (배민 주아=Jua, 배민 도현=Do Hyeon, 블랙한산스)
const FONTS: Record<string, string> = {Jua: 'fonts/Jua-Regular.ttf', DoHyeon: 'fonts/DoHyeon-Regular.ttf', BlackHan: 'fonts/BlackHanSans-Regular.ttf'};
const useFonts = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(Object.entries(FONTS).map(([n, p]) => new FontFace(n, `url(${staticFile(p)})`).load().then((f) => document.fonts.add(f))))
      .then(() => continueRender(h));
  }, [h]);
};
const TEXT = '이혼하고 싶어!';
const Bg: React.FC = () => <Img src={staticFile('bg30.jpg')} style={{position: 'absolute', width: 1920, height: 1080, objectFit: 'cover'}} />;
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};

// 겹 테두리 글자: 뒤에서부터 굵은 바깥 테두리 → 안쪽 테두리 → 채움
const Layered: React.FC<{size: number; font: string; fill: string; layers: [string, number][]; shadow?: string}> = ({size, font, fill, layers, shadow}) => (
  <div style={{position: 'relative', fontFamily: font, fontSize: size, lineHeight: 1, whiteSpace: 'nowrap'}}>
    {layers.map(([c, w], i) => (
      <span key={i} style={{position: i ? 'absolute' : 'relative', left: 0, top: 0, color: c, WebkitTextStroke: `${w}px ${c}`, filter: i === 0 && shadow ? shadow : undefined}}>{TEXT}</span>
    ))}
    <span style={{position: 'absolute', left: 0, top: 0, color: fill}}>{TEXT}</span>
  </div>
);

export const VarietyA: React.FC = () => {   // 예능 팝: 둥근 글꼴, 흰·검 2겹 테두리 + 그림자, 뿅 + 바운스
  useFonts(); const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const s = spring({frame: f - 3, fps, config: {damping: 7, stiffness: 200, mass: 0.7}});
  const out = interpolate(f, [66, 75], [1, 0], clamp);
  return (<AbsoluteFill><Bg />
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 170}}>
      <div style={{transform: `scale(${s * out}) rotate(${(1 - s) * -10}deg)`, transformOrigin: '50% 80%'}}>
        <Layered size={150} font="Jua" fill="#ffffff" layers={[['#ffffff', 40], ['#1a1a1a', 22]]} shadow="drop-shadow(0 10px 0 rgba(0,0,0,0.55))" />
      </div>
    </AbsoluteFill></AbsoluteFill>);
};

export const VarietyB: React.FC = () => {   // 격한 반응: 빨간 굵은 글꼴, 흔들림 + 기울기 (과하지 않게, 앞 0.7초만 세게)
  useFonts(); const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const s = spring({frame: f - 2, fps, config: {damping: 12, stiffness: 260}});
  const amp = interpolate(f, [2, 22, 75], [14, 3, 2], clamp);
  const dx = Math.sin(f * 2.7) * amp, dy = Math.cos(f * 3.9) * amp * 0.7;
  const out = interpolate(f, [68, 75], [1, 0], clamp);
  return (<AbsoluteFill><div style={{position: 'absolute', inset: 0, transform: `translate(${dx * 0.5}px, ${dy * 0.5}px) scale(1.02)`}}><Bg /></div>
    <AbsoluteFill style={{background: `radial-gradient(ellipse at center, transparent 55%, rgba(160,0,0,${0.35 * out}) 100%)`}} />
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <div style={{opacity: out, transform: `translate(${dx}px, ${dy}px) scale(${0.6 + 0.4 * s}) rotate(-6deg) skewX(-6deg)`}}>
        <Layered size={150} font="BlackHan" fill="#ff2b2b" layers={[['#ffffff', 26], ['#160000', 12]]} shadow="drop-shadow(6px 8px 0 rgba(0,0,0,0.6))" />
      </div>
    </AbsoluteFill></AbsoluteFill>);
};

export const VarietyC: React.FC = () => {   // 큰 흰색 팝업: 가운데 크게, 확대 → 제자리
  useFonts(); const f = useCurrentFrame();
  const sc = interpolate(f, [2, 7, 13], [1.7, 0.94, 1], clamp);
  const op = interpolate(f, [2, 5, 68, 75], [0, 1, 1, 0], clamp);
  return (<AbsoluteFill><Bg />
    <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center'}}>
      <div style={{opacity: op, transform: `scale(${sc})`}}>
        <Layered size={170} font="DoHyeon" fill="#ffffff" layers={[['#000000', 18]]} shadow="drop-shadow(0 8px 10px rgba(0,0,0,0.6))" />
      </div>
    </AbsoluteFill></AbsoluteFill>);
};

export const VarietyD: React.FC = () => {   // 말풍선: 화자 색(녕이 분홍), 살짝 흔들며 등장
  useFonts(); const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const s = spring({frame: f - 3, fps, config: {damping: 10, stiffness: 170}});
  const wig = Math.sin(f * 0.9) * interpolate(f, [3, 30], [6, 1.2], clamp);
  const out = interpolate(f, [68, 75], [1, 0], clamp);
  const pink = '#ff99cc';
  return (<AbsoluteFill><Bg />
    <div style={{position: 'absolute', left: 560, top: 640, transformOrigin: '20% 100%', opacity: out, transform: `scale(${s}) rotate(${wig}deg)`}}>
      <div style={{position: 'relative', background: pink, border: '7px solid #ffffff', borderRadius: 60, padding: '26px 54px 30px',
        boxShadow: '0 10px 0 rgba(0,0,0,0.35)'}}>
        <div style={{fontFamily: 'Jua', fontSize: 96, color: '#3b1a2c', lineHeight: 1, whiteSpace: 'nowrap'}}>{TEXT}</div>
        <div style={{position: 'absolute', left: 70, bottom: -46, width: 0, height: 0, borderLeft: '22px solid transparent', borderRight: '34px solid transparent', borderTop: `48px solid #ffffff`}} />
        <div style={{position: 'absolute', left: 78, bottom: -34, width: 0, height: 0, borderLeft: '15px solid transparent', borderRight: '24px solid transparent', borderTop: `36px solid ${pink}`}} />
        <div style={{position: 'absolute', left: -18, top: -40, background: '#ffffff', color: '#d4669c', fontFamily: 'Jua', fontSize: 42, padding: '4px 20px', borderRadius: 24}}>녕이</div>
      </div>
    </div></AbsoluteFill>);
};
