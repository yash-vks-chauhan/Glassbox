import { Ban, CircleCheck, CircleDashed, TriangleAlert, type LucideIcon } from "lucide-react";

import type { AskResponse } from "@/lib/api";
import { classify, outcomeMeta, type OutcomeKind } from "@/lib/outcomes";
import { cn } from "@/lib/utils";

export { classify as displayOutcome, outcomeMeta };
export type { OutcomeKind };

type OutcomeBadgeProps = {
  outcome?: string;
  result?: AskResponse | { outcome: string; answer?: string | null };
  className?: string;
  size?: "sm" | "md";
};

/*
 * The theme is monochrome, so outcomes differ by fill, outline and icon rather than hue, and never
 * by colour alone: grounded is a quiet grey chip with a check; flagged, which needs action, is the
 * loudest (solid, inverted, with a warning sign); refused is a dashed outline; fallback is dotted.
 */
const STYLE: Record<OutcomeKind, string> = {
  answered: "state-grounded",
  flagged:
    "border-transparent bg-[hsl(var(--state-flagged))] text-[hsl(var(--state-flagged-foreground))]",
  refused: "state-refused",
  fallback: "state-fallback",
};

const ICON: Record<OutcomeKind, LucideIcon> = {
  answered: CircleCheck,
  flagged: TriangleAlert,
  refused: Ban,
  fallback: CircleDashed,
};

export function OutcomeBadge({ outcome, result, className, size = "md" }: OutcomeBadgeProps) {
  const kind: OutcomeKind = result
    ? classify(result)
    : ((outcome as OutcomeKind | undefined) ?? "refused");
  const meta = outcomeMeta(kind);
  const Icon = ICON[kind];
  return (
    <span
      data-slot="badge"
      data-outcome-badge={kind}
      className={cn(
        "inline-flex items-center gap-1 rounded-md border font-medium uppercase tracking-wide",
        STYLE[kind],
        size === "sm" ? "px-1.5 py-0.5 text-[10px]" : "px-2 py-0.5 text-[11px]",
        className,
      )}
    >
      <Icon aria-hidden className={size === "sm" ? "h-2.5 w-2.5" : "h-3 w-3"} strokeWidth={2.25} />
      {meta.label}
    </span>
  );
}
