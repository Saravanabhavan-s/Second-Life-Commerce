# Implementation Plan: Second Life Commerce — AI Circular Commerce Intelligence System

## Overview

This implementation plan covers the full build of the Second Life Commerce system — an AI-powered Circular Commerce Intelligence System with a FastAPI + PostgreSQL backend, Next.js 14 + TypeScript frontend, and Google Gemini 2.0 Flash AI layer. Tasks are ordered to ensure incremental progress with no orphaned code, building from infrastructure through core services to frontend integration.

## Tasks

- [x] 1. Project scaffolding and database setup
  - [x] 1.1 Initialize backend project structure with FastAPI
    - Create `backend/` directory with `main.py`, `requirements.txt`, `alembic.ini`
    - Set up FastAPI app with CORS middleware (localhost only)
    - Create directory structure: `backend/app/`, `backend/app/models/`, `backend/app/services/`, `backend/app/routers/`, `backend/app/schemas/`, `backend/app/config.py`
    - Add dependencies: fastapi, sqlalchemy, alembic, google-generativeai, python-multipart, uvicorn, pillow, numpy, pydantic, httpx, pytest, hypothesis
    - Create `backend/app/config.py` with environment variable loading (GEMINI_API_KEY, DATABASE_URL)
    - _Requirements: 9.4, 9.5_

  - [x] 1.2 Initialize frontend project structure with Next.js 14
    - Create `frontend/` directory using Next.js 14 App Router with TypeScript
    - Install dependencies: tailwindcss, shadcn/ui, react-hook-form, zod, lucide-react, recharts
    - Set up Tailwind CSS configuration and shadcn/ui components (Button, Select, Textarea, Card, Badge, Progress, Table, Tabs)
    - Create directory structure: `frontend/app/`, `frontend/components/`, `frontend/lib/`, `frontend/types/`
    - Create `frontend/types/index.ts` with all TypeScript interfaces from design (ReturnRequest, MediaQualityResult, GradingResult, CIEDecision, ProductPassport, BuyerMatch, TransparencyReport, etc.)
    - _Requirements: 1.1, 5.1, 6.1, 7.1_

  - [x] 1.3 Set up database models and migrations
    - Create `backend/app/models/base.py` with SQLAlchemy Base and session factory
    - Create `backend/app/models/models.py` with all SQLAlchemy models: User, Product, ReturnRequest, GradingResult, CIEDecision, ProductPassport, Match, TransparencyReport
    - Implement all validation rules: reason >= 50 chars, grade in (A,B,C,D), confidence 0-1, scores 0-100, prices in cents
    - Set up unique constraints on grading_result, cie_decision, product_passport, transparency_report per return_request_id
    - Create Alembic migration to generate all tables
    - Create `backend/app/database.py` with async session management and dependency injection
    - _Requirements: 9.1, 9.3, 9.5_

  - [x] 1.4 Create Pydantic schemas for request/response validation
    - Create `backend/app/schemas/returns.py` with ReturnSubmissionRequest, ReturnResponse schemas
    - Create `backend/app/schemas/media.py` with MediaQualityResult, QualityIssue schemas
    - Create `backend/app/schemas/grading.py` with GradingResult, Defect schemas
    - Create `backend/app/schemas/cie.py` with CIEInput, CIEDecision, SustainabilityMetrics schemas
    - Create `backend/app/schemas/passport.py` with ProductPassport, TrustScoreBreakdown schemas
    - Create `backend/app/schemas/matching.py` with BuyerMatch, MatchScoreBreakdown schemas
    - Create `backend/app/schemas/transparency.py` with TransparencyReport, VerifiedReason, DecisionSupportData schemas
    - Enforce all value constraints via Pydantic validators (Field(ge=0, le=100), etc.)
    - _Requirements: 1.1, 2.4, 3.3, 3.4, 4.7, 5.3, 6.6_

- [ ] 2. Return submission service and API
  - [x] 2.1 Implement file storage utility
    - Create `backend/app/services/file_storage.py` with functions to save and retrieve uploaded files
    - Implement path structure: `/uploads/{return_id}/{filename}`
    - Validate file types (JPEG, PNG, WebP for images; MP4, WebM for video)
    - Validate file sizes (10MB per image, 100MB per video)
    - Create `/uploads/` directory at startup if not exists
    - _Requirements: 9.2, 1.4, 1.5_

  - [ ] 2.2 Implement return service with state machine
    - Create `backend/app/services/return_service.py`
    - Implement `create_return()` to validate inputs and create return_request record with status "submitted"
    - Implement `update_status()` with strict state machine enforcement: submitted → validating_media → media_rejected|grading → graded → evaluating → evaluated → passport_created → matched → completed
    - Implement `get_return()` and `get_return_with_relations()`
    - Raise HTTPException on invalid state transitions
    - _Requirements: 1.6, 1.7, 8.1, 8.2_

  - [ ] 2.3 Implement return submission API endpoint
    - Create `backend/app/routers/returns.py` with `POST /api/returns`
    - Accept multipart form: product_id, reason (min 50 chars), reason_category (enum), images (1-5), optional video, user_id
    - Validate reason_category is one of: defective, not_as_described, changed_mind, wrong_item, better_price_found, no_longer_needed
    - Store files via file_storage service, create return_request in DB
    - Return 400 with specific messages on validation failure
    - Return created return request with id and status
    - _Requirements: 1.1, 1.2, 1.3, 1.7, 1.8_

  - [ ]* 2.4 Write property test for return submission validation
    - **Property 1: Return Submission Validation**
    - Test that submissions are accepted iff reason >= 50 chars, 1-5 images, valid image types, valid video type, valid reason category
    - Use hypothesis to generate random combinations of valid/invalid inputs
    - **Validates: Requirements 1.2, 1.3, 1.4, 1.5, 1.8**

- [ ] 3. Media quality validation service
  - [x] 3.1 Implement Gemini Vision client wrapper
    - Create `backend/app/services/gemini_client.py` with async wrappers for Gemini Vision and Text APIs
    - Implement `analyze_image(image_data, prompt)` → parsed JSON response
    - Implement `analyze_batch(images, prompt)` → parsed JSON response
    - Implement `generate_text(prompt)` → parsed JSON response
    - Implement `generate_embedding(text)` → embedding vector
    - Add retry logic: max 2 retries with exponential backoff (1s, 4s)
    - Handle API errors gracefully, raise custom exceptions
    - _Requirements: 8.3, 8.4_

  - [ ] 3.2 Implement media quality validation service
    - Create `backend/app/services/media_validator.py`
    - Implement `validate_media_quality(images, video)` following Algorithm 1 from design
    - Send each image to Gemini Vision with quality analysis prompt (blur, lighting, exposure, visibility, multiple products)
    - Check coverage across all images (front, back, sides, detail shots)
    - Validate video stability and duration if provided
    - Implement `calculate_quality_score()`: start at 100, subtract 15/high, 8/medium, 3/low, +5 video bonus, clamp [0, 100]
    - Generate required_actions for each high-severity issue
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.10_

  - [ ] 3.3 Implement media validation API endpoint
    - Add `POST /api/returns/{return_id}/validate-media` to returns router
    - Verify return exists and is in "submitted" status
    - Update status to "validating_media" before processing
    - Call media_validator service
    - If quality_score >= 70: update status to "grading", store quality_score
    - If quality_score < 70: update status to "media_rejected", store issues
    - Return MediaQualityResult
    - _Requirements: 2.8, 2.9, 8.1_

  - [ ]* 3.4 Write property tests for quality score calculation
    - **Property 2: Quality Score Bounds and Formula**
    - Test that quality_score is always in [0, 100] regardless of issue count and severity
    - Test monotonic decrease with additional high-severity issues
    - Test video bonus logic
    - Use hypothesis to generate random issue lists
    - **Validates: Requirements 2.4, 2.5, 2.6, 2.7**

  - [ ]* 3.5 Write property test for media quality gate
    - **Property 3: Media Quality Gate**
    - Test that valid=True iff quality_score >= 70
    - Test that grading only proceeds for valid media
    - **Validates: Requirements 2.8, 2.9, 3.1**

- [ ] 4. AI product grading service
  - [ ] 4.1 Implement product grading service
    - Create `backend/app/services/product_grader.py`
    - Implement `grade_product(media_urls, video_url, category, return_reason)` → GradingResult
    - Build Gemini Vision prompt for product condition grading (grade A-D, defect identification, refurbishment needs)
    - Parse Gemini response into structured GradingResult with grade, confidence, defects list, refurbishment_needed, estimated_refurb_cost
    - Flag result as "low_confidence_grade" if confidence < 0.5
    - _Requirements: 3.3, 3.4, 3.5, 3.6, 3.7_

  - [ ] 4.2 Implement grading API endpoint
    - Add `POST /api/returns/{return_id}/grade` to returns router
    - Verify return has quality_score >= 70, reject with 400 if not
    - Verify return is in correct state ("grading")
    - Call product_grader service
    - Store GradingResult in database
    - Update return status to "graded"
    - Return GradingResult
    - _Requirements: 3.1, 3.2, 8.1_

  - [ ]* 4.3 Write property tests for grading result invariants
    - **Property 5: Grading Result Structure Invariants**
    - Test grade is always in {A, B, C, D}, confidence in [0, 1], defects have required fields, refurb cost >= 0
    - **Property 6: Low Confidence Flagging**
    - Test that low_confidence_grade flag is set iff confidence < 0.5
    - **Validates: Requirements 3.3, 3.4, 3.5, 3.6, 3.7**

- [ ] 5. Circular Intelligence Engine
  - [ ] 5.1 Implement CIE decision logic
    - Create `backend/app/services/cie_engine.py`
    - Implement `evaluate_circular_path(input: CIEInput)` → CIEDecision following Algorithm 2 from design
    - Calculate grade_multiplier recovery: A=0.85, B=0.65, C=0.40, D=0.15
    - Calculate net_recovery = base_recovery - estimated_refurb_cost
    - Calculate recovery_ratio = net_recovery / original_price
    - Apply decision rules in priority order: A+high_conf→RESELL, A/B+ratio>0.4→REFURBISH_RESELL, C+ratio>0.2→REFURBISH_RESELL, C+ratio<=0.2→DONATE, D+ratio<=0.2→RECYCLE, default→DONATE
    - Build reasoning list with explanations
    - Enhance reasoning with Gemini text API
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.8_

  - [ ] 5.2 Implement sustainability metrics calculation
    - Create `backend/app/services/sustainability.py`
    - Implement `calculate_sustainability(decision, category, original_price)` → SustainabilityMetrics
    - Ensure co2_saved, water_saved, waste_diverted >= 0
    - Ensure circularity_score in [0, 100]
    - Ensure RESELL gets highest circularity_score, RECYCLE gets lowest
    - Use category-specific multipliers (electronics highest co2_saved)
    - _Requirements: 4.10, 4.11, 4.12_

  - [ ] 5.3 Implement CIE evaluation API endpoint
    - Add `POST /api/returns/{return_id}/evaluate` to returns router
    - Verify return is in "graded" status
    - Fetch grading result and product data
    - Build CIEInput and call cie_engine.evaluate
    - Calculate decision confidence
    - Store CIEDecision in database
    - Update return status to "evaluated"
    - Return CIEDecision
    - _Requirements: 4.7, 4.9, 8.1_

  - [ ]* 5.4 Write property tests for CIE decision rules
    - **Property 7: CIE Decision Rules**
    - Test all decision rules with hypothesis-generated inputs covering all grade/ratio combinations
    - Verify priority ordering of rules
    - **Property 8: CIE Output Bounds and Invariants**
    - Test confidence in [0, 100], expected_recovery non-negative and <= original_price, reasoning non-empty, sustainability metrics non-negative
    - **Property 9: Circularity Score Ordering**
    - Test RESELL always has highest circularity, RECYCLE always has lowest
    - **Validates: Requirements 4.2-4.12**

- [ ] 6. Checkpoint - Core backend services complete
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 7. Product Passport generation and trust scoring
  - [ ] 7.1 Implement trust score calculation
    - Create `backend/app/services/passport_generator.py`
    - Implement `calculate_trust_score(condition_confidence, refurbishment_quality, category_reliability, ai_confidence)` → TrustScoreBreakdown
    - Formula: 30% × condition_confidence + 30% × refurbishment_quality + 20% × category_reliability + 20% × ai_confidence
    - Ensure all inputs treated as [0, 1], output in [0, 100]
    - Ensure breakdown components sum to total
    - _Requirements: 5.2, 5.3, 5.4_

  - [ ] 7.2 Implement product passport generation
    - Implement `generate_passport(return_request_id)` in passport_generator.py
    - Aggregate return_request, grading_result, cie_decision, sustainability_metrics
    - Build timeline of events with timestamps
    - Build inspection history entries
    - Calculate trust score with breakdown
    - Store ProductPassport in database
    - Update return status to "passport_created"
    - _Requirements: 5.1, 5.5, 5.6, 8.1_

  - [ ] 7.3 Implement passport API endpoint
    - Add `POST /api/returns/{return_id}/passport` to returns router
    - Verify return is in "evaluated" status
    - Call passport_generator service
    - Return ProductPassport with trust score breakdown
    - Add `GET /api/passports/{passport_id}` for direct passport retrieval
    - _Requirements: 5.1, 8.1_

  - [ ]* 7.4 Write property test for trust score
    - **Property 10: Trust Score Composition**
    - Test that trust score equals weighted sum, is in [0, 100], and breakdown sums to total
    - Use hypothesis to generate all input combinations in [0, 1]
    - **Validates: Requirements 5.2, 5.3, 5.4**

- [ ] 8. Next Best Owner matching engine
  - [ ] 8.1 Implement budget compatibility scoring
    - Create `backend/app/services/nbo_matcher.py`
    - Implement `calculate_budget_score(product_price, budget_range)` → float [0, 1]
    - Return 1.0 if price within [min, max]
    - Return 0.8 if price < min
    - Linear decay from 1.0 to 0.0 between max and 1.2 × max
    - Return 0.0 if price > 1.2 × max
    - _Requirements: 6.4_

  - [ ] 8.2 Implement multi-signal match scoring
    - Implement `score_customer(product, grading, cie_decision, customer)` in nbo_matcher.py
    - Calculate 7 weighted components: product_similarity (30%), budget_compatibility (20%), wishlist_interest (15%), cart_abandonment (10%), engagement (10%), review_preference (10%), filter_preference (5%)
    - Use text-embedding-004 for product similarity via cosine similarity
    - Assign match signals based on score thresholds
    - Build MatchScoreBreakdown ensuring components sum to total
    - _Requirements: 6.1, 6.3, 6.7, 6.8_

  - [ ] 8.3 Implement best owner matching and API endpoint
    - Implement `find_best_owners(product, grading, cie_decision, customers, top_k=10)` following Algorithm 4
    - Score all 50 customers, sort by match_score descending, return top 10
    - If all scores < 30, return empty list with "no strong matches" message
    - Add `GET /api/returns/{return_id}/matches` to returns router
    - Verify return is in "passport_created" status
    - Store matches in database, update status to "matched"
    - _Requirements: 6.2, 6.5, 6.6, 6.9, 8.1_

  - [ ]* 8.4 Write property tests for matching
    - **Property 11: Match Score Composition**
    - Test match score equals weighted sum, is in [0, 100], breakdown sums to total
    - **Property 12: Budget Score Piecewise Function**
    - Test all budget score regions with hypothesis-generated prices and ranges
    - **Property 13: Match Results Sorted and Bounded**
    - Test results are sorted descending, at most 10, each has >= 1 signal
    - **Validates: Requirements 6.3, 6.4, 6.5, 6.6, 6.7, 6.8**

- [ ] 9. Transparency report generation
  - [ ] 9.1 Implement return reason verification
    - Create `backend/app/services/transparency_generator.py`
    - Implement `verify_return_reason(reason, reason_category, grading_result, images)` → VerifiedReason following Algorithm 5
    - Use Gemini text to assess consistency between stated reason and grading evidence
    - Produce consistency_score [0, 100] and verified boolean
    - _Requirements: 7.2, 7.3_

  - [ ] 9.2 Implement transparency report generation
    - Implement `generate_transparency_report(return_request_id)` in transparency_generator.py
    - Compile return_state_gallery (image URLs), verified_reason, grading_summary, decision_explanation
    - Calculate trust_explainability from passport trust score breakdown
    - Generate buyer_decision_support: pros, cons, comparable new price, savings percentage, warranty info, return policy
    - Use Gemini text to generate human-readable narrative explanations
    - Store TransparencyReport in database
    - Generate downloadable HTML report and store download_url
    - _Requirements: 7.1, 7.4, 7.5_

  - [ ] 9.3 Implement transparency report API endpoint
    - Add `GET /api/returns/{return_id}/transparency-report` to returns router
    - Verify return is in "matched" status
    - Call transparency_generator service
    - Update return status to "completed"
    - Return TransparencyReport
    - Add `GET /api/reports/{report_id}/download` for HTML report download
    - _Requirements: 7.5, 8.1_

  - [ ]* 9.4 Write property test for verified reason
    - **Property 15: Verified Reason Score Bounds**
    - Test consistency_score is always in [0, 100]
    - **Validates: Requirements 7.3**

- [ ] 10. Checkpoint - All backend services complete
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 11. Pipeline orchestration and state management
  - [ ] 11.1 Implement pipeline state machine enforcement
    - Create `backend/app/services/pipeline.py`
    - Define valid state transitions as a graph
    - Implement `validate_transition(current_status, target_status)` → bool
    - Implement `run_full_pipeline(return_id)` that orchestrates all steps in sequence
    - Handle Gemini API failures with retry logic (2 retries, exponential backoff)
    - Mark return as "processing_error" if all retries fail
    - _Requirements: 8.1, 8.2, 8.3, 8.4_

  - [ ]* 11.2 Write property test for pipeline state machine
    - **Property 14: Pipeline State Machine**
    - Test only valid transitions are allowed
    - Test that invalid transitions are rejected
    - Use hypothesis to generate random transition sequences
    - **Validates: Requirements 8.1, 8.2**

- [ ] 12. Seed data generation
  - [ ] 12.1 Create seed data generation script
    - Create `backend/app/seed.py`
    - Generate 50 synthetic customer profiles with realistic: names, budgets ($20-$2000 ranges), purchase_history (5-20 items), wishlists (3-10 items), cart_activity, browsing_history, brand_preferences, category_affinities, rating_preferences, quality_preferences, filter_usage_history
    - Generate 100 sample products across 5 categories (electronics, footwear, clothing, accessories, home_appliances) with realistic names, brands, prices, descriptions, specifications
    - Generate 20 sample return requests in various states with sample media files
    - Pre-generate customer profile embeddings using text-embedding-004
    - Create a CLI command or startup hook to run seeding
    - _Requirements: 10.1, 10.2, 10.3_

- [ ] 13. Checkpoint - Backend fully complete with seed data
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 14. Frontend - Home and Return Submission pages
  - [ ] 14.1 Implement API client and shared layout
    - Create `frontend/lib/api.ts` with typed fetch wrappers for all backend endpoints
    - Create `frontend/app/layout.tsx` with navigation (Home, Submit Return, Pipeline Demo)
    - Create shared components: `frontend/components/StatusBadge.tsx`, `frontend/components/GradeDisplay.tsx`, `frontend/components/ScoreBar.tsx`
    - Set up Next.js API proxy configuration to backend (localhost:8000)
    - _Requirements: 1.1_

  - [ ] 14.2 Implement Home page
    - Create `frontend/app/page.tsx` with system overview
    - Display recent return requests with status
    - Show quick stats (total returns, products recovered, CO2 saved)
    - Link to Return Submission and existing return pipelines
    - _Requirements: 1.1_

  - [ ] 14.3 Implement Return Submission page
    - Create `frontend/app/returns/new/page.tsx`
    - Product selection dropdown (fetched from API)
    - Reason category select with 6 options
    - Textarea for reason with 50-char minimum and live counter
    - Multi-file image upload (1-5, JPEG/PNG/WebP, 10MB max)
    - Optional video upload (MP4/WebM, 100MB max)
    - Client-side validation with react-hook-form + zod
    - Submit to `POST /api/returns`, navigate to processing page on success
    - Show error messages matching backend validation failures
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.7, 1.8_

- [ ] 15. Frontend - AI Processing Results pages
  - [ ] 15.1 Implement Media Quality & Grading Results page
    - Create `frontend/app/returns/[id]/grading/page.tsx`
    - Trigger media validation via API, display quality score with progress animation
    - Show quality issues list with severity badges (color-coded)
    - If media rejected: show required actions and re-upload prompt
    - If media valid: trigger grading, display grade (A-D) with confidence meter
    - Show defects list with location and severity
    - Show refurbishment estimate
    - Display low_confidence warning if flagged
    - _Requirements: 2.8, 2.9, 2.10, 3.3, 3.4, 3.5, 3.6, 3.7_

  - [ ] 15.2 Implement CIE Decision page
    - Create `frontend/app/returns/[id]/decision/page.tsx`
    - Trigger evaluation via API
    - Display decision (RESELL/REFURBISH_RESELL/DONATE/RECYCLE) with visual styling
    - Show confidence meter and reasoning chain
    - Display expected recovery amount and percentage
    - Show sustainability metrics: CO2 saved, water saved, waste diverted, circularity score
    - Use recharts for sustainability impact visualization
    - _Requirements: 4.7, 4.8, 4.9, 4.10_

  - [ ] 15.3 Implement Product Passport page
    - Create `frontend/app/returns/[id]/passport/page.tsx`
    - Trigger passport generation via API
    - Display trust score prominently with breakdown chart (4 components)
    - Show product grade and AI decision
    - Display refurbishment actions list
    - Show sustainability impact metrics
    - Render timeline of events in chronological order
    - Show inspection history
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6_

- [ ] 16. Frontend - Matching and Transparency pages
  - [ ] 16.1 Implement Next Best Owner page
    - Create `frontend/app/returns/[id]/matches/page.tsx`
    - Trigger matching via API
    - Display top 10 buyer matches as ranked cards
    - Each card shows: customer name, match score, score breakdown (7 components as bars), match signals as badges, recommendation text
    - Handle "no strong matches" case with appropriate messaging
    - _Requirements: 6.2, 6.3, 6.5, 6.8, 6.9_

  - [ ] 16.2 Implement Transparency Report page
    - Create `frontend/app/returns/[id]/report/page.tsx`
    - Trigger report generation via API
    - Display return state gallery (image thumbnails)
    - Show verified reason with consistency score and verified badge
    - Display grading summary and decision explanation
    - Show trust score explainability breakdown
    - Display buyer decision support: pros/cons list, comparable price, savings %, warranty, return policy
    - Add download button linking to HTML report
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [ ] 17. End-to-end pipeline integration
  - [ ] 17.1 Implement pipeline flow page with step-by-step progression
    - Create `frontend/app/returns/[id]/page.tsx` as the main pipeline orchestrator page
    - Show step indicators: Submit → Validate → Grade → Evaluate → Passport → Match → Report
    - Each step triggers its API call and displays results inline
    - Auto-advance through steps with loading states
    - Handle errors at any step (show retry button, display error messages)
    - Navigation between individual detail pages from each step
    - _Requirements: 8.1, 8.2, 8.3, 8.4_

  - [ ]* 17.2 Write integration tests for full pipeline
    - Test complete pipeline flow with mocked Gemini responses: submission → validation → grading → evaluation → passport → matching → report
    - Verify state transitions at each step
    - Test error recovery scenarios (API failure, retry logic)
    - Test media rejection and re-upload flow
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_

- [ ] 18. Final checkpoint - Full system integration complete
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design document
- Unit tests validate specific examples and edge cases
- Backend uses Python (FastAPI, SQLAlchemy, hypothesis for PBT)
- Frontend uses TypeScript (Next.js 14, shadcn/ui)
- Gemini API calls should be mocked in tests for deterministic behavior
- All prices stored in cents (integers) throughout the system

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3", "1.4"] },
    { "id": 2, "tasks": ["2.1", "3.1"] },
    { "id": 3, "tasks": ["2.2", "2.3", "3.2"] },
    { "id": 4, "tasks": ["2.4", "3.3", "3.4", "3.5"] },
    { "id": 5, "tasks": ["4.1", "5.1", "5.2"] },
    { "id": 6, "tasks": ["4.2", "4.3", "5.3", "5.4"] },
    { "id": 7, "tasks": ["7.1", "8.1"] },
    { "id": 8, "tasks": ["7.2", "7.4", "8.2"] },
    { "id": 9, "tasks": ["7.3", "8.3", "8.4"] },
    { "id": 10, "tasks": ["9.1"] },
    { "id": 11, "tasks": ["9.2", "9.4"] },
    { "id": 12, "tasks": ["9.3", "11.1"] },
    { "id": 13, "tasks": ["11.2", "12.1"] },
    { "id": 14, "tasks": ["14.1"] },
    { "id": 15, "tasks": ["14.2", "14.3"] },
    { "id": 16, "tasks": ["15.1", "15.2", "15.3"] },
    { "id": 17, "tasks": ["16.1", "16.2"] },
    { "id": 18, "tasks": ["17.1", "17.2"] }
  ]
}
```
