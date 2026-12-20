import { cn } from "@/lib/utils";

/**
 * The GlassBox mark, "The Glass Corner": a solid box whose corner facing you is clear glass; the
 * edges run on through it, so nothing is cut away and you can see in. Generated from
 * brand/mark/glass-corner/. The tones come from the theme (--mark-body, --mark-glass in
 * app/globals.css), so it follows light and dark mode. size <= 32 uses the small version drawn on
 * a 16 px grid. Pass title="" when the mark sits next to text that already names GlassBox.
 */
export function LogoMark({ size = 24, className, title = "GlassBox" }: { size?: number; className?: string; title?: string }) {
  const small = size <= 32;
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox={small ? "0 0 16 16" : "0 0 100 100"}
      width={size}
      height={size}
      className={cn("shrink-0", className)}
      {...(title ? { role: "img", "aria-label": title } : { "aria-hidden": true })}
    >
      {title ? <title>{title}</title> : null}
      {small ? (
        <>
          <path fill="hsl(var(--mark-glass))" d="M5.31 5.6 10.69 5.6 11.43 6.9 9 11.09 7 11.09 4.57 6.9Z" />
          <path fill="hsl(var(--mark-body))" d="M8 0 14.24 3.57 10.69 5.6 5.31 5.6 1.76 3.57ZM1 4.86 1 12 7 15.43 7 11.09 4.57 6.9ZM15 4.86 11.43 6.9 9 11.09 9 15.43 15 12Z" />
        </>
      ) : (
        <>
          <path fill="hsl(var(--mark-glass))" d="M68.19 37.88 69.59 40.31 51.41 50.81 51.41 71.81 51.41 71.81 69.59 40.31 68.19 37.88ZM31.81 37.88 50 48.38 68.19 37.88ZM31.81 37.88 30.41 40.31 48.59 71.81 48.59 71.81 48.59 50.81 30.41 40.31 31.81 37.88Z" />
          <path fill="hsl(var(--mark-body))" d="M12.5 71.65 12.5 29.97 30.41 40.31 48.59 71.81 48.59 92.49ZM87.5 71.65 51.41 92.49 51.41 71.81 69.59 40.31 87.5 29.97ZM50 6.7 86.09 27.54 68.19 37.88 31.81 37.88 13.91 27.54ZM30.41 40.31 31.81 37.88 50 48.38 68.19 37.88 69.59 40.31 51.41 50.81 51.41 71.81 48.59 71.81 48.59 50.81Z" />
        </>
      )}
    </svg>
  );
}
