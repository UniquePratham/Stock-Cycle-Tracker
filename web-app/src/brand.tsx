/** The product's own artwork, served by Rio from `assets_dir`. */
export const LOGO = "/rio/assets/user/logo-mark.png";
export const HERO = "/rio/assets/user/hero_bg.jpg";

/**
 * The brand mark.
 *
 * A concentric cycle with one break in the outer ring: the annual cycle, and
 * the point where the price leaves it. The artwork is a square PNG on the
 * theme's own ground, so it sits on the rail without a plate and needs no
 * second file for light mode.
 */
export function Logo({ size = 32 }: { size?: number }) {
  return (
    <img
      src={LOGO}
      alt=""
      width={size}
      height={size}
      style={{ display: "block", borderRadius: Math.round(size * 0.22), flex: "none" }}
    />
  );
}
