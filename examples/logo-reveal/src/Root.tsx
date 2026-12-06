import { Composition } from "remotion";
import { LogoReveal } from "./LogoReveal";
import { DURATION, FPS } from "./timing";

export const RemotionRoot: React.FC = () => (
  <Composition id="LogoReveal" component={LogoReveal} fps={FPS} durationInFrames={DURATION} width={1920} height={1080} />
);
