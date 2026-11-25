/* root.tsx — the one Remotion composition a scene renders as. Its size, length and frame rate come from the props
   that `motion build` writes (props.json): a film chapter is drawn on a 1600 x 900 grid and rendered at 1920 x 1080. */
import React from 'react';
import { Composition } from 'remotion';
import { Stage } from './stage';
import { Spec } from './kit';

export const makeRoot = (Scene: React.FC) => {
  const Comp: React.FC<{ spec: Spec }> = ({ spec }) => <Stage spec={spec} Scene={Scene} />;
  const Root: React.FC = () => (
    <Composition
      id="scene"
      component={Comp as any}
      fps={24}
      width={1920}
      height={1080}
      durationInFrames={24}
      defaultProps={{ spec: { dur: 1, lead: 0, w: 1600, h: 900, narration: '', fontFaces: [] } }}
      calculateMetadata={({ props }: any) => {
        const s = props.spec, fps = s.fps || 24, px = s.px || [1920, 1080];
        return { fps, width: px[0], height: px[1], durationInFrames: Math.max(1, Math.round(s.dur * fps)) };
      }}
    />
  );
  return Root;
};
