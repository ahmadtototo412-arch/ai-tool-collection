import React from "react";
import {
  AbsoluteFill, Img, Sequence, interpolate, spring, useCurrentFrame, useVideoConfig,
} from "remotion";

export type PromoProps = {
  productName: string;
  productNameAr: string;
  tagline: string;
  taglineAr: string;
  price: string;
  imageUrl: string;      // https URL or staticFile("...") path
  badges: string[];      // factual, certifiable claims only
  cta: string;
};

export const promoDefaults: PromoProps = {
  productName: "Yemen Sidr Osaimy",
  productNameAr: "عسل السدر اليمني العصيمي",
  tagline: "Heritage honey since 1986",
  taglineAr: "عسل أصيل منذ ١٩٨٦",
  price: "AED 250 · 500g",
  imageUrl: "",
  badges: ["ADAFSA Grade A", "Made in the Emirates", "Urban Treasures"],
  cta: "alsidrnaturalhoney.com",
};

const GOLD = "#D4AF37";
const INK = "#0B0B0B";

const FadeUp: React.FC<{ delay?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  delay = 0, children, style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: frame - delay, fps, config: { mass: 1, damping: 15, stiffness: 80 } });
  return (
    <div style={{ opacity: p, transform: `translateY(${(1 - p) * 40}px)`, ...style }}>{children}</div>
  );
};

export const ProductPromo: React.FC<PromoProps> = (props) => {
  const frame = useCurrentFrame();
  const { width, height, durationInFrames } = useVideoConfig();
  const unit = Math.min(width, height) / 1080;
  const zoom = interpolate(frame, [0, durationInFrames], [1, 1.12]);
  const glow = interpolate(frame % 90, [0, 45, 90], [0.25, 0.5, 0.25]);

  return (
    <AbsoluteFill style={{ background: INK, color: "white", fontFamily: "Georgia, 'Noto Naskh Arabic', serif" }}>
      <AbsoluteFill style={{
        background: `radial-gradient(circle at 50% 42%, rgba(212,175,55,${glow}) 0%, transparent 55%)`,
      }} />

      {/* Product hero */}
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", top: -height * 0.06 }}>
        {props.imageUrl ? (
          <Img src={props.imageUrl} style={{ height: height * 0.42, objectFit: "contain", transform: `scale(${zoom})` }} />
        ) : (
          <div style={{
            width: 360 * unit, height: 460 * unit, borderRadius: 48 * unit, transform: `scale(${zoom})`,
            background: `linear-gradient(160deg, #f6c453, #b8860b 60%, #5a3a00)`,
            boxShadow: `0 0 ${120 * unit}px rgba(212,175,55,0.35)`,
          }} />
        )}
      </AbsoluteFill>

      {/* Scene 1: name EN + AR */}
      <Sequence from={0} durationInFrames={150}>
        <AbsoluteFill style={{ alignItems: "center", paddingTop: height * 0.08 }}>
          <FadeUp delay={8}><div style={{ fontSize: 64 * unit, color: GOLD, textAlign: "center" }}>{props.productName}</div></FadeUp>
          <FadeUp delay={20}><div dir="rtl" style={{ fontSize: 58 * unit, marginTop: 16 * unit }}>{props.productNameAr}</div></FadeUp>
        </AbsoluteFill>
      </Sequence>

      {/* Scene 2: badges */}
      <Sequence from={120} durationInFrames={120}>
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-end", paddingBottom: height * 0.2, gap: 18 * unit }}>
          {props.badges.map((b, i) => (
            <FadeUp key={b} delay={i * 10}>
              <div style={{
                border: `2px solid ${GOLD}`, borderRadius: 999, padding: `${14 * unit}px ${36 * unit}px`,
                fontSize: 36 * unit, letterSpacing: 1,
              }}>{b}</div>
            </FadeUp>
          ))}
        </AbsoluteFill>
      </Sequence>

      {/* Scene 3: tagline, price, CTA */}
      <Sequence from={220}>
        <AbsoluteFill style={{ alignItems: "center", justifyContent: "flex-end", paddingBottom: height * 0.12 }}>
          <FadeUp><div style={{ fontSize: 44 * unit }}>{props.tagline}</div></FadeUp>
          <FadeUp delay={6}><div dir="rtl" style={{ fontSize: 42 * unit, marginTop: 8 * unit }}>{props.taglineAr}</div></FadeUp>
          <FadeUp delay={14}><div style={{ fontSize: 56 * unit, color: GOLD, marginTop: 24 * unit }}>{props.price}</div></FadeUp>
          <FadeUp delay={22}><div style={{ fontSize: 34 * unit, opacity: 0.8, marginTop: 16 * unit }}>{props.cta}</div></FadeUp>
        </AbsoluteFill>
      </Sequence>
    </AbsoluteFill>
  );
};
