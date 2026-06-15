import React from "react";
import { cn } from "../lib/utils";

interface ScoreBarProps {
  score: number; // 0 to 100
  label?: string;
  showValue?: boolean;
  className?: string;
}

export const ScoreBar: React.FC<ScoreBarProps> = ({
  score,
  label,
  showValue = true,
  className,
}) => {
  // Determine color theme based on score tier
  const isGood = score >= 70;
  const isFair = score >= 40 && score < 70;

  const barColor = isGood
    ? "from-emerald-500 to-green-400"
    : isFair
    ? "from-amber-500 to-orange-400"
    : "from-rose-500 to-red-400";

  const textColor = isGood
    ? "text-emerald-400"
    : isFair
    ? "text-amber-400"
    : "text-rose-400";

  const trackBg = "bg-neutral-800/80 border border-neutral-700/30";

  return (
    <div className={cn("w-full space-y-1.5", className)}>
      <div className="flex items-center justify-between text-xs font-semibold">
        {label && <span className="text-neutral-400">{label}</span>}
        {showValue && (
          <span className={cn("font-mono font-bold text-sm", textColor)}>
            {score.toFixed(0)}%
          </span>
        )}
      </div>
      <div className={cn("h-2.5 w-full rounded-full overflow-hidden p-[2px]", trackBg)}>
        <div
          className={cn("h-full rounded-full bg-gradient-to-r transition-all duration-1000 ease-out", barColor)}
          style={{ width: `${score}%` }}
        />
      </div>
    </div>
  );
};
export default ScoreBar;
