/** The product's own artwork, served by Rio from `assets_dir`. */
export const LOGO = "/rio/assets/user/favicon.png";
export const HERO = "/rio/assets/user/hero_bg.jpg";

/**
 * The brand mark.
 *
 * The supplied artwork is a circular candlestick logo on a dark ground, so it
 * sits on the rail without a plate. `size` is the rendered edge in pixels.
 */
export function Logo({ size = 32 }: { size?: number }) {
  return (
    <img
      src={LOGO}
      alt=""
      width={size}
      height={size}
      style={{ display: "block", borderRadius: "50%", flex: "none" }}
    />
  );
}
