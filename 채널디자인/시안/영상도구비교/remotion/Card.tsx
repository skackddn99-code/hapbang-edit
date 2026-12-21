import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
const stroke: React.CSSProperties = {WebkitTextStroke: '2px #000', paintOrder: 'stroke fill'};
const tag = (c: string): React.CSSProperties => ({fontSize: 22, fontWeight: 700, padding: '6px 15px', borderRadius: 20, border: `2px solid ${c}`, color: c, background: 'rgb(44,42,50)'});
export const Card: React.FC = () => {
  const f = useCurrentFrame();
  const op = interpolate(f, [0, 12, 78, 90], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const x = interpolate(f, [0, 12], [-24, 0], {extrapolateRight: 'clamp'});
  const line = (i: number) => ({opacity: interpolate(f, [9 + i * 4.5, 18 + i * 4.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}),
    transform: `translateY(${interpolate(f, [9 + i * 4.5, 18 + i * 4.5], [8, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}px)`});
  return (
    <AbsoluteFill style={{fontFamily: '"Malgun Gothic", sans-serif'}}>
      <Img src={staticFile('bg.jpg')} style={{width: 1920, height: 1080, objectFit: 'cover'}} />
      <div style={{position: 'absolute', left: 64, top: 64, width: 720, padding: '34px 40px 30px', background: 'rgba(20,20,24,0.78)',
        borderRadius: 26, boxShadow: '0 6px 18px rgba(0,0,0,0.43)', color: '#fff', opacity: op, transform: `translateX(${x}px)`}}>
        <div style={{fontSize: 56, fontWeight: 700, lineHeight: 1.1, ...stroke}}>It Takes Two</div>
        <div style={{fontSize: 28, color: '#bebec6', marginTop: 6}}>잇 테이크 투</div>
        <div style={{display: 'flex', gap: 8, margin: '18px 0'}}>
          <i style={{flex: 1, height: 4, borderRadius: 2, background: '#ff99cc'}} />
          <i style={{flex: 1, height: 4, borderRadius: 2, background: '#c48c5c'}} />
        </div>
        <div style={{display: 'flex', gap: 10, marginBottom: 18}}>
          <span style={tag('#ff99cc')}>2인 전용 협동 어드벤처</span>
          <span style={tag('#fff1d6')}>화면 분할</span>
        </div>
        <div style={{fontSize: 28, fontWeight: 700, lineHeight: 1.5, ...stroke, ...line(0)}}>이혼을 앞둔 부부 코디와 메이가 인형이 돼 버렸다!</div>
        <div style={{fontSize: 28, fontWeight: 700, lineHeight: 1.5, ...stroke, ...line(1)}}>둘이 힘을 합쳐야만 앞으로 갈 수 있는 게임</div>
        <div style={{fontSize: 22, color: '#bebec6', marginTop: 14}}>Hazelight Studios · EA · 2021</div>
      </div>
    </AbsoluteFill>
  );
};
