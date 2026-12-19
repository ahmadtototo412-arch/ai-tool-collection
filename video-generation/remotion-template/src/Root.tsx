import { Composition } from "remotion";
import { ProductPromo, promoDefaults, PromoProps } from "./ProductPromo";

// Override any prop at render time:
//   npx remotion render src/index.ts ProductPromo out/x.mp4 --props=props.json
export const RemotionRoot: React.FC = () => (
  <>
    <Composition<any, PromoProps>
      id="ProductPromo"
      component={ProductPromo}
      durationInFrames={300}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={promoDefaults}
    />
    <Composition<any, PromoProps>
      id="ProductPromoSquare"
      component={ProductPromo}
      durationInFrames={300}
      fps={30}
      width={1080}
      height={1080}
      defaultProps={promoDefaults}
    />
  </>
);
