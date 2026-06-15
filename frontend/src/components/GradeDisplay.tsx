import React from "react";
import { cn } from "../lib/utils";
import { ProductGrade } from "../types";

interface GradeDisplayProps {
  grade: ProductGrade;
  size?: "sm" | "md" | "lg" | "xl";
  className?: string;
}

const gradeStyles: Record<ProductGrade, { bg: string; text: string; glow: string; border: string; desc: string }> = {
  A: {
    bg: "bg-emerald-500/10",
    text: "text-emerald-400",
    glow: "shadow-[0_0_15px_rgba(16,185,129,0.2)]",
    border: "border-emerald-500/30",
    desc: "Like New",
  },
  B: {
    bg: "bg-cyan-500/10",
    text: "text-cyan-400",
    glow: "shadow-[0_0_15px_rgba(6,182,212,0.2)]",
    border: "border-cyan-500/30",
    desc: "Very Good",
  },
  C: {
    bg: "bg-amber-500/10",
    text: "text-amber-400",
    glow: "shadow-[0_0_15px_rgba(245,158,11,0.2)]",
    border: "border-amber-500/30",
    desc: "Good / Fair",
  },
  D: {
    bg: "bg-rose-500/10",
    text: "text-rose-400",
    glow: "shadow-[0_0_15px_rgba(244,63,94,0.2)]",
    border: "border-rose-500/30",
    desc: "Heavily Worn",
  },
};

export const GradeDisplay: React.FC<GradeDisplayProps> = ({ grade, size = "md", className }) => {
  const style = gradeStyles[grade] || gradeStyles.A;

  const sizeClasses = {
    sm: "w-8 h-8 text-sm border",
    md: "w-12 h-12 text-lg border-2",
    lg: "w-16 h-16 text-2xl border-2",
    xl: "w-24 h-24 text-4xl border-3",
  };

  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={cn(
          "flex items-center justify-center rounded-xl font-bold font-mono transition-all duration-500",
          sizeClasses[size],
          style.bg,
          style.text,
          style.glow,
          style.border,
          className
        )}
      >
        {grade}
      </div>
      {size !== "sm" && (
        <span className={cn("text-[10px] uppercase tracking-wider font-semibold opacity-75", style.text)}>
          {style.desc}
        </span>
      )}
    </div>
  );
};
export default GradeDisplay;
