"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { 
  ArrowLeft, 
  Play, 
  RotateCw, 
  Download, 
  CheckCircle, 
  AlertCircle, 
  Info,
  Calendar,
  Sparkles,
  DollarSign,
  TrendingUp,
  Award,
  ChevronDown,
  ChevronUp,
  FileText,
  FileCheck
} from "lucide-react";
import { 
  fetchReturnDetail, 
  validateMedia, 
  gradeProduct, 
  evaluateCircularPath, 
  generatePassport, 
  fetchMatches, 
  fetchTransparencyReport, 
  runFullPipeline 
} from "../../../lib/api";
import StatusBadge from "../../../components/StatusBadge";
import GradeDisplay from "../../../components/GradeDisplay";
import ScoreBar from "../../../components/ScoreBar";

export default function ReturnDetail() {
  const { id } = useParams() as { id: string };
  const router = useRouter();

  const [returnReq, setReturnReq] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Individual step triggering states
  const [stepLoading, setStepLoading] = useState<string | null>(null);
  const [fullPipelineLoading, setFullPipelineLoading] = useState(false);

  // Accordion/Collapse states for detail sections
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
    media: true,
    grading: true,
    cie: true,
    passport: true,
    matches: true,
    report: true
  });

  const toggleSection = (section: string) => {
    setExpandedSections(prev => ({ ...prev, [section]: !prev[section] }));
  };

  const loadReturnData = async () => {
    try {
      const data = await fetchReturnDetail(id);
      setReturnReq(data);
    } catch (err: any) {
      console.error(err);
      setError("Failed to load pipeline request data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReturnData();
  }, [id]);

  // Individual step handlers
  const handleValidateMedia = async () => {
    setStepLoading("media");
    setError(null);
    try {
      await validateMedia(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during media quality validation.");
    } finally {
      setStepLoading(null);
    }
  };

  const handleGradeProduct = async () => {
    setStepLoading("grading");
    setError(null);
    try {
      await gradeProduct(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during product grading.");
    } finally {
      setStepLoading(null);
    }
  };

  const handleEvaluatePath = async () => {
    setStepLoading("cie");
    setError(null);
    try {
      await evaluateCircularPath(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during CIE evaluation.");
    } finally {
      setStepLoading(null);
    }
  };

  const handleGeneratePassport = async () => {
    setStepLoading("passport");
    setError(null);
    try {
      await generatePassport(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during passport generation.");
    } finally {
      setStepLoading(null);
    }
  };

  const handleFindMatches = async () => {
    setStepLoading("matches");
    setError(null);
    try {
      await fetchMatches(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during buyer matching.");
    } finally {
      setStepLoading(null);
    }
  };

  const handleGenerateReport = async () => {
    setStepLoading("report");
    setError(null);
    try {
      await fetchTransparencyReport(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during transparency report generation.");
    } finally {
      setStepLoading(null);
    }
  };

  const handleRunFullPipeline = async () => {
    setFullPipelineLoading(true);
    setError(null);
    try {
      await runFullPipeline(id);
      await loadReturnData();
    } catch (err: any) {
      setError(err.message || "Failed during full pipeline execution.");
    } finally {
      setFullPipelineLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-12 h-12 border-4 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto" />
        <p className="text-slate-400 font-medium">Retrieving circular intelligence ledger...</p>
      </div>
    );
  }

  if (!returnReq) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-6 rounded-2xl border border-rose-500/20 bg-rose-500/5 text-center space-y-4">
        <AlertCircle className="w-12 h-12 text-rose-400 mx-auto" />
        <h3 className="text-xl font-bold text-slate-100">Request Not Found</h3>
        <p className="text-slate-400">The return request ID does not exist in the circular commerce database.</p>
        <button 
          onClick={() => router.push("/")}
          className="px-6 py-2 rounded-xl bg-slate-800 text-slate-200 border border-slate-700 hover:bg-slate-700/80 transition-all text-sm font-semibold"
        >
          Return to Dashboard
        </button>
      </div>
    );
  }

  const { status, product, reason, reason_category, media_urls, video_url, quality_score, quality_issues, grading, cie, passport, matches, report } = returnReq;

  // Pipeline navigation helpers
  const steps = [
    { label: "Submitted", statusKey: "submitted", done: true },
    { label: "Media Quality", statusKey: "validating_media", done: quality_score !== null },
    { label: "AI Grading", statusKey: "grading", done: grading !== null },
    { label: "CIE Path", statusKey: "evaluating", done: cie !== null },
    { label: "Passport", statusKey: "passport_created", done: passport !== null },
    { label: "Matches", statusKey: "matched", done: matches && matches.length > 0 },
    { label: "Report", statusKey: "completed", done: report !== null }
  ];

  // Helper to check active step
  const getActiveStepIndex = () => {
    if (status === "submitted" || status === "validating_media") return 1;
    if (status === "media_rejected") return 1;
    if (status === "grading") return 2;
    if (status === "graded") return 3;
    if (status === "evaluating") return 3;
    if (status === "evaluated") return 4;
    if (status === "passport_created") return 5;
    if (status === "matched") return 6;
    if (status === "completed") return 7;
    return 0;
  };

  const activeIndex = getActiveStepIndex();

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 pb-5">
        <div className="flex items-center gap-4">
          <button 
            onClick={() => router.push("/")}
            className="p-2 rounded-xl border border-slate-800 hover:bg-slate-900/80 text-slate-400 hover:text-slate-200 transition-all"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-extrabold text-slate-100 font-mono tracking-tight">
                Pipeline #{id.slice(0, 8)}
              </h1>
              <StatusBadge status={status} />
            </div>
            <p className="text-sm text-slate-400 mt-1">
              Started on {new Date(returnReq.created_at).toLocaleDateString()} &bull; Customer {returnReq.user_id.slice(0, 8)}
            </p>
          </div>
        </div>

        {/* Global actions */}
        <div className="flex items-center gap-3">
          {status !== "completed" && status !== "media_rejected" && status !== "processing_error" && (
            <button
              onClick={handleRunFullPipeline}
              disabled={fullPipelineLoading || stepLoading !== null}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all shadow-lg shadow-emerald-500/20 disabled:opacity-50"
            >
              {fullPipelineLoading ? (
                <>
                  <RotateCw className="w-4 h-4 animate-spin" />
                  Running AI Models...
                </>
              ) : (
                <>
                  <Play className="w-4 h-4" />
                  Auto-Run Remaining Steps
                </>
              )}
            </button>
          )}

          {report && (
            <a
              href={`http://localhost:8000/api/reports/${report.id}/download`}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-100 font-bold border border-slate-700 transition-all shadow-lg"
              download
            >
              <Download className="w-4 h-4" />
              Download Report
            </a>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 flex items-start gap-3 text-rose-400">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h4 className="font-bold text-sm">Operation Failed</h4>
            <p className="text-xs opacity-90">{error}</p>
          </div>
        </div>
      )}

      {/* Progress Timeline / Steps */}
      <div className="rounded-2xl border border-slate-800/80 bg-slate-900/20 p-6 shadow-xl">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-400">Pipeline Progression</h2>
          <span className="text-xs text-slate-500 font-mono">Step {status === "completed" ? "7" : activeIndex} of 7</span>
        </div>

        <div className="relative flex flex-col md:flex-row justify-between items-center gap-4 md:gap-2">
          {/* Connector Line */}
          <div className="absolute top-1/2 left-0 right-0 h-0.5 bg-slate-800 -translate-y-1/2 -z-10 hidden md:block" />
          
          {steps.map((step, idx) => {
            const isCompleted = step.done;
            const isActive = activeIndex === idx;
            const isFuture = !isCompleted && !isActive;

            return (
              <div key={idx} className="flex md:flex-col items-center gap-3 md:gap-2 z-10 w-full md:w-auto">
                <div 
                  className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-sm border-2 transition-all duration-500 ${
                    status === "media_rejected" && idx === 1 
                      ? "bg-rose-950/80 text-rose-400 border-rose-500 shadow-[0_0_10px_rgba(244,63,94,0.3)] animate-shake"
                      : isCompleted 
                      ? "bg-emerald-950/80 text-emerald-400 border-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.2)]" 
                      : isActive 
                      ? "bg-blue-950 text-blue-400 border-blue-500 animate-pulse shadow-[0_0_10px_rgba(59,130,246,0.3)]"
                      : "bg-slate-950 text-slate-600 border-slate-800"
                  }`}
                >
                  {isCompleted ? (
                    <CheckCircle className="w-5 h-5" />
                  ) : (
                    idx + 1
                  )}
                </div>
                <div className="text-left md:text-center">
                  <div className={`text-xs font-bold ${isActive ? "text-blue-400" : isCompleted ? "text-emerald-400" : "text-slate-500"}`}>
                    {step.label}
                  </div>
                  {isActive && (
                    <span className="text-[9px] uppercase tracking-wider font-extrabold text-blue-400 bg-blue-500/10 px-1.5 py-0.5 rounded border border-blue-500/20 block mt-0.5">
                      Active Node
                    </span>
                  )}
                  {status === "media_rejected" && idx === 1 && (
                    <span className="text-[9px] uppercase tracking-wider font-extrabold text-rose-400 bg-rose-500/10 px-1.5 py-0.5 rounded border border-rose-500/20 block mt-0.5 animate-pulse">
                      Rejected
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Main Grid: Left side has interactive triggers + step details, Right side has return source request details */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left side: Node Controllers and Outcomes */}
        <div className="lg:col-span-8 space-y-6">
          
          {/* STEP CONTROLLERS */}
          {status !== "completed" && !fullPipelineLoading && (
            <div className="rounded-2xl border border-blue-500/20 bg-blue-500/5 p-6 space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-blue-400 animate-pulse" />
                <h3 className="text-sm font-extrabold text-slate-200 uppercase tracking-wider">Next Pipeline Action Required</h3>
              </div>

              {status === "submitted" && (
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <p className="text-xs text-slate-400 max-w-md">
                    Execute Gemini Vision models to inspect image brightness, orientation, exposure and video duration.
                  </p>
                  <button
                    onClick={handleValidateMedia}
                    disabled={stepLoading !== null}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-blue-500 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all text-sm shadow-lg shadow-blue-500/25"
                  >
                    {stepLoading === "media" ? (
                      <RotateCw className="w-4 h-4 animate-spin" />
                    ) : (
                      "Run Media Quality Gate"
                    )}
                  </button>
                </div>
              )}

              {status === "grading" && (
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <p className="text-xs text-slate-400 max-w-md">
                    Trigger Gemini condition grader to inspect product categories, spot surface defects, and generate repair bills.
                  </p>
                  <button
                    onClick={handleGradeProduct}
                    disabled={stepLoading !== null}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-orange-500 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all text-sm shadow-lg shadow-orange-500/25"
                  >
                    {stepLoading === "grading" ? (
                      <RotateCw className="w-4 h-4 animate-spin" />
                    ) : (
                      "Perform AI Grading"
                    )}
                  </button>
                </div>
              )}

              {status === "graded" && (
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <p className="text-xs text-slate-400 max-w-md">
                    Run the decision matrix selector to determine if the product will go to Resell, Refurbish, Donate, or Recycle.
                  </p>
                  <button
                    onClick={handleEvaluatePath}
                    disabled={stepLoading !== null}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-purple-500 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all text-sm shadow-lg shadow-purple-500/25"
                  >
                    {stepLoading === "cie" ? (
                      <RotateCw className="w-4 h-4 animate-spin" />
                    ) : (
                      "Evaluate Circular Path"
                    )}
                  </button>
                </div>
              )}

              {status === "evaluated" && (
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <p className="text-xs text-slate-400 max-w-md">
                    Aggregate details and calculate the overall weighted product trust score breakdown.
                  </p>
                  <button
                    onClick={handleGeneratePassport}
                    disabled={stepLoading !== null}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-cyan-500 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all text-sm shadow-lg shadow-cyan-500/25"
                  >
                    {stepLoading === "passport" ? (
                      <RotateCw className="w-4 h-4 animate-spin" />
                    ) : (
                      "Generate Digital Passport"
                    )}
                  </button>
                </div>
              )}

              {status === "passport_created" && (
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <p className="text-xs text-slate-400 max-w-md">
                    Query text-embedding-004 vectors and score synthetic customer profiles against this second-life catalog item.
                  </p>
                  <button
                    onClick={handleFindMatches}
                    disabled={stepLoading !== null}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-teal-500 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all text-sm shadow-lg shadow-teal-500/25"
                  >
                    {stepLoading === "matches" ? (
                      <RotateCw className="w-4 h-4 animate-spin" />
                    ) : (
                      "Match Next Best Owner"
                    )}
                  </button>
                </div>
              )}

              {status === "matched" && (
                <div className="flex items-center justify-between flex-wrap gap-4">
                  <p className="text-xs text-slate-400 max-w-md">
                    Generate the HTML transparency summary, cross-checking reason claims with the visual grading evidence.
                  </p>
                  <button
                    onClick={handleGenerateReport}
                    disabled={stepLoading !== null}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-500 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all text-sm shadow-lg shadow-emerald-500/25"
                  >
                    {stepLoading === "report" ? (
                      <RotateCw className="w-4 h-4 animate-spin" />
                    ) : (
                      "Compile Transparency Report"
                    )}
                  </button>
                </div>
              )}

              {status === "media_rejected" && (
                <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 flex items-start gap-3 text-rose-400">
                  <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
                  <div>
                    <h4 className="font-bold text-sm">Media Quality Rejection</h4>
                    <p className="text-xs opacity-90">
                      The uploaded files did not meet minimum parameters (Score: {quality_score}/100). Please review required actions under "Media quality validation" below.
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* SECTION 1: MEDIA VALIDATION DETAIL */}
          {(quality_score !== null || status === "media_rejected") && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/10 overflow-hidden">
              <button 
                onClick={() => toggleSection("media")}
                className="w-full px-6 py-4 bg-slate-900/40 border-b border-slate-800/80 flex items-center justify-between"
              >
                <div className="flex items-center gap-2 font-bold text-slate-200">
                  <FileText className="w-4 h-4 text-blue-400" />
                  Media Quality Validation Details
                </div>
                {expandedSections.media ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
              </button>

              {expandedSections.media && (
                <div className="p-6 space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
                    <div className="md:col-span-1 border border-slate-800 bg-slate-950/40 rounded-xl p-4 text-center space-y-1">
                      <span className="text-xs text-slate-500 uppercase font-bold">Quality Score</span>
                      <p className={`text-4xl font-extrabold font-mono ${quality_score >= 70 ? "text-emerald-400" : "text-rose-400"}`}>
                        {quality_score}/100
                      </p>
                      <span className={`text-[10px] font-bold uppercase ${quality_score >= 70 ? "text-emerald-500/80" : "text-rose-500/80"}`}>
                        {quality_score >= 70 ? "Passed Gate" : "Rejected"}
                      </span>
                    </div>

                    <div className="md:col-span-2">
                      <ScoreBar score={quality_score} label="Composite Quality Assessment" />
                    </div>
                  </div>

                  {quality_issues && quality_issues.length > 0 ? (
                    <div className="space-y-3">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Identified Defects / Flaws</h4>
                      <div className="divide-y divide-slate-800/50">
                        {quality_issues.map((issue: any, i: number) => (
                          <div key={i} className="py-2.5 flex items-start justify-between gap-4">
                            <div>
                              <div className="flex items-center gap-2">
                                <span className="text-sm font-semibold text-slate-200 capitalize">
                                  {issue.type.replace(/_/g, " ")}
                                </span>
                                <span className={`text-[10px] px-1.5 py-0.5 rounded font-extrabold uppercase ${
                                  issue.severity === "high" 
                                    ? "bg-rose-500/10 text-rose-400 border border-rose-500/20" 
                                    : issue.severity === "medium"
                                    ? "bg-amber-500/10 text-amber-400 border border-amber-500/20"
                                    : "bg-slate-800 text-slate-400 border border-slate-700/40"
                                }`}>
                                  {issue.severity} severity
                                </span>
                              </div>
                              <p className="text-xs text-slate-500 mt-0.5">{issue.description}</p>
                            </div>
                            <span className="text-xs text-slate-400 font-mono bg-slate-950/60 px-2 py-1 rounded border border-slate-800">
                              {issue.affected_media}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2 text-xs text-emerald-400 bg-emerald-500/5 p-3 rounded-xl border border-emerald-500/10">
                      <CheckCircle className="w-4 h-4 shrink-0" />
                      No quality issues identified. Full resolution images submitted.
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* SECTION 2: AI CONDITION GRADING */}
          {grading && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/10 overflow-hidden">
              <button 
                onClick={() => toggleSection("grading")}
                className="w-full px-6 py-4 bg-slate-900/40 border-b border-slate-800/80 flex items-center justify-between"
              >
                <div className="flex items-center gap-2 font-bold text-slate-200">
                  <Award className="w-4 h-4 text-orange-400" />
                  AI Product Grading Analysis
                </div>
                {expandedSections.grading ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
              </button>

              {expandedSections.grading && (
                <div className="p-6 space-y-6">
                  {grading.confidence < 0.5 && (
                    <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4 flex items-start gap-3 text-amber-400">
                      <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
                      <div>
                        <h4 className="font-bold text-xs">Low Confidence Grade ({Math.round(grading.confidence * 100)}%)</h4>
                        <p className="text-[11px] opacity-90">
                          The neural network is less than 50% confident in the assigned grade. Human auditor review recommended.
                        </p>
                      </div>
                    </div>
                  )}

                  <div className="grid grid-cols-1 md:grid-cols-4 gap-6 items-center">
                    <div className="md:col-span-1 flex justify-center py-4 bg-slate-950/40 border border-slate-800 rounded-xl">
                      <GradeDisplay grade={grading.grade} size="lg" />
                    </div>

                    <div className="md:col-span-3 space-y-4">
                      <ScoreBar score={grading.confidence * 100} label="AI Grader Confidence Meter" />
                      
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-1">
                          <span className="text-[10px] uppercase font-bold text-slate-500">Refurbishment cost</span>
                          <p className="text-xl font-bold font-mono text-slate-100">
                            ${(grading.estimated_refurb_cost / 100).toFixed(2)}
                          </p>
                        </div>
                        <div className="space-y-1">
                          <span className="text-[10px] uppercase font-bold text-slate-500">Action requirements</span>
                          <p className="text-sm font-bold text-slate-200">
                            {grading.refurbishment_needed.length} task{grading.refurbishment_needed.length !== 1 ? "s" : ""} identified
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Defects List */}
                  {grading.defects && grading.defects.length > 0 && (
                    <div className="space-y-3">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Identified Physical Defects</h4>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {grading.defects.map((defect: any, i: number) => (
                          <div key={i} className="p-3 rounded-xl border border-slate-800 bg-slate-950/30 space-y-1.5 text-xs">
                            <div className="flex items-center justify-between">
                              <span className="font-bold text-slate-200 capitalize">{defect.type}</span>
                              <span className={`text-[9px] px-1.5 py-0.5 rounded font-extrabold uppercase ${
                                defect.severity === "major" 
                                  ? "bg-rose-500/10 text-rose-400" 
                                  : defect.severity === "moderate"
                                  ? "bg-amber-500/10 text-amber-400"
                                  : "bg-slate-800 text-slate-400"
                              }`}>
                                {defect.severity}
                              </span>
                            </div>
                            <p className="text-slate-400 font-medium">Location: <span className="font-mono text-slate-300">{defect.location}</span></p>
                            <p className="text-slate-500 text-[11px] leading-relaxed">{defect.description}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Actions needed */}
                  {grading.refurbishment_needed && grading.refurbishment_needed.length > 0 && (
                    <div className="space-y-2">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Required Restoration Actions</h4>
                      <ul className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs text-slate-300 pl-4 list-disc">
                        {grading.refurbishment_needed.map((action: string, i: number) => (
                          <li key={i}>{action}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* SECTION 3: CIRCULAR ENGINE PATH DECISION */}
          {cie && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/10 overflow-hidden">
              <button 
                onClick={() => toggleSection("cie")}
                className="w-full px-6 py-4 bg-slate-900/40 border-b border-slate-800/80 flex items-center justify-between"
              >
                <div className="flex items-center gap-2 font-bold text-slate-200">
                  <TrendingUp className="w-4 h-4 text-purple-400" />
                  Circular Intelligence Engine Decision
                </div>
                {expandedSections.cie ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
              </button>

              {expandedSections.cie && (
                <div className="p-6 space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
                    
                    {/* Path Outcome */}
                    <div className={`md:col-span-1 border rounded-xl p-5 text-center space-y-2 ${
                      cie.decision === "RESELL" 
                        ? "bg-emerald-500/5 border-emerald-500/20 text-emerald-400"
                        : cie.decision === "REFURBISH_RESELL"
                        ? "bg-purple-500/5 border-purple-500/20 text-purple-400"
                        : cie.decision === "DONATE"
                        ? "bg-amber-500/5 border-amber-500/20 text-amber-400"
                        : "bg-rose-500/5 border-rose-500/20 text-rose-400"
                    }`}>
                      <span className="text-[10px] uppercase font-bold text-slate-500 block">Recommended Action</span>
                      <p className="text-xl font-black tracking-wider leading-none">
                        {cie.decision.replace(/_/g, " ")}
                      </p>
                      <span className="text-[10px] font-bold block bg-slate-950/60 py-1 rounded border border-slate-800 text-slate-300">
                        {cie.confidence}% confidence score
                      </span>
                    </div>

                    <div className="md:col-span-2 space-y-3">
                      <div className="grid grid-cols-2 gap-4">
                        <div className="space-y-1">
                          <span className="text-[10px] uppercase font-bold text-slate-500">Expected recovery</span>
                          <p className="text-2xl font-bold font-mono text-slate-100 flex items-center gap-1">
                            <DollarSign className="w-5 h-5 text-emerald-400" />
                            {(cie.expected_recovery / 100).toFixed(2)}
                          </p>
                        </div>
                        <div className="space-y-1">
                          <span className="text-[10px] uppercase font-bold text-slate-500">CO2 Divested</span>
                          <p className="text-2xl font-bold font-mono text-cyan-400">
                            {cie.co2_saved.toFixed(1)} kg
                          </p>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Sustainability impact grids */}
                  {cie.sustainability_metrics && (
                    <div className="space-y-3">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Ecological Metrics Breakdown</h4>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                        <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/30 text-center">
                          <span className="text-[9px] uppercase font-extrabold text-slate-500 block">Water Conserved</span>
                          <p className="text-lg font-bold font-mono text-slate-100 mt-1">{cie.sustainability_metrics.water_saved || 0} L</p>
                        </div>
                        <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/30 text-center">
                          <span className="text-[9px] uppercase font-extrabold text-slate-500 block">Waste Diverted</span>
                          <p className="text-lg font-bold font-mono text-slate-100 mt-1">{cie.sustainability_metrics.waste_diverted || 0} kg</p>
                        </div>
                        <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/30 text-center">
                          <span className="text-[9px] uppercase font-extrabold text-slate-500 block">CO2 Equivalent</span>
                          <p className="text-lg font-bold font-mono text-cyan-400 mt-1">{cie.sustainability_metrics.co2_saved || 0} kg</p>
                        </div>
                        <div className="p-3.5 rounded-xl border border-slate-800 bg-slate-950/30 text-center">
                          <span className="text-[9px] uppercase font-extrabold text-slate-500 block">Circularity Index</span>
                          <p className="text-lg font-bold font-mono text-emerald-400 mt-1">{cie.sustainability_metrics.circularity_score || 0}%</p>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Reasoning list */}
                  {cie.reasoning && cie.reasoning.length > 0 && (
                    <div className="space-y-2">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">AI Decision Logic Reasoning</h4>
                      <div className="space-y-2 pl-2">
                        {cie.reasoning.map((reasonLine: string, i: number) => (
                          <div key={i} className="flex gap-2.5 items-start text-xs text-slate-300">
                            <span className="w-1.5 h-1.5 rounded-full bg-purple-500 mt-1.5 shrink-0" />
                            <p className="leading-relaxed">{reasonLine}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* SECTION 4: PRODUCT PASSPORT */}
          {passport && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/10 overflow-hidden">
              <button 
                onClick={() => toggleSection("passport")}
                className="w-full px-6 py-4 bg-slate-900/40 border-b border-slate-800/80 flex items-center justify-between"
              >
                <div className="flex items-center gap-2 font-bold text-slate-200">
                  <FileCheck className="w-4 h-4 text-cyan-400" />
                  Product Digital Trust Passport
                </div>
                {expandedSections.passport ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
              </button>

              {expandedSections.passport && (
                <div className="p-6 space-y-6">
                  
                  {/* Trust Score Panel */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
                    <div className="md:col-span-1 border border-slate-800 bg-slate-950/40 rounded-xl p-5 text-center space-y-1">
                      <span className="text-xs text-slate-500 uppercase font-bold">Overall Trust Score</span>
                      <p className="text-4xl font-extrabold font-mono text-cyan-400">
                        {passport.trust_score.toFixed(0)}%
                      </p>
                      <span className="text-[10px] font-bold uppercase text-slate-400">Digital ledger verified</span>
                    </div>

                    <div className="md:col-span-2 space-y-3 text-xs">
                      <h4 className="font-bold text-slate-400 uppercase tracking-wider text-[10px]">Trust Composition Factors</h4>
                      {passport.trust_score_breakdown ? (
                        <div className="space-y-2 font-mono">
                          <div className="flex justify-between items-center">
                            <span className="text-slate-500">Grading verification (30%)</span>
                            <span className="text-slate-300 font-bold">{(passport.trust_score_breakdown.condition_confidence || 0).toFixed(0)} pts</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-slate-500">Repair verification (30%)</span>
                            <span className="text-slate-300 font-bold">{(passport.trust_score_breakdown.refurbishment_quality || 0).toFixed(0)} pts</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-slate-500">Category history weight (20%)</span>
                            <span className="text-slate-300 font-bold">{(passport.trust_score_breakdown.category_reliability || 0).toFixed(0)} pts</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-slate-500">AI confidence validation (20%)</span>
                            <span className="text-slate-300 font-bold">{(passport.trust_score_breakdown.ai_confidence || 0).toFixed(0)} pts</span>
                          </div>
                        </div>
                      ) : (
                        <p className="text-slate-500 italic">No breakdown score data.</p>
                      )}
                    </div>
                  </div>

                  {/* Refurbishment Actions */}
                  {passport.refurbishment_actions && passport.refurbishment_actions.length > 0 && (
                    <div className="space-y-2">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Completed Passport restoration logs</h4>
                      <div className="flex flex-wrap gap-2">
                        {passport.refurbishment_actions.map((act: string, i: number) => (
                          <span key={i} className="text-xs px-2.5 py-1 rounded bg-slate-800 text-slate-300 border border-slate-700/40">
                            {act}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Ledger Events Timeline */}
                  {passport.timeline && passport.timeline.length > 0 && (
                    <div className="space-y-3">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Blockchain-Style Ledger Log</h4>
                      <div className="relative border-l-2 border-slate-800 pl-4 space-y-4 ml-1">
                        {passport.timeline.map((event: any, i: number) => (
                          <div key={i} className="relative space-y-0.5 text-xs">
                            <span className="absolute -left-[23px] top-1 w-2.5 h-2.5 rounded-full bg-cyan-400 border-2 border-slate-950" />
                            <div className="flex justify-between items-center flex-wrap">
                              <span className="font-bold text-slate-200">{event.event}</span>
                              <span className="font-mono text-[10px] text-slate-500">{new Date(event.timestamp).toLocaleTimeString()}</span>
                            </div>
                            <p className="text-slate-500">{event.details}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* SECTION 5: BUYER MATCHES */}
          {matches && matches.length > 0 && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/10 overflow-hidden">
              <button 
                onClick={() => toggleSection("matches")}
                className="w-full px-6 py-4 bg-slate-900/40 border-b border-slate-800/80 flex items-center justify-between"
              >
                <div className="flex items-center gap-2 font-bold text-slate-200">
                  <CheckCircle className="w-4 h-4 text-teal-400" />
                  AI Best Owner Recommendation Matching
                </div>
                {expandedSections.matches ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
              </button>

              {expandedSections.matches && (
                <div className="p-6 space-y-6">
                  <div className="grid grid-cols-1 gap-4">
                    {matches.map((match: any, i: number) => (
                      <div key={i} className="p-4 rounded-xl border border-slate-800 bg-slate-950/20 hover:bg-slate-950/40 transition-all space-y-3">
                        <div className="flex justify-between items-start flex-wrap gap-2">
                          <div>
                            <h4 className="font-bold text-slate-200 text-sm">{match.customer_name}</h4>
                            <div className="flex flex-wrap gap-1.5 mt-1.5">
                              {match.match_signals.map((sig: string, sIdx: number) => (
                                <span key={sIdx} className="text-[9px] font-extrabold uppercase px-2 py-0.5 rounded bg-teal-500/10 text-teal-400 border border-teal-500/20">
                                  {sig.replace(/_/g, " ")}
                                </span>
                              ))}
                            </div>
                          </div>
                          
                          <div className="text-right">
                            <span className="text-xs text-slate-500">Matching weight</span>
                            <p className="text-lg font-black text-teal-400 font-mono">
                              {match.match_score.toFixed(0)}%
                            </p>
                          </div>
                        </div>

                        {/* Recommendation narrative */}
                        <p className="text-xs text-slate-400 bg-slate-950/50 p-2.5 rounded-lg border border-slate-800/60 leading-relaxed italic">
                          "{match.recommendation}"
                        </p>

                        {/* Breakdown */}
                        {match.score_breakdown && (
                          <div className="grid grid-cols-2 md:grid-cols-7 gap-2 pt-2 border-t border-slate-900/60 text-[9px] font-mono text-slate-500">
                            <div>
                              <span>Similarity</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.product_similarity || 0).toFixed(0)}%</p>
                            </div>
                            <div>
                              <span>Budget</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.budget_compatibility || 0).toFixed(0)}%</p>
                            </div>
                            <div>
                              <span>Wishlist</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.wishlist_interest || 0).toFixed(0)}%</p>
                            </div>
                            <div>
                              <span>Cart recover</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.cart_abandonment || 0).toFixed(0)}%</p>
                            </div>
                            <div>
                              <span>Engage</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.engagement || 0).toFixed(0)}%</p>
                            </div>
                            <div>
                              <span>Review</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.review_preference || 0).toFixed(0)}%</p>
                            </div>
                            <div>
                              <span>Filters</span>
                              <p className="font-bold text-slate-300">{(match.score_breakdown.filter_preference || 0).toFixed(0)}%</p>
                            </div>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* SECTION 6: TRANSPARENCY REPORT */}
          {report && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/10 overflow-hidden">
              <button 
                onClick={() => toggleSection("report")}
                className="w-full px-6 py-4 bg-slate-900/40 border-b border-slate-800/80 flex items-center justify-between"
              >
                <div className="flex items-center gap-2 font-bold text-slate-200">
                  <CheckCircle className="w-4 h-4 text-emerald-400" />
                  Buyer-Facing Transparency Report Summary
                </div>
                {expandedSections.report ? <ChevronUp className="w-4 h-4 text-slate-500" /> : <ChevronDown className="w-4 h-4 text-slate-500" />}
              </button>

              {expandedSections.report && (
                <div className="p-6 space-y-6">
                  {/* Verified Reason */}
                  {report.return_reason && (
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-center">
                      <div className="md:col-span-1 border border-slate-800 bg-slate-950/40 rounded-xl p-4 text-center space-y-1">
                        <span className="text-xs text-slate-500 uppercase font-bold">Reason Verification</span>
                        <p className="text-2xl font-extrabold font-mono text-emerald-400">
                          {report.return_reason.consistency_score}%
                        </p>
                        <span className={`text-[10px] font-extrabold uppercase ${report.return_reason.verified ? "text-emerald-500" : "text-rose-500"}`}>
                          {report.return_reason.verified ? "Verified Accurate" : "Discrepancy Spot"}
                        </span>
                      </div>

                      <div className="md:col-span-2 space-y-1">
                        <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">AI Assessment Details</span>
                        <p className="text-xs text-slate-300 leading-relaxed bg-slate-950/30 p-3 rounded-xl border border-slate-900">
                          {report.return_reason.ai_assessment}
                        </p>
                      </div>
                    </div>
                  )}

                  {/* Summary items */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs text-slate-300">
                    <div className="space-y-1.5">
                      <h4 className="font-bold text-slate-400 uppercase tracking-wider">Grading Narrative</h4>
                      <p className="leading-relaxed bg-slate-950/20 p-3.5 rounded-xl border border-slate-900">{report.grading_summary}</p>
                    </div>
                    <div className="space-y-1.5">
                      <h4 className="font-bold text-slate-400 uppercase tracking-wider">CIE Evaluation Narrative</h4>
                      <p className="leading-relaxed bg-slate-950/20 p-3.5 rounded-xl border border-slate-900">{report.decision_explanation}</p>
                    </div>
                  </div>

                  {/* Buyer Decision Support */}
                  {report.buyer_decision_support && (
                    <div className="space-y-4 pt-4 border-t border-slate-900">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Buyer Decision Support Info</h4>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div className="p-3.5 rounded-xl bg-emerald-500/5 border border-emerald-500/10 space-y-2">
                          <span className="text-xs font-bold text-emerald-400">Value Proposition (Pros)</span>
                          <ul className="list-disc pl-4 space-y-1 text-xs text-slate-300">
                            {report.buyer_decision_support.pros.map((pro: string, idx: number) => (
                              <li key={idx}>{pro}</li>
                            ))}
                          </ul>
                        </div>
                        <div className="p-3.5 rounded-xl bg-rose-500/5 border border-rose-500/10 space-y-2">
                          <span className="text-xs font-bold text-rose-400">Noted Disadvantages (Cons)</span>
                          <ul className="list-disc pl-4 space-y-1 text-xs text-slate-300">
                            {report.buyer_decision_support.cons.map((con: string, idx: number) => (
                              <li key={idx}>{con}</li>
                            ))}
                          </ul>
                        </div>
                      </div>

                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
                        <div className="p-3 rounded-xl border border-slate-800 bg-slate-950/40">
                          <span className="text-[10px] text-slate-500 font-bold uppercase block">New price</span>
                          <p className="text-sm font-bold font-mono text-slate-200 mt-0.5">
                            ${(report.buyer_decision_support.comparable_new_price / 100).toFixed(2)}
                          </p>
                        </div>
                        <div className="p-3 rounded-xl border border-slate-800 bg-slate-950/40">
                          <span className="text-[10px] text-slate-500 font-bold uppercase block">Buyer Savings</span>
                          <p className="text-sm font-bold font-mono text-emerald-400 mt-0.5">
                            {report.buyer_decision_support.savings_percentage}% Off
                          </p>
                        </div>
                        <div className="p-3 rounded-xl border border-slate-800 bg-slate-950/40">
                          <span className="text-[10px] text-slate-500 font-bold uppercase block">Warranty</span>
                          <p className="text-xs font-bold text-slate-200 mt-0.5 truncate">
                            {report.buyer_decision_support.warranty_info}
                          </p>
                        </div>
                        <div className="p-3 rounded-xl border border-slate-800 bg-slate-950/40">
                          <span className="text-[10px] text-slate-500 font-bold uppercase block">Return policy</span>
                          <p className="text-xs font-bold text-slate-200 mt-0.5 truncate">
                            {report.buyer_decision_support.return_policy}
                          </p>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Report Download */}
                  <div className="flex justify-end pt-3">
                    <a
                      href={`http://localhost:8000/api/reports/${report.id}/download`}
                      className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 font-bold hover:scale-[1.01] active:scale-95 transition-all shadow-md"
                      download
                    >
                      <Download className="w-5 h-5" />
                      Download Transparency PDF/HTML
                    </a>
                  </div>

                </div>
              )}
            </div>
          )}

        </div>

        {/* Right side: Source Request Details */}
        <div className="lg:col-span-4 space-y-6">
          
          {/* Stated Return Details Card */}
          <div className="rounded-2xl border border-slate-800 bg-[#0c1222] p-6 space-y-6">
            <h2 className="text-lg font-bold text-slate-200 border-b border-slate-800 pb-3 flex items-center gap-2">
              <Info className="w-5 h-5 text-emerald-400" />
              Source Request Details
            </h2>

            {/* Product description card */}
            {product && (
              <div className="space-y-4">
                <div className="flex gap-4">
                  {/* Image Placeholder */}
                  <div className="w-16 h-16 rounded-xl bg-slate-950 border border-slate-800/80 flex items-center justify-center text-slate-600 shrink-0 overflow-hidden font-bold">
                    {product.name.slice(0, 2).toUpperCase()}
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-slate-200 line-clamp-1">{product.name}</h3>
                    <p className="text-xs text-slate-400 font-semibold">{product.brand} &bull; <span className="capitalize">{product.category}</span></p>
                    <p className="text-xs font-mono font-bold text-emerald-400 mt-1">${(product.original_price / 100).toFixed(2)} retail</p>
                  </div>
                </div>

                <div className="text-xs text-slate-400 bg-slate-950/40 p-3 rounded-xl border border-slate-900 leading-relaxed">
                  {product.description}
                </div>
              </div>
            )}

            {/* Claim details */}
            <div className="space-y-3.5 pt-4 border-t border-slate-900 text-xs">
              <div className="space-y-1">
                <span className="text-[10px] uppercase font-bold text-slate-500">Claim category</span>
                <p className="font-bold text-slate-300 capitalize">{reason_category.replace(/_/g, " ")}</p>
              </div>

              <div className="space-y-1">
                <span className="text-[10px] uppercase font-bold text-slate-500">Stated Return Reason</span>
                <p className="text-slate-400 leading-relaxed bg-slate-950/40 p-3 rounded-xl border border-slate-900 italic">
                  "{reason}"
                </p>
              </div>
            </div>

            {/* Upload Gallery */}
            {media_urls && media_urls.length > 0 && (
              <div className="space-y-2.5 pt-4 border-t border-slate-900">
                <span className="text-[10px] uppercase font-bold text-slate-500 block">Uploaded Media Files</span>
                <div className="grid grid-cols-4 gap-2">
                  {media_urls.map((url: string, index: number) => {
                    const localUrl = `http://localhost:8000/${url}`;
                    return (
                      <div key={index} className="aspect-square rounded-lg border border-slate-800 bg-slate-950/40 overflow-hidden relative group">
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img 
                          src={localUrl} 
                          alt={`Submission ${index + 1}`}
                          className="w-full h-full object-cover group-hover:scale-110 transition-transform duration-300"
                        />
                      </div>
                    );
                  })}
                </div>

                {video_url && (
                  <div className="mt-3 p-3 rounded-xl border border-slate-800 bg-slate-950/40 flex items-center justify-between text-xs text-slate-400">
                    <span className="font-bold text-slate-300 flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-emerald-400" />
                      Reference video attached
                    </span>
                    <a 
                      href={`http://localhost:8000/${video_url}`} 
                      target="_blank" 
                      rel="noreferrer"
                      className="text-emerald-400 font-bold hover:underline"
                    >
                      Play video
                    </a>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
