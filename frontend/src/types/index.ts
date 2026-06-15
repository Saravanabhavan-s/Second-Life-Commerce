// Return types
export interface ReturnSubmission {
  productId: string;
  reason: string;
  reasonCategory: ReturnReasonCategory;
  images: File[];
  video?: File;
}

export interface ReturnRequest {
  id: string;
  product_id: string;
  product_name?: string;
  user_id: string;
  reason: string;
  reason_category: ReturnReasonCategory;
  status: ReturnStatus;
  media_urls: string[];
  video_url?: string;
  quality_score?: number;
  created_at: string;
  updated_at: string;
}

export type ReturnStatus =
  | "submitted"
  | "validating_media"
  | "media_rejected"
  | "grading"
  | "graded"
  | "evaluating"
  | "evaluated"
  | "passport_created"
  | "matched"
  | "completed";

export type ReturnReasonCategory =
  | "defective"
  | "not_as_described"
  | "changed_mind"
  | "wrong_item"
  | "better_price_found"
  | "no_longer_needed";

// Media Quality types
export interface MediaQualityResult {
  valid: boolean;
  qualityScore: number;
  issues: QualityIssue[];
  requiredActions: string[];
}

export interface QualityIssue {
  type: QualityIssueType;
  severity: "low" | "medium" | "high";
  description: string;
  affectedMedia: string;
}

export type QualityIssueType =
  | "blur"
  | "low_lighting"
  | "overexposure"
  | "product_not_visible"
  | "missing_angles"
  | "multiple_products"
  | "shaky_video"
  | "insufficient_duration";

// Grading types
export interface GradingResult {
  grade: ProductGrade;
  confidence: number;
  defects: Defect[];
  refurbishmentNeeded: string[];
  estimatedRefurbCost: number;
}

export type ProductGrade = "A" | "B" | "C" | "D";

export interface Defect {
  type: string;
  location: string;
  severity: "minor" | "moderate" | "major";
  description: string;
}

// CIE types
export interface CIEDecision {
  decision: SecondLifePath;
  confidence: number;
  reasoning: string[];
  expectedRecovery: number;
  co2Saved: number;
  sustainabilityImpact: SustainabilityMetrics;
}

export type SecondLifePath = "RESELL" | "REFURBISH_RESELL" | "DONATE" | "RECYCLE";

export interface SustainabilityMetrics {
  co2Saved: number;
  waterSaved: number;
  wasteDiverted: number;
  circularityScore: number;
}

export type ProductCategory =
  | "electronics"
  | "footwear"
  | "clothing"
  | "accessories"
  | "home_appliances";

// Product Passport types
export interface ProductPassport {
  id: string;
  returnRequestId: string;
  productId: string;
  trustScore: number;
  grade: ProductGrade;
  aiDecision: SecondLifePath;
  refurbishmentActions: string[];
  sustainabilityImpact: SustainabilityMetrics;
  timeline: PassportEvent[];
  returnHistory: ReturnHistoryEntry[];
  inspectionHistory: InspectionEntry[];
  createdAt: string;
}

export interface PassportEvent {
  timestamp: string;
  event: string;
  details: string;
}

export interface ReturnHistoryEntry {
  date: string;
  reason: string;
  outcome: string;
}

export interface InspectionEntry {
  date: string;
  inspector: string;
  findings: string;
  passed: boolean;
}

export interface TrustScoreBreakdown {
  conditionConfidence: number;
  refurbishmentQuality: number;
  categoryReliability: number;
  aiConfidence: number;
  total: number;
}

// Matching types
export interface CustomerProfile {
  id: string;
  name: string;
  budgetRange: { min: number; max: number };
  purchaseHistory: PurchaseEntry[];
  wishlist: string[];
  cartActivity: CartItem[];
  browsingHistory: BrowseEntry[];
  brandPreferences: string[];
  categoryAffinities: Record<string, number>;
  ratingPreferences: { min: number; preferred: number };
  qualityPreferences: ProductGrade[];
  filterUsageHistory: FilterUsage[];
  savedProducts: string[];
  sharedProducts: string[];
}

export interface PurchaseEntry {
  productId: string;
  productName: string;
  category: string;
  price: number;
  date: string;
}

export interface CartItem {
  productId: string;
  productName: string;
  addedAt: string;
  removed: boolean;
  purchasedLater: boolean;
}

export interface BrowseEntry {
  productId: string;
  productName: string;
  viewCount: number;
  lastViewed: string;
}

export interface FilterUsage {
  filterType: string;
  values: string[];
  frequency: number;
}

export interface BuyerMatch {
  customerId: string;
  customerName: string;
  matchScore: number;
  scoreBreakdown: MatchScoreBreakdown;
  matchSignals: MatchSignal[];
  recommendation: string;
}

export interface MatchScoreBreakdown {
  productSimilarity: number;
  budgetCompatibility: number;
  wishlistInterest: number;
  cartAbandonment: number;
  engagement: number;
  reviewPreference: number;
  filterPreference: number;
  total: number;
}

export type MatchSignal =
  | "budget_based"
  | "review_oriented"
  | "quality_focused"
  | "filter_based"
  | "engagement_based"
  | "cart_abandonment_recovery"
  | "previously_interested";

// Transparency types
export interface TransparencyReport {
  id: string;
  returnRequestId: string;
  productPassportId: string;
  returnStateGallery: string[];
  returnReason: VerifiedReason;
  gradingSummary: string;
  decisionExplanation: string;
  trustScoreExplainability: TrustScoreBreakdown;
  buyerDecisionSupport: DecisionSupportData;
  generatedAt: string;
  downloadUrl: string;
}

export interface VerifiedReason {
  original: string;
  verified: boolean;
  aiAssessment: string;
  consistencyScore: number;
}

export interface DecisionSupportData {
  pros: string[];
  cons: string[];
  comparableNewPrice: number;
  savingsPercentage: number;
  warrantyInfo: string;
  returnPolicy: string;
}

// Product type
export interface Product {
  id: string;
  name: string;
  category: ProductCategory;
  brand: string;
  originalPrice: number;
  description: string;
  specifications: Record<string, string>;
  imageUrl: string;
  createdAt: string;
}
