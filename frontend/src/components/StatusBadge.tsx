import React from "react";
import { cn } from "../lib/utils";
import { ReturnStatus } from "../types";

interface StatusBadgeProps {
  status: ReturnStatus | "processing_error";
  className?: string;
}

const statusStyles: Record<string, { bg: string; text: string; label: string }> = {
  submitted: { bg: "bg-blue-500/10 border-blue-500/25", text: "text-blue-400", label: "Submitted" },
  validating_media: { bg: "bg-yellow-500/10 border-yellow-500/25 animate-pulse", text: "text-yellow-400", label: "Validating Media" },
  media_rejected: { bg: "bg-red-500/10 border-red-500/25", text: "text-red-400", label: "Media Rejected" },
  grading: { bg: "bg-orange-500/10 border-orange-500/25 animate-pulse", text: "text-orange-400", label: "AI Grading" },
  graded: { bg: "bg-green-500/10 border-green-500/25", text: "text-green-400", label: "Graded" },
  evaluating: { bg: "bg-purple-500/10 border-purple-500/25 animate-pulse", text: "text-purple-400", label: "Evaluating Path" },
  evaluated: { bg: "bg-indigo-500/10 border-indigo-500/25", text: "text-indigo-400", label: "Evaluated" },
  passport_created: { bg: "bg-cyan-500/10 border-cyan-500/25", text: "text-cyan-400", label: "Passport Active" },
  matched: { bg: "bg-teal-500/10 border-teal-500/25", text: "text-teal-400", label: "Matched Owner" },
  completed: { bg: "bg-emerald-500/10 border-emerald-500/25", text: "text-emerald-400", label: "Completed" },
  processing_error: { bg: "bg-rose-500/10 border-rose-500/25", text: "text-rose-400", label: "Processing Error" },
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className }) => {
  const style = statusStyles[status] || { bg: "bg-gray-500/10 border-gray-500/25", text: "text-gray-400", label: status };

  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold border backdrop-blur-md shadow-sm transition-all duration-300",
        style.bg,
        style.text,
        className
      )}
    >
      <span className={cn("w-1.5 h-1.5 rounded-full mr-1.5 bg-current", status.includes("ing") && "animate-ping")} />
      {style.label}
    </span>
  );
};
export default StatusBadge;
