import { Composition } from "remotion";
import { ColabCliSession, TOTAL_FRAMES } from "./ColabCliSession";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="ColabCliSession"
    component={ColabCliSession}
    fps={30}
    durationInFrames={TOTAL_FRAMES}
    width={1920}
    height={1080}
  />
);
