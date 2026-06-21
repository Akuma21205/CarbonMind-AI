# CarbonMind AI: Comprehensive Project Summary

## 🌟 The Core Challenge
Climate change is a complex global issue, but individual action is often hindered by a lack of accessible, localized, and actionable data. Most carbon calculators are built for Western demographics, asking irrelevant questions (e.g., about home heating oil) and providing abstract numbers (e.g., "You emitted 2 tons of CO₂") that mean nothing to the average person.

**The Mission:** Build an intelligent, hyper-localized AI agent that translates abstract environmental metrics into relatable, actionable goals for Indian users, directly aligning with the competition's high-impact objective of solving real-world user needs.

---

## 💡 Our Solution: CarbonMind AI
CarbonMind AI is not just a calculator; it is a **personalized sustainability coach**. We leveraged the Google Gemini 2.5 Flash model, a multi-agent LangGraph architecture, and the official India MoEFCC 2023 dataset to create a deeply empathetic and accurate tool.

### Key Features
1. **Hyper-Localized Deterministic Math:** We utilize over 600 specific emission factors from the Indian government (MoEFCC). When a user logs a 10km auto-rickshaw ride, the system calculates the exact CO₂ footprint natively, avoiding the "hallucination" risks of asking an LLM to do raw math.
2. **Multi-Agent LangGraph Architecture:**
   - **Profile Agent:** Ingests the deterministic math and uses Gemini Function Calling to generate a structured, holistic `CarbonProfile` (scoring the user from 0-100 and identifying the highest impact domain).
   - **Planner Agent:** Analyzes the profile and generates a personalized, 4-week actionable checklist (e.g., "Switch 2 auto rides to metro") complete with projected INR savings.
   - **Simulation Agent:** Allows the user to run "What-If" scenarios (e.g., "What if I go vegan?") and immediately see the projected CO₂ reduction before committing to a lifestyle change.
   - **Insight/Chat Agent:** A conversational coach that retains context of the user's past actions and current goals, providing highly specific, supportive guidance via server-sent events (SSE) streaming.
3. **Gemini Vision Integration:** Users can upload their electricity bills. The Vision model extracts raw kWh usage, entirely bypassing manual data entry friction.

---

## 🏆 How We Dominate the Evaluation Criteria

### 1. Problem Alignment (High Impact)
* **The Root Challenge:** Carbon tracking is tedious and abstract.
* **Our Solution:** We removed friction via Vision API bill-scanning, localized the math for Indian users, and translated "kg of CO₂" into "Trees Planted" and "Rupees Saved (INR)". The Simulation feature empowers users to explore choices rather than feel guilty about past actions.

### 2. Code Quality (High Impact)
* **Architecture:** The codebase strictly separates concerns: Fast API routers (`api/`), business logic (`services/`), AI orchestration (`agents/`), and data schemas (`models/`). 
* **Type Safety:** The React frontend uses strict TypeScript interfaces. The Python backend utilizes Pydantic V2 to validate every single incoming payload and outgoing LLM function call, guaranteeing that the AI never returns malformed JSON to the client.
* **Maintainability:** AI prompts are decoupled from execution logic, and the LangGraph state machine handles complex agent handoffs elegantly without messy callback hell.

### 3. Security (Medium Impact)
* **Authentication:** Firebase Admin SDK securely verifies Google Sign-In JWT tokens server-side.
* **Authorization:** Every database query is strictly scoped to `current_user.id`, eliminating IDOR (Insecure Direct Object Reference) vulnerabilities. 
* **API Hardening:** We implemented `SecurityHeadersMiddleware` (CSP, HSTS, X-Frame-Options), strict CORS origins, and IP-based rate limiting (`slowapi`) to protect the expensive Gemini endpoints from abuse. No secrets are committed to the repository.

### 4. Efficiency (Medium Impact)
* **Asynchronous I/O:** The entire backend is built on `async`/`await`. From `aiosqlite` database queries to streaming Gemini responses, the FastAPI event loop is never blocked, allowing for massive concurrency.
* **Pagination:** Historical data endpoints use `offset/limit` pagination, reducing payload sizes and network latency.
* **Serverless Deployment:** Hosted on Google Cloud Run and Firebase Hosting, the infrastructure scales to zero when idle and scales infinitely under load, optimizing resource consumption perfectly.

### 5. Testing & Accessibility (Low Impact)
* **Resilient Testing:** We built a robust suite of 114 passing `pytest` tests. The integration tests utilize `unittest.mock` to completely stub out Firebase and Gemini APIs, ensuring the suite runs smoothly in any CI/CD pipeline without requiring live secrets.
* **Inclusive Design (WCAG 2.1):** The frontend React application includes hidden "Skip to main content" links for keyboard navigation, semantic HTML (`role="banner"`, `<main>`), programmatic focus management, and comprehensive ARIA labels on all interactive elements, ensuring usability for diverse users.

---

## 🚀 The Result
A highly polished, production-ready AI application that solves a real-world problem with a seamless user experience, a hardened, scalable backend, and a meticulous adherence to modern software engineering best practices.
