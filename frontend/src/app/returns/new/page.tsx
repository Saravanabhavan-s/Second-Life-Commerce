"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { 
  ArrowRight, 
  Upload, 
  X, 
  Image as ImageIcon, 
  Video, 
  User as UserIcon, 
  ShoppingBag, 
  FileText, 
  HelpCircle,
  AlertCircle,
  CheckCircle2
} from "lucide-react";
import { fetchProducts, fetchUsers, submitReturn } from "../../../lib/api";
import { Product } from "../../../types";

export default function NewReturn() {
  const router = useRouter();
  
  // Data loading states
  const [products, setProducts] = useState<Product[]>([]);
  const [users, setUsers] = useState<{ id: string; name: string; email: string }[]>([]);
  const [loadingData, setLoadingData] = useState(true);
  const [dataError, setDataError] = useState<string | null>(null);

  // Form states
  const [productId, setProductId] = useState("");
  const [userId, setUserId] = useState("");
  const [reasonCategory, setReasonCategory] = useState("defective");
  const [reason, setReason] = useState("");
  const [images, setImages] = useState<File[]>([]);
  const [video, setVideo] = useState<File | null>(null);
  
  // UI states
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  // Fetch products and users on mount
  useEffect(() => {
    async function loadFormSources() {
      try {
        const [prodList, userList] = await Promise.all([fetchProducts(), fetchUsers()]);
        setProducts(prodList);
        setUsers(userList);
        if (prodList.length > 0) setProductId(prodList[0].id);
        if (userList.length > 0) setUserId(userList[0].id);
      } catch (err: any) {
        console.error(err);
        setDataError("Failed to fetch initial dropdown data from backend.");
      } finally {
        setLoadingData(false);
      }
    }
    loadFormSources();
  }, []);

  // Image handling
  const handleImageChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files) return;
    const filesArray = Array.from(e.target.files);
    
    // Check total count (max 5)
    if (images.length + filesArray.length > 5) {
      setError("A maximum of 5 images are allowed.");
      return;
    }

    // Check sizes and types
    for (const file of filesArray) {
      if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
        setError("Only JPEG, PNG, and WebP images are allowed.");
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        setError(`Image ${file.name} exceeds the 10MB limit.`);
        return;
      }
    }

    setError(null);
    setImages(prev => [...prev, ...filesArray]);
  };

  const removeImage = (index: number) => {
    setImages(prev => prev.filter((_, i) => i !== index));
  };

  // Video handling
  const handleVideoChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!e.target.files || e.target.files.length === 0) return;
    const file = e.target.files[0];

    // Check size and type
    if (!["video/mp4", "video/webm"].includes(file.type)) {
      setError("Only MP4 and WebM videos are allowed.");
      return;
    }
    if (file.size > 100 * 1024 * 1024) {
      setError("Video size exceeds the 100MB limit.");
      return;
    }

    setError(null);
    setVideo(file);
  };

  const removeVideo = () => {
    setVideo(null);
  };

  // Submit handler
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(false);

    // Manual validations
    if (!productId) {
      setError("Please select a product.");
      return;
    }
    if (!userId) {
      setError("Please select a user.");
      return;
    }
    if (reason.trim().length < 50) {
      setError("Reason description must be at least 50 characters long.");
      return;
    }
    if (images.length === 0) {
      setError("At least 1 product image is required.");
      return;
    }

    setSubmitting(true);

    try {
      const formData = new FormData();
      formData.append("product_id", productId);
      formData.append("user_id", userId);
      formData.append("reason_category", reasonCategory);
      formData.append("reason", reason);
      
      images.forEach(image => {
        formData.append("images", image);
      });

      if (video) {
        formData.append("video", video);
      }

      const res = await submitReturn(formData);
      setSuccess(true);
      
      // Navigate to returns pipeline view
      setTimeout(() => {
        router.push(`/returns/${res.id}`);
      }, 1500);

    } catch (err: any) {
      console.error(err);
      setError(err.message || "Failed to submit return request. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loadingData) {
    return (
      <div className="py-20 text-center space-y-4">
        <div className="w-12 h-12 border-4 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto" />
        <p className="text-slate-400">Loading form setup data...</p>
      </div>
    );
  }

  if (dataError) {
    return (
      <div className="max-w-2xl mx-auto py-12 px-6 rounded-2xl border border-rose-500/20 bg-rose-500/5 text-center space-y-4">
        <AlertCircle className="w-12 h-12 text-rose-400 mx-auto" />
        <h3 className="text-xl font-bold text-slate-100">Initialization Error</h3>
        <p className="text-slate-400">{dataError}</p>
        <button 
          onClick={() => window.location.reload()}
          className="px-6 py-2 rounded-xl bg-slate-800 text-slate-200 border border-slate-700 hover:bg-slate-700/80 transition-all text-sm font-semibold"
        >
          Retry Loading
        </button>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start max-w-7xl mx-auto">
      {/* Form Area */}
      <div className="lg:col-span-7 space-y-6">
        <div className="space-y-2">
          <h1 className="text-3xl font-extrabold tracking-tight text-slate-100">
            Start Circular AI Pipeline
          </h1>
          <p className="text-slate-400">
            Submit a new return request with media files to trigger dynamic circular grading and matches.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6 rounded-2xl border border-slate-800/80 bg-slate-900/20 p-6 md:p-8 backdrop-blur-md shadow-2xl">
          {error && (
            <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 flex items-start gap-3 text-rose-400 animate-shake">
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <div>
                <h4 className="font-bold text-sm">Submission Error</h4>
                <p className="text-xs opacity-90">{error}</p>
              </div>
            </div>
          )}

          {success && (
            <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-4 flex items-start gap-3 text-emerald-400">
              <CheckCircle2 className="w-5 h-5 shrink-0 mt-0.5 animate-bounce" />
              <div>
                <h4 className="font-bold text-sm">Return Request Registered</h4>
                <p className="text-xs opacity-90">Success! Redirecting you to the processing pipeline...</p>
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* User Dropdown */}
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <UserIcon className="w-3.5 h-3.5" />
                Customer Account
              </label>
              <select
                value={userId}
                onChange={e => setUserId(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-3 text-slate-200 outline-none focus:border-emerald-500/50 focus:ring-2 focus:ring-emerald-500/10 transition-all text-sm appearance-none cursor-pointer"
              >
                {users.map(u => (
                  <option key={u.id} value={u.id}>
                    {u.name} ({u.email})
                  </option>
                ))}
              </select>
            </div>

            {/* Product Dropdown */}
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <ShoppingBag className="w-3.5 h-3.5" />
                Product Item
              </label>
              <select
                value={productId}
                onChange={e => setProductId(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-3 text-slate-200 outline-none focus:border-emerald-500/50 focus:ring-2 focus:ring-emerald-500/10 transition-all text-sm appearance-none cursor-pointer"
              >
                {products.map(p => (
                  <option key={p.id} value={p.id}>
                    {p.name} - ${(p.originalPrice / 100).toFixed(2)}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Category selection */}
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <HelpCircle className="w-3.5 h-3.5" />
                Reason Category
              </label>
              <select
                value={reasonCategory}
                onChange={e => setReasonCategory(e.target.value)}
                required
                className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-3 text-slate-200 outline-none focus:border-emerald-500/50 focus:ring-2 focus:ring-emerald-500/10 transition-all text-sm appearance-none cursor-pointer"
              >
                <option value="defective">Defective / Damaged</option>
                <option value="not_as_described">Not as Described</option>
                <option value="changed_mind">Changed Mind</option>
                <option value="wrong_item">Wrong Item Sent</option>
                <option value="better_price_found">Better Price Found</option>
                <option value="no_longer_needed">No Longer Needed</option>
              </select>
            </div>

            {/* Price reference display */}
            <div className="space-y-2">
              <span className="text-xs font-bold uppercase tracking-wider text-slate-400 block">
                Original Price Ref
              </span>
              <div className="w-full rounded-xl border border-slate-800/80 bg-slate-950/40 px-4 py-3 text-slate-400 text-sm font-semibold flex items-center justify-between">
                <span>Original retail price</span>
                <span className="font-mono text-slate-200">
                  {productId ? `$${((products.find(p => p.id === productId)?.originalPrice || 0) / 100).toFixed(2)}` : "—"}
                </span>
              </div>
            </div>
          </div>

          {/* Reason Text */}
          <div className="space-y-2">
            <div className="flex justify-between items-center text-xs font-bold uppercase tracking-wider text-slate-400">
              <label className="flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5" />
                Explain Return Reason
              </label>
              <span className={reason.length >= 50 ? "text-emerald-400" : "text-rose-400 font-mono"}>
                {reason.length}/50 chars min
              </span>
            </div>
            <textarea
              value={reason}
              onChange={e => setReason(e.target.value)}
              placeholder="Explain the item condition, why you are returning it, and any issues in detail (minimum 50 characters required for AI analysis)..."
              required
              rows={4}
              className="w-full rounded-xl border border-slate-800 bg-slate-950 px-4 py-3 text-slate-200 outline-none focus:border-emerald-500/50 focus:ring-2 focus:ring-emerald-500/10 transition-all text-sm placeholder:text-slate-600 resize-none leading-relaxed"
            />
          </div>

          {/* Upload Dropzones */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Images Upload */}
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <ImageIcon className="w-3.5 h-3.5" />
                Product Images (1 to 5)
              </label>
              
              <div className="relative border-2 border-dashed border-slate-800 hover:border-emerald-500/30 rounded-xl bg-slate-950/30 hover:bg-slate-950/50 transition-all cursor-pointer flex flex-col items-center justify-center py-6 px-4 group">
                <input 
                  type="file" 
                  multiple 
                  accept="image/jpeg,image/png,image/webp" 
                  onChange={handleImageChange}
                  className="absolute inset-0 opacity-0 cursor-pointer"
                  disabled={images.length >= 5}
                />
                <Upload className="w-8 h-8 text-slate-500 group-hover:text-emerald-400 transition-colors mb-2" />
                <span className="text-xs font-semibold text-slate-300">Click or drag images</span>
                <span className="text-[10px] text-slate-500 mt-1">JPEG, PNG, WebP (Max 10MB each)</span>
              </div>

              {images.length > 0 && (
                <div className="grid grid-cols-5 gap-2 mt-3">
                  {images.map((img, i) => (
                    <div key={i} className="relative group rounded-lg overflow-hidden aspect-square border border-slate-800">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img 
                        src={URL.createObjectURL(img)} 
                        alt="Preview" 
                        className="w-full h-full object-cover"
                      />
                      <button
                        type="button"
                        onClick={() => removeImage(i)}
                        className="absolute inset-0 bg-slate-950/60 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity"
                      >
                        <X className="w-4 h-4 text-rose-400 hover:scale-110 transition-transform" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Video Upload */}
            <div className="space-y-2">
              <label className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                <Video className="w-3.5 h-3.5" />
                Product Video (Optional)
              </label>

              {!video ? (
                <div className="relative border-2 border-dashed border-slate-800 hover:border-emerald-500/30 rounded-xl bg-slate-950/30 hover:bg-slate-950/50 transition-all cursor-pointer flex flex-col items-center justify-center py-6 px-4 group">
                  <input 
                    type="file" 
                    accept="video/mp4,video/webm" 
                    onChange={handleVideoChange}
                    className="absolute inset-0 opacity-0 cursor-pointer"
                  />
                  <Upload className="w-8 h-8 text-slate-500 group-hover:text-emerald-400 transition-colors mb-2" />
                  <span className="text-xs font-semibold text-slate-300">Click or drag video</span>
                  <span className="text-[10px] text-slate-500 mt-1">MP4, WebM (Max 100MB)</span>
                </div>
              ) : (
                <div className="flex items-center justify-between p-3.5 rounded-xl border border-slate-800 bg-slate-950/40">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-9 h-9 rounded-lg bg-emerald-500/10 text-emerald-400 flex items-center justify-center shrink-0 border border-emerald-500/20">
                      <Video className="w-5 h-5" />
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-bold text-slate-200 truncate">{video.name}</p>
                      <p className="text-[10px] text-slate-500">{(video.size / 1024 / 1024).toFixed(1)} MB</p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={removeVideo}
                    className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-slate-800/50 transition-all"
                  >
                    <X className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting || reason.trim().length < 50 || images.length === 0}
            className="w-full flex items-center justify-center gap-2 py-3.5 rounded-xl font-bold bg-gradient-to-r from-emerald-500 to-teal-400 text-slate-950 hover:scale-[1.01] active:scale-95 transition-all shadow-lg shadow-emerald-500/20 disabled:from-slate-800 disabled:to-slate-800 disabled:text-slate-500 disabled:cursor-not-allowed disabled:shadow-none"
          >
            {submitting ? (
              <>
                <div className="w-5 h-5 border-2 border-slate-950 border-t-transparent rounded-full animate-spin" />
                Creating Pipeline Request...
              </>
            ) : (
              <>
                Submit & Initiate AI Grading
                <ArrowRight className="w-5 h-5" />
              </>
            )}
          </button>
        </form>
      </div>

      {/* Info Sidebar */}
      <div className="lg:col-span-5 space-y-6 lg:mt-9">
        <div className="rounded-2xl border border-slate-800 bg-[#0c1222] p-6 space-y-6">
          <h2 className="text-lg font-bold text-slate-200 border-b border-slate-800 pb-3 flex items-center gap-2">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
            Circular AI Pipeline Nodes
          </h2>

          <div className="space-y-4">
            <div className="flex gap-4">
              <div className="w-8 h-8 rounded-lg bg-blue-500/10 text-blue-400 flex items-center justify-center font-bold border border-blue-500/20 shrink-0 text-sm">
                1
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-bold text-slate-200">Media Quality Gate</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  FastAPI validation rejects shaky, blurry, or misaligned media. Score must exceed 70/100 to proceed to AI grading.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="w-8 h-8 rounded-lg bg-orange-500/10 text-orange-400 flex items-center justify-center font-bold border border-orange-500/20 shrink-0 text-sm">
                2
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-bold text-slate-200">AI Condition Grading</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Gemini Vision reviews upload images and video to assign standard grades A, B, C, or D, list specific defects, and estimate repair cost.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="w-8 h-8 rounded-lg bg-purple-500/10 text-purple-400 flex items-center justify-center font-bold border border-purple-500/20 shrink-0 text-sm">
                3
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-bold text-slate-200">Circular Intelligence decision</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  CIE decides whether to resell, refurbish & resell, donate, or recycle the product to optimize financial recovery and environmental metrics.
                </p>
              </div>
            </div>

            <div className="flex gap-4">
              <div className="w-8 h-8 rounded-lg bg-cyan-500/10 text-cyan-400 flex items-center justify-center font-bold border border-cyan-500/20 shrink-0 text-sm">
                4
              </div>
              <div className="space-y-1">
                <h3 className="text-sm font-bold text-slate-200">Product Passport & Match</h3>
                <p className="text-xs text-slate-400 leading-relaxed">
                  Generates a transparent digital ledger/passport. Compiles 7-signal compatibility matching against synthetic buyers with embeddings.
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/10 p-5 space-y-3.5 text-xs text-slate-400">
          <div className="flex items-center gap-2 font-bold text-slate-300">
            <AlertCircle className="w-4 h-4 text-emerald-400" />
            Submission Guidelines:
          </div>
          <ul className="list-disc pl-4 space-y-1.5 text-[11px] leading-relaxed">
            <li>Stated reason must be descriptive (at least 50 characters).</li>
            <li>Upload 1 to 5 photos showing the item from multiple sides.</li>
            <li>Video is optional but adds a 5-point quality bonus if valid.</li>
            <li>All product prices and transactions are handled in integers (cents).</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
