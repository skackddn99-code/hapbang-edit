import React from 'react';
import {Composition} from 'remotion';
import {Card} from './Card';
import {Meme} from './Meme';
import {EmphB} from './EmphB';
import {VarietyA, VarietyB, VarietyC, VarietyD} from './Variety';
const c = {durationInFrames: 75, fps: 30, width: 1920, height: 1080};
export const Root: React.FC = () => (
  <>
    <Composition id="Card" component={Card} durationInFrames={90} fps={30} width={1920} height={1080} />
    <Composition id="Meme" component={Meme} durationInFrames={90} fps={30} width={1920} height={1080} />
    <Composition id="A" component={VarietyA} {...c} />
    <Composition id="B" component={VarietyB} {...c} />
    <Composition id="C" component={VarietyC} {...c} />
    <Composition id="EmphB" component={EmphB} durationInFrames={40} fps={30} width={1920} height={1080}
      defaultProps={{text: 'TEXT', frames: 40}} calculateMetadata={({props}) => ({durationInFrames: props.frames})} />
    <Composition id="D" component={VarietyD} {...c} />
  </>
);
