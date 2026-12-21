import React from 'react';
import {Composition} from 'remotion';
import {Card} from './Card';
import {Meme} from './Meme';
export const Root: React.FC = () => (
  <>
    <Composition id="Card" component={Card} durationInFrames={90} fps={30} width={1920} height={1080} />
    <Composition id="Meme" component={Meme} durationInFrames={90} fps={30} width={1920} height={1080} />
  </>
);
