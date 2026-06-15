# Design Document: Second Life Commerce — AI Circular Commerce Intelligence System

## Overview

Second Life Commerce is an AI-powered Circular Commerce Intelligence System that prevents unnecessary waste by intelligently grading returned products, determining their optimal second-life path, creating trust through transparent product passports, and proactively connecting products with their next best owner.

The system follows a linear pipeline: a customer initiates a return → uploads media → AI validates media quality → Gemini Vision grades the product condition → the Circular Intelligence Engine determines the optimal recovery path → a Product Passport is generated for transparency → the Next Best Owner AI matches the product to ideal buyers → economic and sustainability impact is displayed.

This is a hackathon MVP built with Next.js 14 + TypeScript on the frontend, FastAPI + SQLAlchemy + PostgreSQL on the backend, and Google Gemini 2.0 Flash for all AI capabilities (vision grading, text analysis, embeddings). The architecture is intentionally simple — monolithic backend, single database, local file storage — optimized for demo-ability rather than scale.

## Architecture

```mermaid
graph TD
    subgraph Frontend ["Frontend (Next.js 14 + TypeScript)"]
        HP[Home Page]
        RSP[Return Submission Page]
        GRP[AI Grading Results Page]
        CIP[Circular Intelligence Decision Page]
        PPP[Product Passport Page]
        TRP[Transparency Report Page]
        NBOP[Next Best Owner Page]
    end

    subgraph Backend ["Backend (FastAPI + Python)"]
        API[FastAPI Router Layer]
        RS[Return Service]
        MQV[Media Quality Validator]
        PG[Product Grader]
        CIE[Circular Intelligence Engine]
        PPG[Product Passport Generator]
        NBO[Next Best Owner Matcher]
        TRG[Transparency Report Generator]
    end

    subgraph AI ["AI Layer (Gemini 2.0 Flash)"]
        GV[Gemini Vision API]
        GT[Gemini Text API]
        GE[text-embedding-004]
    end

    subgraph Storage ["Storage Layer"]
        PG_DB[(PostgreSQL)]
        FS[Local File Storage]
    end

    Frontend -->|REST API| API
    API --> RS
    API --> MQV
    API --> PG
    API --> CIE
    API --> PPG
    API --> NBO
    API --> TRG

    MQV --> GV
    PG --> GV
    CIE --> GT
    NBO --> GE
    TRG --> GT

    RS --> PG_DB
    RS --> FS
    PPG --> PG_DB
    NBO --> PG_DB
    TRG --> PG_DB
```

## Sequence Diagrams

### Main Demo Flow: Return Submission to Buyer Match

```mermaid
sequenceDiagram
    participant U as Customer
    participant FE as Next.js Frontend
    participant API as FastAPI Backend
    participant GV as Gemini Vision
    participant GT as Gemini Text
    participant GE as Embeddings API
    participant DB as PostgreSQL
    participant FS as File Storage

    U->>FE: Select product & upload media
    FE->>API: POST /api/returns (files + metadata)
    API->>FS: Store uploaded images/video
    API->>DB: Create return_request record
    API-->>FE: Return request created (id)

    FE->>API: POST /api/returns/{id}/validate-media
    API->>GV: Analyze media quality
    GV-->>API: Quality assessment
    API->>DB: Update return with quality score
    API-->>FE: Quality validation result

    alt quality_score >= 70
        FE->>API: POST /api/returns/{id}/grade
        API->>GV: Grade product condition
        GV-->>API: Grade + defects + refurb estimate
        API->>DB: Store grading_result
        API-->>FE: Grading result

        FE->>API: POST /api/returns/{id}/evaluate
        API->>GT: Determine optimal path
        GT-->>API: Decision + reasoning
        API->>DB: Store cie_decision
        API-->>FE: CIE decision

        FE->>API: POST /api/returns/{id}/passport
        API->>DB: Aggregate all data
        API->>DB: Store product_passport
        API-->>FE: Product passport

        FE->>API: GET /api/returns/{id}/matches
        API->>GE: Generate product embedding
        API->>DB: Query customer profiles
        API->>GE: Compare embeddings
        GE-->>API: Similarity scores
        API->>DB: Store matches
        API-->>FE: Top buyer matches

        FE->>API: GET /api/returns/{id}/transparency-report
        API->>GT: Generate report narrative
        API->>DB: Store transparency_report
        API-->>FE: Full transparency report
    else quality_score < 70
        API-->>FE: Quality insufficient + required actions
        FE->>U: Show re-upload instructions
    end
```

### Media Quality Validation Detail

```mermaid
sequenceDiagram
    participant API as FastAPI
    participant GV as Gemini Vision
    participant DB as PostgreSQL

    API->>GV: Send images + video frames
    Note over GV: Check blur, lighting,<br/>exposure, visibility,<br/>coverage, multi-product,<br/>video stability, duration

    GV-->>API: Raw quality assessment
    API->>API: Calculate quality_score
    API->>API: Identify issues & required_actions

    alt quality_score >= 70
        API->>DB: Update status = "validated"
        API-->>API: Continue to grading
    else quality_score < 70
        API->>DB: Update status = "media_rejected"
        API-->>API: Return issues to user
    end
```

## Components and Interfaces

### Component 1: Return Service

**Purpose**: Handles return request creation, file uploads, and orchestrates the processing pipeline.

**Interface**:
```typescript
// Frontend types
interface ReturnSubmission {
  productId: string;
  reason: string;           // min 50 chars
  reasonCategory: ReturnReasonCategory;
  images: File[];           // 1-5 images
  video?: File;             // optional video
}

interface ReturnRequest {
  id: string;
  productId: string;
  userId: string;
  reason: string;
  reasonCategory: ReturnReasonCategory;
  status: ReturnStatus;
  mediaUrls: string[];
  videoUrl?: string;
  qualityScore?: number;
  createdAt: string;
  updatedAt: string;
}

type ReturnStatus =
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

type ReturnReasonCategory =
  | "defective"
  | "not_as_described"
  | "changed_mind"
  | "wrong_item"
  | "better_price_found"
  | "no_longer_needed";
```

**Responsibilities**:
- Accept and validate return submissions
- Store uploaded media files
- Track return request state transitions
- Orchestrate the processing pipeline

### Component 2: Media Quality Validator

**Purpose**: Uses Gemini Vision to verify uploaded media meets quality standards before product grading.

**Interface**:
```typescript
interface MediaQualityResult {
  valid: boolean;
  qualityScore: number;      // 0-100
  issues: QualityIssue[];
  requiredActions: string[];
}

interface QualityIssue {
  type: QualityIssueType;
  severity: "low" | "medium" | "high";
  description: string;
  affectedMedia: string;     // filename or "video"
}

type QualityIssueType =
  | "blur"
  | "low_lighting"
  | "overexposure"
  | "product_not_visible"
  | "missing_angles"
  | "multiple_products"
  | "shaky_video"
  | "insufficient_duration";
```

**Responsibilities**:
- Analyze each uploaded image for quality issues
- Analyze video for stability and duration
- Calculate composite quality score
- Gate the pipeline (block if score < 70)

### Component 3: Product Grader

**Purpose**: Uses Gemini Vision to grade product condition and identify defects.

**Interface**:
```typescript
interface GradingResult {
  grade: ProductGrade;
  confidence: number;           // 0.0 - 1.0
  defects: Defect[];
  refurbishmentNeeded: string[];
  estimatedRefurbCost: number;  // in cents
}

type ProductGrade = "A" | "B" | "C" | "D";

interface Defect {
  type: string;
  location: string;
  severity: "minor" | "moderate" | "major";
  description: string;
}
```

**Responsibilities**:
- Send images/video to Gemini Vision with grading prompt
- Parse and validate AI response
- Calculate confidence score
- Estimate refurbishment cost based on defects

### Component 4: Circular Intelligence Engine

**Purpose**: The hero feature — determines the optimal second-life path for a returned product.

**Interface**:
```typescript
interface CIEInput {
  grade: ProductGrade;
  confidence: number;
  category: ProductCategory;
  originalPrice: number;
  estimatedRefurbCost: number;
}

interface CIEDecision {
  decision: SecondLifePath;
  confidence: number;           // 0-100
  reasoning: string[];
  expectedRecovery: number;     // in cents
  co2Saved: number;             // kg
  sustainabilityImpact: SustainabilityMetrics;
}

type SecondLifePath = "RESELL" | "REFURBISH_RESELL" | "DONATE" | "RECYCLE";

interface SustainabilityMetrics {
  co2Saved: number;
  waterSaved: number;
  wasteDiverted: number;
  circularityScore: number;    // 0-100
}

type ProductCategory =
  | "electronics"
  | "footwear"
  | "clothing"
  | "accessories"
  | "home_appliances";
```

**Responsibilities**:
- Evaluate product grade vs. refurbishment cost
- Determine optimal recovery path
- Calculate expected value recovery
- Estimate sustainability impact
- Provide reasoning chain for transparency

### Component 5: Product Passport Generator

**Purpose**: Creates a comprehensive digital passport for each returned product.

**Interface**:
```typescript
interface ProductPassport {
  id: string;
  returnRequestId: string;
  productId: string;
  trustScore: number;           // 0-100
  grade: ProductGrade;
  aiDecision: SecondLifePath;
  refurbishmentActions: string[];
  sustainabilityImpact: SustainabilityMetrics;
  timeline: PassportEvent[];
  returnHistory: ReturnHistoryEntry[];
  inspectionHistory: InspectionEntry[];
  createdAt: string;
}

interface PassportEvent {
  timestamp: string;
  event: string;
  details: string;
}

// Trust Score = 30% condition_confidence + 30% refurb_quality
//            + 20% category_reliability + 20% ai_confidence
interface TrustScoreBreakdown {
  conditionConfidence: number;   // 0-30
  refurbishmentQuality: number;  // 0-30
  categoryReliability: number;   // 0-20
  aiConfidence: number;          // 0-20
  total: number;                 // 0-100
}
```

**Responsibilities**:
- Aggregate all processing results into a passport
- Calculate trust score with breakdown
- Build product timeline
- Generate inspection history

### Component 6: Next Best Owner Matcher

**Purpose**: Matches second-life products with synthetic customer profiles using multi-signal scoring.

**Interface**:
```typescript
interface CustomerProfile {
  id: string;
  name: string;
  budgetRange: { min: number; max: number };
  purchaseHistory: PurchaseEntry[];
  wishlist: string[];
  cartActivity: CartItem[];
  browsingHistory: BrowseEntry[];
  brandPreferences: string[];
  categoryAffinities: Record<ProductCategory, number>;
  ratingPreferences: { min: number; preferred: number };
  qualityPreferences: ProductGrade[];
  filterUsageHistory: FilterUsage[];
  savedProducts: string[];
  sharedProducts: string[];
}

interface BuyerMatch {
  customerId: string;
  customerName: string;
  matchScore: number;           // 0-100
  scoreBreakdown: MatchScoreBreakdown;
  matchSignals: MatchSignal[];
  recommendation: string;
}

// Match Score = 30% product_similarity + 20% budget_compatibility
//            + 15% wishlist_interest + 10% cart_abandonment
//            + 10% engagement + 10% review_preference + 5% filter_preference
interface MatchScoreBreakdown {
  productSimilarity: number;     // 0-30
  budgetCompatibility: number;   // 0-20
  wishlistInterest: number;      // 0-15
  cartAbandonment: number;       // 0-10
  engagement: number;            // 0-10
  reviewPreference: number;      // 0-10
  filterPreference: number;      // 0-5
  total: number;                 // 0-100
}

type MatchSignal =
  | "budget_based"
  | "review_oriented"
  | "quality_focused"
  | "filter_based"
  | "engagement_based"
  | "cart_abandonment_recovery"
  | "previously_interested";
```

**Responsibilities**:
- Generate 50 synthetic customer profiles (seed data)
- Calculate multi-signal match scores
- Use embeddings for product similarity
- Rank and return top matches with explanations

### Component 7: Transparency Report Generator

**Purpose**: Creates downloadable buyer-facing transparency reports.

**Interface**:
```typescript
interface TransparencyReport {
  id: string;
  returnRequestId: string;
  productPassportId: string;
  returnStateGallery: string[];        // image URLs
  returnReason: VerifiedReason;
  gradingSummary: string;
  decisionExplanation: string;
  trustScoreExplainability: TrustScoreBreakdown;
  buyerDecisionSupport: DecisionSupportData;
  generatedAt: string;
  downloadUrl: string;
}

interface VerifiedReason {
  original: string;
  verified: boolean;
  aiAssessment: string;
  consistencyScore: number;     // 0-100
}

interface DecisionSupportData {
  pros: string[];
  cons: string[];
  comparableNewPrice: number;
  savingsPercentage: number;
  warrantyInfo: string;
  returnPolicy: string;
}
```

**Responsibilities**:
- Compile all evidence into a buyer-facing report
- Verify return reason via Gemini
- Generate human-readable explanations
- Provide buyer decision support data
- Create downloadable PDF/HTML report

## Data Models

### Database Schema

```python
# models.py - SQLAlchemy Models

from sqlalchemy import Column, String, Integer, Float, JSON, ForeignKey, Text, Enum, DateTime
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    budget_min = Column(Integer, nullable=False)        # cents
    budget_max = Column(Integer, nullable=False)        # cents
    purchase_history = Column(JSON, default=[])
    wishlist = Column(JSON, default=[])
    cart_activity = Column(JSON, default=[])
    browsing_history = Column(JSON, default=[])
    brand_preferences = Column(JSON, default=[])
    category_affinities = Column(JSON, default={})
    rating_preferences = Column(JSON, default={})
    quality_preferences = Column(JSON, default=[])
    filter_usage_history = Column(JSON, default=[])
    saved_products = Column(JSON, default=[])
    shared_products = Column(JSON, default=[])
    created_at = Column(DateTime, default=datetime.utcnow)


class Product(Base):
    __tablename__ = "products"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    category = Column(String(50), nullable=False)
    brand = Column(String(100), nullable=False)
    original_price = Column(Integer, nullable=False)    # cents
    description = Column(Text)
    specifications = Column(JSON, default={})
    image_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)


class ReturnRequest(Base):
    __tablename__ = "return_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    reason = Column(Text, nullable=False)               # min 50 chars
    reason_category = Column(String(50), nullable=False)
    status = Column(String(30), default="submitted")
    media_urls = Column(JSON, default=[])
    video_url = Column(String(500))
    quality_score = Column(Float)
    quality_issues = Column(JSON, default=[])
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User")
    product = relationship("Product")


class GradingResult(Base):
    __tablename__ = "grading_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True)
    grade = Column(String(1), nullable=False)           # A, B, C, D
    confidence = Column(Float, nullable=False)
    defects = Column(JSON, default=[])
    refurbishment_needed = Column(JSON, default=[])
    estimated_refurb_cost = Column(Integer, default=0)  # cents
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")


class CIEDecision(Base):
    __tablename__ = "cie_decisions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True)
    decision = Column(String(20), nullable=False)       # RESELL, REFURBISH_RESELL, DONATE, RECYCLE
    confidence = Column(Integer, nullable=False)        # 0-100
    reasoning = Column(JSON, default=[])
    expected_recovery = Column(Integer, default=0)      # cents
    co2_saved = Column(Float, default=0)                # kg
    sustainability_metrics = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")


class ProductPassport(Base):
    __tablename__ = "product_passports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"))
    trust_score = Column(Float, nullable=False)         # 0-100
    trust_score_breakdown = Column(JSON, default={})
    grade = Column(String(1), nullable=False)
    ai_decision = Column(String(20), nullable=False)
    refurbishment_actions = Column(JSON, default=[])
    sustainability_impact = Column(JSON, default={})
    timeline = Column(JSON, default=[])
    return_history = Column(JSON, default=[])
    inspection_history = Column(JSON, default=[])
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")
    product = relationship("Product")


class Match(Base):
    __tablename__ = "matches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(UUID(as_uuid=True), ForeignKey("return_requests.id"))
    customer_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    match_score = Column(Float, nullable=False)         # 0-100
    score_breakdown = Column(JSON, default={})
    match_signals = Column(JSON, default=[])
    recommendation = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")
    customer = relationship("User")


class TransparencyReport(Base):
    __tablename__ = "transparency_reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    return_request_id = Column(UUID(as_uuid=True), ForeignKey("return_requests.id"), unique=True)
    product_passport_id = Column(UUID(as_uuid=True), ForeignKey("product_passports.id"))
    return_state_gallery = Column(JSON, default=[])
    verified_reason = Column(JSON, default={})
    grading_summary = Column(Text)
    decision_explanation = Column(Text)
    trust_explainability = Column(JSON, default={})
    buyer_decision_support = Column(JSON, default={})
    download_url = Column(String(500))
    created_at = Column(DateTime, default=datetime.utcnow)

    return_request = relationship("ReturnRequest")
    product_passport = relationship("ProductPassport")
```

**Validation Rules**:
- `return_requests.reason` must be >= 50 characters
- `grading_results.grade` must be one of A, B, C, D
- `grading_results.confidence` must be between 0.0 and 1.0
- `cie_decisions.confidence` must be between 0 and 100
- `product_passports.trust_score` must be between 0 and 100
- `matches.match_score` must be between 0 and 100
- `media_urls` must contain 1-5 entries
- All prices stored in cents (integer) to avoid floating-point issues

## Algorithmic Pseudocode

### Algorithm 1: Media Quality Validation

```python
async def validate_media_quality(
    images: list[UploadFile],
    video: UploadFile | None
) -> MediaQualityResult:
    """
    Validates uploaded media quality using Gemini Vision.
    
    Preconditions:
        - images is non-empty (1-5 images)
        - each image is a valid image file (JPEG, PNG, WebP)
        - video, if provided, is a valid video file (MP4, WebM)
    
    Postconditions:
        - Returns MediaQualityResult with quality_score 0-100
        - If quality_score >= 70: valid = True
        - If quality_score < 70: valid = False, issues non-empty
        - required_actions contains actionable instructions for user
    """
    issues: list[QualityIssue] = []
    
    # Step 1: Validate each image
    for image in images:
        image_data = await image.read()
        
        prompt = """Analyze this product image for quality issues.
        Check: blur, lighting, exposure, product visibility, 
        multiple products in frame.
        Return JSON: {"blur": 0-100, "lighting": 0-100, 
        "exposure": 0-100, "visibility": 0-100, 
        "multiple_products": boolean, "issues": [...]}"""
        
        assessment = await gemini_vision.analyze(image_data, prompt)
        
        if assessment.blur > 50:
            issues.append(QualityIssue(
                type="blur", severity="high",
                description="Image is too blurry",
                affected_media=image.filename
            ))
        if assessment.lighting < 40:
            issues.append(QualityIssue(
                type="low_lighting", severity="medium",
                description="Insufficient lighting",
                affected_media=image.filename
            ))
        if assessment.visibility < 60:
            issues.append(QualityIssue(
                type="product_not_visible", severity="high",
                description="Product not clearly visible",
                affected_media=image.filename
            ))
    
    # Step 2: Check coverage (all angles present)
    coverage_prompt = """Given these product images, determine if 
    all important angles are covered (front, back, sides, detail shots).
    Return JSON: {"coverage_score": 0-100, "missing_angles": [...]}"""
    
    coverage = await gemini_vision.analyze_batch(images, coverage_prompt)
    if coverage.coverage_score < 60:
        issues.append(QualityIssue(
            type="missing_angles", severity="medium",
            description=f"Missing angles: {coverage.missing_angles}",
            affected_media="all_images"
        ))
    
    # Step 3: Validate video if provided
    if video:
        video_data = await video.read()
        video_assessment = await validate_video(video_data)
        issues.extend(video_assessment.issues)
    
    # Step 4: Calculate composite quality score
    quality_score = calculate_quality_score(issues, len(images), video is not None)
    
    # Step 5: Generate required actions
    required_actions = [
        generate_action(issue) for issue in issues if issue.severity == "high"
    ]
    
    return MediaQualityResult(
        valid=quality_score >= 70,
        quality_score=quality_score,
        issues=issues,
        required_actions=required_actions
    )
```

**Loop Invariants**:
- After processing each image, `issues` contains all quality problems found in processed images so far
- Each issue is associated with the specific media file that caused it

### Algorithm 2: Circular Intelligence Engine Decision

```python
async def evaluate_circular_path(input: CIEInput) -> CIEDecision:
    """
    Determines the optimal second-life path for a returned product.
    
    Preconditions:
        - input.grade is one of A, B, C, D
        - input.confidence is between 0.0 and 1.0
        - input.original_price > 0
        - input.estimated_refurb_cost >= 0
        - input.category is a valid ProductCategory
    
    Postconditions:
        - decision is one of RESELL, REFURBISH_RESELL, DONATE, RECYCLE
        - confidence is between 0 and 100
        - expected_recovery <= input.original_price
        - expected_recovery >= 0
        - co2_saved >= 0
        - reasoning contains at least one entry
    
    Loop Invariants: N/A (no loops in main logic)
    """
    # Step 1: Calculate value recovery potential
    grade_multiplier = {"A": 0.85, "B": 0.65, "C": 0.40, "D": 0.15}
    base_recovery = input.original_price * grade_multiplier[input.grade]
    net_recovery = base_recovery - input.estimated_refurb_cost
    recovery_ratio = net_recovery / input.original_price if input.original_price > 0 else 0
    
    # Step 2: Apply decision rules
    reasoning: list[str] = []
    
    if input.grade == "A" and input.confidence >= 0.85:
        decision = "RESELL"
        reasoning.append("Product in excellent condition with high confidence")
        reasoning.append(f"Expected recovery: {recovery_ratio:.0%} of original price")
        
    elif input.grade in ("A", "B") and recovery_ratio > 0.4:
        decision = "REFURBISH_RESELL"
        reasoning.append(f"Grade {input.grade} with viable refurb economics")
        reasoning.append(f"Refurb cost ({input.estimated_refurb_cost}) justified by recovery ({net_recovery})")
        
    elif input.grade == "C" and recovery_ratio > 0.2:
        decision = "REFURBISH_RESELL"
        reasoning.append("Moderate condition but refurbishment is economically viable")
        
    elif input.grade in ("C", "D") and recovery_ratio <= 0.2:
        if input.grade == "C":
            decision = "DONATE"
            reasoning.append("Product functional but recovery economics unfavorable")
            reasoning.append("Product suitable for donation to extend useful life")
        else:
            decision = "RECYCLE"
            reasoning.append("Product in poor condition, beyond economical repair")
            reasoning.append("Materials can be recovered through recycling")
    else:
        decision = "DONATE"
        reasoning.append("Default path: product still has utility for someone")
    
    # Step 3: Enhance with Gemini reasoning
    gemini_reasoning = await get_gemini_reasoning(input, decision)
    reasoning.extend(gemini_reasoning)
    
    # Step 4: Calculate sustainability impact
    sustainability = calculate_sustainability(
        decision=decision,
        category=input.category,
        original_price=input.original_price
    )
    
    # Step 5: Calculate confidence
    decision_confidence = calculate_decision_confidence(
        input.confidence, recovery_ratio, input.grade
    )
    
    return CIEDecision(
        decision=decision,
        confidence=decision_confidence,
        reasoning=reasoning,
        expected_recovery=max(0, int(net_recovery)),
        co2_saved=sustainability.co2_saved,
        sustainability_impact=sustainability
    )
```

### Algorithm 3: Trust Score Calculation

```python
def calculate_trust_score(
    condition_confidence: float,
    refurbishment_quality: float,
    category_reliability: float,
    ai_confidence: float
) -> TrustScoreBreakdown:
    """
    Calculates product passport trust score.
    
    Preconditions:
        - All inputs are between 0.0 and 1.0
        - condition_confidence comes from grading result
        - refurbishment_quality is 1.0 if no refurb needed, else quality rating
        - category_reliability is historical category success rate
        - ai_confidence is the grading AI confidence
    
    Postconditions:
        - total is between 0 and 100
        - total == sum of all component scores
        - Each component is weighted: 30/30/20/20
    
    Formula:
        Trust = 30% × condition_confidence 
              + 30% × refurbishment_quality
              + 20% × category_reliability
              + 20% × ai_confidence
    """
    condition_score = condition_confidence * 30
    refurb_score = refurbishment_quality * 30
    category_score = category_reliability * 20
    ai_score = ai_confidence * 20
    
    total = condition_score + refurb_score + category_score + ai_score
    
    return TrustScoreBreakdown(
        condition_confidence=round(condition_score, 1),
        refurbishment_quality=round(refurb_score, 1),
        category_reliability=round(category_score, 1),
        ai_confidence=round(ai_score, 1),
        total=round(total, 1)
    )
```

### Algorithm 4: Next Best Owner Matching

```python
async def find_best_owners(
    product: Product,
    grading: GradingResult,
    cie_decision: CIEDecision,
    customers: list[CustomerProfile],
    top_k: int = 10
) -> list[BuyerMatch]:
    """
    Finds the best potential owners for a second-life product.
    
    Preconditions:
        - product is a valid Product with category and price
        - grading contains valid grade and confidence
        - cie_decision contains decision and expected_recovery
        - customers is non-empty (50 synthetic profiles)
        - top_k > 0 and top_k <= len(customers)
    
    Postconditions:
        - Returns list of top_k BuyerMatch objects
        - List is sorted by match_score descending
        - Each match_score is between 0 and 100
        - Each match has at least one match_signal
        - score_breakdown components sum to total
    
    Loop Invariants:
        - After processing each customer, matches contains scored results
          for all customers processed so far
        - All scores are within [0, 100]
    """
    # Step 1: Generate product embedding for similarity comparison
    product_text = f"{product.name} {product.category} {product.brand} {product.description}"
    product_embedding = await generate_embedding(product_text)
    
    # Step 2: Score each customer
    matches: list[BuyerMatch] = []
    second_life_price = cie_decision.expected_recovery
    
    for customer in customers:
        signals: list[MatchSignal] = []
        
        # 2a: Product Similarity (30%)
        customer_text = build_customer_preference_text(customer)
        customer_embedding = await generate_embedding(customer_text)
        similarity = cosine_similarity(product_embedding, customer_embedding)
        product_similarity_score = similarity * 30
        if similarity > 0.6:
            signals.append("previously_interested")
        
        # 2b: Budget Compatibility (20%)
        budget_score = calculate_budget_score(
            second_life_price, customer.budget_range
        ) * 20
        if budget_score > 10:
            signals.append("budget_based")
        
        # 2c: Wishlist Interest (15%)
        wishlist_score = calculate_wishlist_match(
            product, customer.wishlist
        ) * 15
        if wishlist_score > 7:
            signals.append("previously_interested")
        
        # 2d: Cart Abandonment (10%)
        cart_score = calculate_cart_abandonment_match(
            product, customer.cart_activity
        ) * 10
        if cart_score > 5:
            signals.append("cart_abandonment_recovery")
        
        # 2e: Engagement (10%)
        engagement_score = calculate_engagement_score(
            product, customer.browsing_history, customer.saved_products
        ) * 10
        if engagement_score > 5:
            signals.append("engagement_based")
        
        # 2f: Review & Rating Preference (10%)
        review_score = calculate_review_preference_match(
            grading.grade, customer.rating_preferences
        ) * 10
        if review_score > 5:
            signals.append("review_oriented")
        
        # 2g: Filter Preference (5%)
        filter_score = calculate_filter_match(
            product, customer.filter_usage_history
        ) * 5
        if filter_score > 2:
            signals.append("filter_based")
        
        # Quality focus signal
        if grading.grade in customer.quality_preferences:
            signals.append("quality_focused")
        
        total_score = (
            product_similarity_score + budget_score + wishlist_score +
            cart_score + engagement_score + review_score + filter_score
        )
        
        breakdown = MatchScoreBreakdown(
            product_similarity=round(product_similarity_score, 1),
            budget_compatibility=round(budget_score, 1),
            wishlist_interest=round(wishlist_score, 1),
            cart_abandonment=round(cart_score, 1),
            engagement=round(engagement_score, 1),
            review_preference=round(review_score, 1),
            filter_preference=round(filter_score, 1),
            total=round(total_score, 1)
        )
        
        recommendation = await generate_recommendation(
            product, customer, breakdown, signals
        )
        
        matches.append(BuyerMatch(
            customer_id=customer.id,
            customer_name=customer.name,
            match_score=round(total_score, 1),
            score_breakdown=breakdown,
            match_signals=list(set(signals)),
            recommendation=recommendation
        ))
    
    # Step 3: Sort and return top-k
    matches.sort(key=lambda m: m.match_score, reverse=True)
    return matches[:top_k]
```

### Algorithm 5: Return Reason Verification

```python
async def verify_return_reason(
    reason: str,
    reason_category: str,
    grading_result: GradingResult,
    images: list[str]
) -> VerifiedReason:
    """
    Uses Gemini to verify consistency between stated reason and evidence.
    
    Preconditions:
        - reason is >= 50 characters
        - reason_category is a valid ReturnReasonCategory
        - grading_result is available (grading completed)
        - images contains at least 1 URL
    
    Postconditions:
        - verified is True if reason is consistent with evidence
        - consistency_score is between 0 and 100
        - ai_assessment contains Gemini's analysis
    """
    prompt = f"""Analyze the consistency between this return reason and 
    the product grading evidence.
    
    Return Reason: "{reason}"
    Category: {reason_category}
    Product Grade: {grading_result.grade}
    Defects Found: {grading_result.defects}
    
    Assess:
    1. Does the stated reason match the visual evidence?
    2. Are the claimed defects confirmed by grading?
    3. Is the reason category appropriate?
    
    Return JSON: {{
        "consistent": boolean,
        "consistency_score": 0-100,
        "assessment": "detailed explanation"
    }}"""
    
    result = await gemini_text.generate(prompt)
    
    return VerifiedReason(
        original=reason,
        verified=result.consistent,
        ai_assessment=result.assessment,
        consistency_score=result.consistency_score
    )
```

## Key Functions with Formal Specifications

### Function: calculate_quality_score()

```python
def calculate_quality_score(
    issues: list[QualityIssue],
    image_count: int,
    has_video: bool
) -> float:
```

**Preconditions:**
- `issues` is a list (may be empty)
- `image_count` >= 1 and <= 5
- `has_video` is boolean

**Postconditions:**
- Returns float between 0 and 100
- Score of 100 means no issues found
- Each high-severity issue reduces score by 15
- Each medium-severity issue reduces score by 8
- Each low-severity issue reduces score by 3
- Bonus +5 if has_video and no video issues
- Score is clamped to [0, 100]

### Function: calculate_budget_score()

```python
def calculate_budget_score(
    product_price: int,
    budget_range: dict[str, int]
) -> float:
```

**Preconditions:**
- `product_price` > 0
- `budget_range` has keys "min" and "max"
- `budget_range["min"]` <= `budget_range["max"]`
- Both values >= 0

**Postconditions:**
- Returns float between 0.0 and 1.0
- Returns 1.0 if product_price is within budget_range
- Returns 0.0 if product_price > budget_range["max"] * 1.2
- Linear decay between max and max * 1.2
- Returns 0.8 if product_price < budget_range["min"] (under budget is good but may indicate quality concern)

### Function: calculate_sustainability()

```python
def calculate_sustainability(
    decision: str,
    category: str,
    original_price: int
) -> SustainabilityMetrics:
```

**Preconditions:**
- `decision` is one of RESELL, REFURBISH_RESELL, DONATE, RECYCLE
- `category` is a valid ProductCategory
- `original_price` > 0

**Postconditions:**
- `co2_saved` >= 0 (kg CO2 equivalent)
- `water_saved` >= 0 (liters)
- `waste_diverted` >= 0 (kg)
- `circularity_score` between 0 and 100
- RESELL has highest circularity_score
- RECYCLE has lowest circularity_score
- Electronics category has highest co2_saved per item

## Example Usage

### Backend: Processing a Return

```python
# FastAPI route handler
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from typing import List

router = APIRouter(prefix="/api/returns")

@router.post("/")
async def create_return(
    product_id: str = Form(...),
    reason: str = Form(..., min_length=50),
    reason_category: str = Form(...),
    images: List[UploadFile] = File(...),
    video: UploadFile | None = File(None),
    user_id: str = Form(...)
):
    # Validate inputs
    if len(images) < 1 or len(images) > 5:
        raise HTTPException(400, "Must provide 1-5 images")
    
    # Store files
    media_urls = await store_files(images)
    video_url = await store_file(video) if video else None
    
    # Create return request
    return_request = await return_service.create(
        user_id=user_id,
        product_id=product_id,
        reason=reason,
        reason_category=reason_category,
        media_urls=media_urls,
        video_url=video_url
    )
    
    return {"id": return_request.id, "status": "submitted"}


@router.post("/{return_id}/validate-media")
async def validate_media(return_id: str):
    return_request = await return_service.get(return_id)
    
    # Run quality validation
    result = await media_validator.validate(
        media_urls=return_request.media_urls,
        video_url=return_request.video_url
    )
    
    # Update status
    new_status = "grading" if result.valid else "media_rejected"
    await return_service.update_status(return_id, new_status, quality_score=result.quality_score)
    
    return result


@router.post("/{return_id}/grade")
async def grade_product(return_id: str):
    return_request = await return_service.get(return_id)
    
    if return_request.quality_score is None or return_request.quality_score < 70:
        raise HTTPException(400, "Media must pass quality validation first")
    
    product = await product_service.get(return_request.product_id)
    
    result = await product_grader.grade(
        media_urls=return_request.media_urls,
        video_url=return_request.video_url,
        category=product.category,
        return_reason=return_request.reason
    )
    
    await grading_service.save(return_id, result)
    await return_service.update_status(return_id, "graded")
    
    return result


@router.post("/{return_id}/evaluate")
async def evaluate_path(return_id: str):
    return_request = await return_service.get(return_id)
    grading = await grading_service.get_by_return(return_id)
    product = await product_service.get(return_request.product_id)
    
    decision = await cie_engine.evaluate(CIEInput(
        grade=grading.grade,
        confidence=grading.confidence,
        category=product.category,
        original_price=product.original_price,
        estimated_refurb_cost=grading.estimated_refurb_cost
    ))
    
    await cie_service.save(return_id, decision)
    await return_service.update_status(return_id, "evaluated")
    
    return decision
```

### Frontend: Return Submission Page

```typescript
// app/returns/new/page.tsx
"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

export default function ReturnSubmissionPage() {
  const [productId, setProductId] = useState("");
  const [reason, setReason] = useState("");
  const [reasonCategory, setReasonCategory] = useState("");
  const [images, setImages] = useState<File[]>([]);
  const [video, setVideo] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async () => {
    if (reason.length < 50) return;
    if (images.length === 0) return;

    setIsSubmitting(true);
    const formData = new FormData();
    formData.append("product_id", productId);
    formData.append("reason", reason);
    formData.append("reason_category", reasonCategory);
    images.forEach((img) => formData.append("images", img));
    if (video) formData.append("video", video);

    const response = await fetch("/api/returns", {
      method: "POST",
      body: formData,
    });

    const data = await response.json();
    // Navigate to processing pipeline
    window.location.href = `/returns/${data.id}/processing`;
  };

  return (
    <div className="max-w-2xl mx-auto p-6 space-y-6">
      <h1 className="text-2xl font-bold">Submit Return Request</h1>
      
      <Select onValueChange={setProductId}>
        <SelectTrigger>
          <SelectValue placeholder="Select product to return" />
        </SelectTrigger>
        <SelectContent>
          {/* Products loaded from API */}
        </SelectContent>
      </Select>

      <Select onValueChange={setReasonCategory}>
        <SelectTrigger>
          <SelectValue placeholder="Reason category" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="defective">Defective</SelectItem>
          <SelectItem value="not_as_described">Not as Described</SelectItem>
          <SelectItem value="changed_mind">Changed Mind</SelectItem>
          <SelectItem value="wrong_item">Wrong Item</SelectItem>
          <SelectItem value="better_price_found">Better Price Found</SelectItem>
          <SelectItem value="no_longer_needed">No Longer Needed</SelectItem>
        </SelectContent>
      </Select>

      <Textarea
        placeholder="Describe your reason for returning (minimum 50 characters)"
        value={reason}
        onChange={(e) => setReason(e.target.value)}
        className="min-h-[100px]"
      />
      <p className="text-sm text-muted-foreground">
        {reason.length}/50 characters minimum
      </p>

      <input
        type="file"
        multiple
        accept="image/*"
        onChange={(e) => setImages(Array.from(e.target.files || []))}
      />

      <input
        type="file"
        accept="video/*"
        onChange={(e) => setVideo(e.target.files?.[0] || null)}
      />

      <Button 
        onClick={handleSubmit} 
        disabled={isSubmitting || reason.length < 50 || images.length === 0}
      >
        {isSubmitting ? "Submitting..." : "Submit Return"}
      </Button>
    </div>
  );
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Return Submission Validation

*For any* return submission, the system SHALL accept it if and only if the reason text has at least 50 characters, between 1 and 5 images are provided, each image is JPEG/PNG/WebP under 10MB, any video is MP4/WebM under 100MB, and the reason category is one of the six valid values.

**Validates: Requirements 1.2, 1.3, 1.4, 1.5, 1.8**

### Property 2: Quality Score Bounds and Formula

*For any* set of quality issues, the calculated quality score SHALL be in the range [0, 100], with each high-severity issue reducing the score by 15, each medium-severity issue by 8, each low-severity issue by 3, and a +5 bonus for video without video issues, with the result clamped to [0, 100].

**Validates: Requirements 2.4, 2.5, 2.6, 2.7**

### Property 3: Media Quality Gate

*For any* return request with a calculated quality score, the media SHALL be marked valid if and only if the quality score is 70 or above, and grading SHALL only proceed for valid media.

**Validates: Requirements 2.8, 2.9, 3.1**

### Property 4: Required Actions Correspond to High-Severity Issues

*For any* media validation result with issues, the required_actions list SHALL contain one actionable instruction for each high-severity issue identified.

**Validates: Requirements 2.10**

### Property 5: Grading Result Structure Invariants

*For any* grading result, the grade SHALL be one of A, B, C, or D, the confidence SHALL be between 0.0 and 1.0, all defects SHALL have type, location, severity (minor/moderate/major), and description, and the estimated refurbishment cost SHALL be a non-negative integer in cents.

**Validates: Requirements 3.3, 3.4, 3.5, 3.6**

### Property 6: Low Confidence Flagging

*For any* grading result, if and only if the confidence is below 0.5, the result SHALL be flagged as "low_confidence_grade".

**Validates: Requirements 3.7**

### Property 7: CIE Decision Rules

*For any* valid CIE input, the decision SHALL follow these rules in priority order: grade A with confidence >= 0.85 produces RESELL; grade A or B with net recovery ratio > 0.4 produces REFURBISH_RESELL; grade C with net recovery ratio > 0.2 produces REFURBISH_RESELL; grade C with ratio <= 0.2 produces DONATE; grade D with ratio <= 0.2 produces RECYCLE; otherwise DONATE.

**Validates: Requirements 4.2, 4.3, 4.4, 4.5, 4.6**

### Property 8: CIE Output Bounds and Invariants

*For any* CIE decision, the confidence SHALL be in [0, 100], the expected recovery SHALL be non-negative and not exceed the original product price, the reasoning SHALL contain at least one entry, and all sustainability metrics (co2_saved, water_saved, waste_diverted) SHALL be non-negative with circularity_score in [0, 100].

**Validates: Requirements 4.7, 4.8, 4.9, 4.10, 4.11**

### Property 9: Circularity Score Ordering

*For any* set of CIE decisions across all four paths, the circularity score for RESELL SHALL be the highest and the circularity score for RECYCLE SHALL be the lowest.

**Validates: Requirements 4.12**

### Property 10: Trust Score Composition

*For any* trust score calculation with inputs in [0, 1], the trust score SHALL equal 30 × condition_confidence + 30 × refurbishment_quality + 20 × category_reliability + 20 × ai_confidence, SHALL be in [0, 100], and the breakdown components SHALL sum to the total.

**Validates: Requirements 5.2, 5.3, 5.4**

### Property 11: Match Score Composition

*For any* buyer match, the match score SHALL equal 30% product_similarity + 20% budget_compatibility + 15% wishlist_interest + 10% cart_abandonment + 10% engagement + 10% review_preference + 5% filter_preference, SHALL be in [0, 100], and the breakdown components SHALL sum to the total.

**Validates: Requirements 6.3, 6.6, 6.7**

### Property 12: Budget Score Piecewise Function

*For any* product price and customer budget range, the budget compatibility score SHALL be 1.0 if price is within [min, max], 0.8 if price < min, linear decay from 1.0 to 0.0 between max and 1.2 × max, and 0.0 if price > 1.2 × max.

**Validates: Requirements 6.4**

### Property 13: Match Results Sorted and Bounded

*For any* matching result, the returned matches SHALL be sorted by match_score descending, contain at most 10 entries, and each match SHALL have at least one match signal.

**Validates: Requirements 6.5, 6.8**

### Property 14: Pipeline State Machine

*For any* return request, status transitions SHALL only follow valid paths in the state machine: submitted → validating_media → (media_rejected | grading) → graded → evaluating → evaluated → passport_created → matched → completed. Invalid transitions SHALL be rejected.

**Validates: Requirements 8.1, 8.2**

### Property 15: Verified Reason Score Bounds

*For any* verified reason result, the consistency_score SHALL be between 0 and 100.

**Validates: Requirements 7.3**

## Error Handling

### Error Scenario 1: Gemini API Failure

**Condition**: Gemini Vision or Text API returns an error or times out
**Response**: Return a structured error with retry suggestion; do not crash the pipeline
**Recovery**: Implement simple retry (max 2 retries with exponential backoff). If still failing, mark return as "processing_error" and notify user to retry later.

### Error Scenario 2: Media Upload Failure

**Condition**: File upload exceeds size limit or is corrupted
**Response**: Return 400 with specific error message identifying which file failed
**Recovery**: User re-uploads only the problematic file; previously uploaded files are retained

### Error Scenario 3: Invalid Media Quality

**Condition**: quality_score < 70
**Response**: Return detailed issues and required_actions to guide user
**Recovery**: User re-uploads better media; previous upload is replaced

### Error Scenario 4: Inconsistent Grading

**Condition**: AI confidence < 0.5 on grading
**Response**: Flag as "low_confidence_grade" in the result
**Recovery**: Include confidence warning in product passport; buyer transparency report notes the uncertainty

### Error Scenario 5: No Suitable Buyers Found

**Condition**: All match scores < 30 for a product
**Response**: Return empty matches with a message indicating no strong matches
**Recovery**: Product is flagged for broader listing or alternative channels

## Testing Strategy

### Unit Testing Approach

- Test all scoring algorithms (trust score, match score, quality score) with known inputs
- Test CIE decision logic with boundary cases (grade A vs B, high vs low refurb cost)
- Test input validation (reason length, image count, file types)
- Test status transitions (ensure invalid transitions are rejected)
- Framework: pytest (backend), vitest (frontend)

### Property-Based Testing Approach

**Property Test Library**: hypothesis (Python backend), fast-check (TypeScript frontend)

Key properties to test:
- Trust score always between 0-100 regardless of inputs
- Match score components always sum to total
- CIE decision is always one of the four valid paths
- Quality score decreases monotonically with number of high-severity issues
- Budget score is 1.0 when price is within range

### Integration Testing Approach

- Test full pipeline flow: submission → validation → grading → evaluation → passport → matching
- Test API endpoints with realistic payloads
- Test database constraints (unique keys, foreign keys)
- Test file upload and retrieval
- Mock Gemini API responses for deterministic testing

## Performance Considerations

- **Gemini API calls**: Each return processes 3-5 API calls. For demo purposes, sequential processing is acceptable.
- **Embedding generation**: Pre-generate customer profile embeddings at seed time, not at match time.
- **Image storage**: Local filesystem with predictable path structure (`/uploads/{return_id}/{filename}`).
- **Database queries**: Index on `return_requests.status`, `matches.return_request_id`, `matches.match_score`.
- **No caching needed**: Hackathon MVP with low traffic; no Redis/caching layer.

## Security Considerations

- **File upload validation**: Restrict to image (JPEG, PNG, WebP) and video (MP4, WebM) MIME types; limit size to 10MB per image, 100MB per video.
- **Input sanitization**: Validate all user text inputs; escape for SQL injection via SQLAlchemy parameterized queries.
- **API key protection**: Store Gemini API key in environment variables, never in code.
- **No authentication for MVP**: Demo system with seed data; no real user auth needed for hackathon.
- **CORS**: Configure for localhost development only.

## Dependencies

### Backend
- **FastAPI**: Web framework
- **SQLAlchemy**: ORM + database management
- **Alembic**: Database migrations
- **google-generativeai**: Gemini API client
- **python-multipart**: File upload handling
- **uvicorn**: ASGI server
- **Pillow**: Image validation
- **numpy**: Cosine similarity calculations
- **pydantic**: Request/response validation

### Frontend
- **Next.js 14**: React framework with App Router
- **TypeScript**: Type safety
- **Tailwind CSS**: Styling
- **shadcn/ui**: UI component library
- **react-hook-form**: Form handling
- **zod**: Schema validation
- **lucide-react**: Icons
- **recharts**: Charts for sustainability impact visualization
