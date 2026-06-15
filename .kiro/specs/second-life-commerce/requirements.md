# Requirements Document

## Introduction

Second Life Commerce is an AI-powered Circular Commerce Intelligence System that prevents unnecessary waste by intelligently grading returned products, determining their optimal second-life path, creating trust through transparent product passports, and proactively connecting products with their next best owner. The system is built as a hackathon MVP with Next.js 14 + TypeScript on the frontend, FastAPI + SQLAlchemy + PostgreSQL on the backend, and Google Gemini 2.0 Flash for all AI capabilities.

## Glossary

- **Return_Service**: The backend service responsible for accepting return submissions, storing uploaded media, and orchestrating the processing pipeline.
- **Media_Quality_Validator**: The service that uses Gemini Vision to analyze uploaded images and video for quality issues and produces a composite quality score.
- **Product_Grader**: The service that uses Gemini Vision to grade product condition (A/B/C/D) and identify defects.
- **Circular_Intelligence_Engine**: The decision engine that determines the optimal second-life path (RESELL, REFURBISH_RESELL, DONATE, RECYCLE) for a returned product.
- **Product_Passport_Generator**: The service that creates a comprehensive digital passport aggregating all processing results and trust scores.
- **Next_Best_Owner_Matcher**: The service that matches second-life products with synthetic customer profiles using multi-signal scoring and embeddings.
- **Transparency_Report_Generator**: The service that compiles buyer-facing transparency reports with verified reasons, grading summaries, and decision support data.
- **Quality_Score**: A composite numeric score (0-100) representing the overall quality of uploaded media.
- **Trust_Score**: A weighted composite score (0-100) representing the trustworthiness of a product passport.
- **Match_Score**: A weighted composite score (0-100) representing how well a product matches a potential buyer.
- **Second_Life_Path**: One of four possible outcomes for a returned product: RESELL, REFURBISH_RESELL, DONATE, or RECYCLE.
- **Product_Grade**: A letter grade (A, B, C, or D) representing the condition of a returned product.

## Requirements

### Requirement 1: Return Submission

**User Story:** As a customer, I want to submit a product return with images, an optional video, and a detailed reason, so that the system can process my return through the AI pipeline.

#### Acceptance Criteria

1. WHEN a customer submits a return request, THE Return_Service SHALL accept the submission containing a product selection, a reason category, a text reason of at least 50 characters, 1 to 5 images, and an optional video.
2. WHEN a return submission is received, THE Return_Service SHALL validate that the reason text contains at least 50 characters.
3. WHEN a return submission is received, THE Return_Service SHALL validate that between 1 and 5 images are provided.
4. WHEN a return submission contains images, THE Return_Service SHALL validate that each image is a JPEG, PNG, or WebP file not exceeding 10MB.
5. WHEN a return submission contains a video, THE Return_Service SHALL validate that the video is an MP4 or WebM file not exceeding 100MB.
6. WHEN a valid return submission is received, THE Return_Service SHALL store the uploaded media files to local file storage and create a return_request record with status "submitted".
7. WHEN a return submission fails validation, THE Return_Service SHALL return a 400 error with a specific message identifying which input failed validation.
8. THE Return_Service SHALL assign one of six reason categories to each return: defective, not_as_described, changed_mind, wrong_item, better_price_found, or no_longer_needed.

### Requirement 2: Media Quality Validation

**User Story:** As a system operator, I want the system to validate uploaded media quality before product grading, so that only media of sufficient quality proceeds through the AI pipeline.

#### Acceptance Criteria

1. WHEN media validation is triggered, THE Media_Quality_Validator SHALL analyze each uploaded image for blur, lighting, exposure, product visibility, and multiple-products-in-frame issues using Gemini Vision.
2. WHEN media validation includes a video, THE Media_Quality_Validator SHALL analyze the video for stability and sufficient duration.
3. WHEN media validation is triggered, THE Media_Quality_Validator SHALL assess coverage by checking that important angles (front, back, sides, detail shots) are represented across all images.
4. WHEN media validation completes, THE Media_Quality_Validator SHALL calculate a composite quality score between 0 and 100.
5. WHEN a quality score is calculated, THE Media_Quality_Validator SHALL reduce the score by 15 points for each high-severity issue, 8 points for each medium-severity issue, and 3 points for each low-severity issue.
6. WHEN a video is provided with no video-specific issues, THE Media_Quality_Validator SHALL add a bonus of 5 points to the quality score.
7. THE Media_Quality_Validator SHALL clamp the final quality score to the range 0 to 100.
8. WHEN the quality score is 70 or above, THE Media_Quality_Validator SHALL mark the media as valid and update the return status to allow grading to proceed.
9. WHEN the quality score is below 70, THE Media_Quality_Validator SHALL mark the media as invalid, update the return status to "media_rejected", and return the list of issues with required actions for the user.
10. WHEN media is rejected, THE Media_Quality_Validator SHALL provide actionable instructions corresponding to each high-severity issue so the customer can re-upload improved media.

### Requirement 3: AI Vision Product Grading

**User Story:** As a system operator, I want the system to grade returned products using AI vision analysis, so that product condition is objectively assessed for downstream decisions.

#### Acceptance Criteria

1. WHEN product grading is requested, THE Product_Grader SHALL verify that the return request has a quality score of 70 or above before proceeding.
2. IF a grading request is made for a return with quality score below 70, THEN THE Product_Grader SHALL reject the request with a 400 error stating media must pass quality validation first.
3. WHEN product grading proceeds, THE Product_Grader SHALL send images and video to Gemini Vision and produce a grade of A, B, C, or D.
4. WHEN product grading completes, THE Product_Grader SHALL produce a confidence score between 0.0 and 1.0 representing the AI's certainty in the assigned grade.
5. WHEN product grading completes, THE Product_Grader SHALL identify all defects with their type, location, severity (minor, moderate, major), and description.
6. WHEN product grading completes, THE Product_Grader SHALL list refurbishment actions needed and estimate the refurbishment cost in cents.
7. WHEN the AI confidence on a grading result is below 0.5, THE Product_Grader SHALL flag the result as "low_confidence_grade".

### Requirement 4: Circular Intelligence Engine Decision

**User Story:** As a system operator, I want the system to determine the optimal second-life path for each returned product, so that value recovery and sustainability are maximized.

#### Acceptance Criteria

1. WHEN evaluation is triggered, THE Circular_Intelligence_Engine SHALL accept the product grade, confidence, category, original price, and estimated refurbishment cost as inputs.
2. WHEN a product has grade A with confidence at or above 0.85, THE Circular_Intelligence_Engine SHALL assign the RESELL path.
3. WHEN a product has grade A or B and the net recovery ratio exceeds 0.4, THE Circular_Intelligence_Engine SHALL assign the REFURBISH_RESELL path.
4. WHEN a product has grade C and the net recovery ratio exceeds 0.2, THE Circular_Intelligence_Engine SHALL assign the REFURBISH_RESELL path.
5. WHEN a product has grade C and the net recovery ratio is at or below 0.2, THE Circular_Intelligence_Engine SHALL assign the DONATE path.
6. WHEN a product has grade D and the net recovery ratio is at or below 0.2, THE Circular_Intelligence_Engine SHALL assign the RECYCLE path.
7. WHEN a decision is made, THE Circular_Intelligence_Engine SHALL produce a confidence score between 0 and 100 for the decision.
8. WHEN a decision is made, THE Circular_Intelligence_Engine SHALL produce at least one reasoning entry explaining the decision logic.
9. WHEN a decision is made, THE Circular_Intelligence_Engine SHALL calculate expected recovery in cents such that expected recovery is non-negative and does not exceed the original product price.
10. WHEN a decision is made, THE Circular_Intelligence_Engine SHALL calculate sustainability metrics including co2_saved (kg), water_saved (liters), waste_diverted (kg), and circularity_score (0-100).
11. THE Circular_Intelligence_Engine SHALL ensure that all sustainability metrics are non-negative.
12. THE Circular_Intelligence_Engine SHALL assign RESELL the highest circularity score and RECYCLE the lowest circularity score among the four paths.

### Requirement 5: Product Passport Generation

**User Story:** As a potential buyer, I want to view a comprehensive product passport with trust scores and history, so that I can make informed purchasing decisions about second-life products.

#### Acceptance Criteria

1. WHEN passport generation is triggered, THE Product_Passport_Generator SHALL aggregate the return request, grading result, CIE decision, and sustainability metrics into a single passport record.
2. WHEN generating a trust score, THE Product_Passport_Generator SHALL calculate it as: 30% condition_confidence + 30% refurbishment_quality + 20% category_reliability + 20% ai_confidence.
3. THE Product_Passport_Generator SHALL ensure the trust score is between 0 and 100.
4. WHEN generating a trust score, THE Product_Passport_Generator SHALL produce a breakdown showing each component's contribution such that the components sum to the total trust score.
5. WHEN generating a passport, THE Product_Passport_Generator SHALL build a timeline of events with timestamps, event names, and details.
6. WHEN generating a passport, THE Product_Passport_Generator SHALL include inspection history entries.

### Requirement 6: Next Best Owner Matching

**User Story:** As a marketplace operator, I want the system to proactively match second-life products to ideal buyers using multi-signal scoring, so that products find their next best owner quickly.

#### Acceptance Criteria

1. WHEN matching is triggered, THE Next_Best_Owner_Matcher SHALL generate a product embedding using text-embedding-004 from the product name, category, brand, and description.
2. WHEN matching is triggered, THE Next_Best_Owner_Matcher SHALL score each of the 50 synthetic customer profiles against the product.
3. WHEN scoring a customer, THE Next_Best_Owner_Matcher SHALL compute a match score as: 30% product_similarity + 20% budget_compatibility + 15% wishlist_interest + 10% cart_abandonment + 10% engagement + 10% review_preference + 5% filter_preference.
4. WHEN scoring budget compatibility, THE Next_Best_Owner_Matcher SHALL return 1.0 if the product price is within the customer budget range, 0.0 if the price exceeds 120% of the budget maximum, a linear decay between the maximum and 120% of the maximum, and 0.8 if the price is below the budget minimum.
5. WHEN scoring is complete, THE Next_Best_Owner_Matcher SHALL sort matches by match_score descending and return the top 10 matches.
6. THE Next_Best_Owner_Matcher SHALL ensure all match scores are between 0 and 100.
7. THE Next_Best_Owner_Matcher SHALL ensure each match score breakdown's components sum to the total match score.
8. THE Next_Best_Owner_Matcher SHALL assign at least one match signal to each returned match.
9. WHEN all match scores are below 30, THE Next_Best_Owner_Matcher SHALL return an empty match list with a message indicating no strong matches were found.

### Requirement 7: Transparency and Trust Layer

**User Story:** As a potential buyer, I want to view a transparency report with verified return reasons, grading summaries, and buyer decision support, so that I can trust the product's history before purchasing.

#### Acceptance Criteria

1. WHEN a transparency report is generated, THE Transparency_Report_Generator SHALL include the return state gallery (image URLs), verified reason, grading summary, decision explanation, trust score explainability, and buyer decision support data.
2. WHEN verifying a return reason, THE Transparency_Report_Generator SHALL use Gemini to assess consistency between the stated reason, the reason category, and the grading evidence.
3. WHEN verifying a return reason, THE Transparency_Report_Generator SHALL produce a consistency score between 0 and 100 and a boolean verified flag.
4. WHEN generating buyer decision support, THE Transparency_Report_Generator SHALL include pros, cons, comparable new price, savings percentage, warranty information, and return policy.
5. WHEN a transparency report is generated, THE Transparency_Report_Generator SHALL produce a downloadable report (PDF or HTML) with a download URL.

### Requirement 8: Pipeline Orchestration and State Management

**User Story:** As a system operator, I want the return processing pipeline to follow a strict sequence of states, so that no step is skipped and data integrity is maintained.

#### Acceptance Criteria

1. THE Return_Service SHALL enforce the following status transition order: submitted → validating_media → media_rejected OR grading → graded → evaluating → evaluated → passport_created → matched → completed.
2. IF a pipeline step is requested out of order, THEN THE Return_Service SHALL reject the request with an appropriate error message.
3. WHEN the Gemini API returns an error or times out, THE Return_Service SHALL retry up to 2 times with exponential backoff before marking the return as "processing_error".
4. IF all retries fail, THEN THE Return_Service SHALL notify the user to retry later without crashing the pipeline.
5. WHEN a media upload fails due to size limits or corruption, THE Return_Service SHALL return a 400 error identifying the specific file that failed while retaining previously uploaded files.

### Requirement 9: Data Validation and Storage

**User Story:** As a developer, I want all data to be validated and stored with proper constraints, so that the system maintains data integrity throughout processing.

#### Acceptance Criteria

1. THE Return_Service SHALL store all prices in cents as integers to avoid floating-point precision issues.
2. THE Return_Service SHALL store uploaded files to local file storage using the path structure /uploads/{return_id}/{filename}.
3. THE Return_Service SHALL enforce unique constraints on grading_result, cie_decision, product_passport, and transparency_report per return request (one record each).
4. THE Return_Service SHALL store the Gemini API key in environment variables and never expose it in code or responses.
5. THE Return_Service SHALL use SQLAlchemy parameterized queries for all database operations to prevent SQL injection.

### Requirement 10: Seed Data and Demo Support

**User Story:** As a hackathon demo presenter, I want the system pre-loaded with synthetic customer profiles and sample products, so that I can demonstrate the full pipeline without real data.

#### Acceptance Criteria

1. WHEN the system is initialized, THE Return_Service SHALL generate 50 synthetic customer profiles with realistic budgets, purchase histories, wishlists, cart activity, browsing history, brand preferences, category affinities, and quality preferences.
2. WHEN the system is initialized, THE Return_Service SHALL pre-load sample products across the five categories: electronics, footwear, clothing, accessories, and home_appliances.
3. THE Next_Best_Owner_Matcher SHALL pre-generate customer profile embeddings at seed time rather than at match time.
