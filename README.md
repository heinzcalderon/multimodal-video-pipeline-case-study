# Cost-Aware Multimodal Video Orchestration Pipeline — Architecture & Empirical Case Study

> **Repository Scope:** Core production scripts, refined prompts, and channel-curation heuristics remain private. This repository documents the system architecture, engineering trade-offs, data contracts, and empirical production analysis across the first **55 published clips (1.78M total views)**.

---

## 1. Motivation: Testing the Hype with Production Data

Short-form content automation is surrounded by survivorship bias—claims of effortless passive reach using "autonomous AI agents." Rather than taking those claims at face value, I built and deployed a lightweight, end-to-end multimodal orchestration pipeline during a high-volatility content event (the launch window of *GTA VI*, November–December 2026) to answer two engineering questions:

1. **Systems Engineering:** Can a solo-engineered pipeline ingest long-form video, identify high-retention moments, reframe 16:9 gameplay into 9:16 layouts, render burned-in subtitles, and deliver review-ready clips at near-zero marginal cost?
2. **Statistical Reality:** What does the *actual* empirical reach distribution look like once you stop cherry-picking viral outliers?

---

## 2. System Architecture

The pipeline is **stateless by design**: raw source videos (300–500 MB) and intermediate audio/transcription caches are purged immediately after Telegram delivery, retaining only processed source IDs to guarantee idempotency across runs.

```mermaid
flowchart TD
    classDef ingest fill:#F8FAFC,stroke:#334155,stroke-width:1.5px,color:#0F172A
    classDef guard fill:#EFF6FF,stroke:#0284C7,stroke-width:1.5px,color:#0F172A
    classDef llm fill:#FFF7ED,stroke:#EA580C,stroke-width:1.5px,color:#0F172A
    classDef render fill:#0F172A,stroke:#0F172A,stroke-width:1.5px,color:#FFFFFF

    A["1. Weighted Multi-Strategy Discovery<br/>VIP Channels · Creator Queries · YT Autocomplete · LLM Seeds"]:::ingest
    B["2. Zero-Token Pre-Filtering<br/>Idempotency Log · Duration · Regex · *-orig Language Track · Sub Floor"]:::guard
    C["3. Audio Extraction & ASR<br/>FFmpeg 32k Mono → Whisper Transcription"]:::ingest
    D{"4. Post-ASR Language Gate<br/>EN or ES?"}:::guard
    D_NO["Discard & Log ID<br/>(Zero LLM Spend)"]:::ingest
    E["5. Semantic Selection & Router<br/>Claude Sonnet → Timestamps, Category, Hook"]:::llm

    F1["Reaction Branch<br/>Conditional EN→ES Translation<br/>+ Cascaded Vision Crop"]:::llm
    V1["OpenCV Local ($0)<br/>8-Frame Haar + Spatial Median<br/>+ Center-Exclusion Zone"]:::guard
    V2["Claude Vision Fallback<br/>1 Midpoint Frame (JPEG)<br/>Normalized Bounding Box"]:::llm

    F2["Cutscene Branch<br/>Conditional EN→ES Translation<br/>+ Center 9:16 Crop"]:::guard

    F3["Silent Gameplay Branch<br/>Word-Count Guardrail (≤4 words)<br/>→ LLM Script + ElevenLabs TTS + Whisper Sync"]:::llm

    G["6. Local Rendering & Typography<br/>ASS Subtitles (Char-Weighted Pop-In)<br/>FFmpeg libx264: 1080×1920 Full or Split (1280+640)"]:::render
    H["7. Human-in-the-Loop Gate<br/>Telegram Bot Delivery → Manual Review & Publish"]:::guard
    I["8. Stateless Cleanup<br/>Purge Raw MP4, Audio & Cache · Persist Video ID Only"]:::ingest

    A --> B --> C --> D
    D -->|No| D_NO
    D -->|Yes| E
    E -->|Reaction| F1
    F1 --> V1
    V1 -->|Detected| G
    V1 -->|Miss| V2 --> G
    E -->|Cutscene| F2 --> G
    E -->|Silent| F3 --> G
    G --> H --> I
```
### Key Architectural Trade-Offs

* **Zero-Token Funnel Before Inference:** Candidate videos are filtered via YouTube metadata (`language`, original `*-orig` auto-caption tracks immune to auto-translated titles, duration bounds, subscriber thresholds, and blocklists) before downloading or calling Whisper/Claude.
* **Cascaded Vision Inference (Cost Control):** Facecam detection runs locally with OpenCV first ($0.00), sampling 8 frames with a center-exclusion zone and requiring $\ge 3$ spatially consistent detections around the median to reject in-game characters. Multimodal VLM inference (Claude Vision on a single midpoint JPEG) is invoked **only as a fallback** when deterministic heuristics miss.
* **Conditional Routing & Guardrails:**
  * Clips already in Spanish bypass the translation LLM entirely.
  * A deterministic word-count check ($\le 4$ spoken words) rejects false `"silent_gameplay"` classifications before triggering ElevenLabs TTS.
  * Index-delimited translation (`idx|text`) avoids fragile JSON parsing on line-by-line subtitle arrays.
* **Local FFmpeg & Custom Typography over Managed Video APIs:** Complex filter graphs (`split`, `crop`, `vstack`, `amix`) and character-weighted `.ass` pop-in subtitles (interpolating 2–3 word blocks without paying for word-level timestamps) run locally via `libx264`, avoiding recurring cloud rendering fees.
* **Human-in-the-Loop (HITL) Publishing:** Final rendered clips are pushed to Telegram with structured metadata (`category`, `hook`, `timestamps`, `source`). Final publication remains manual to enforce editorial quality and platform compliance.

---

## 3. Empirical Production Results ($N = 55$ Clips)

Metrics were extracted programmatically across all 55 clips published between **Nov 18, 2026** and **Dec 4, 2026**.

| Metric | Value | Engineering Interpretation |
| :--- | :---: | :--- |
| **Published Clips ($N$)** | 55 | Complete production sample (no cherry-picking) |
| **Total Reach** | 1,781,201 views | 65,400 likes (3.67% global like-to-view ratio) |
| **Median Views** | **902** | Typical clip outcome sits below 1k views |
| **Mean Views** | **32,385** | **35.9× higher than the median** (extreme right skew) |
| **90th Percentile ($P_{90}$)** | 6,355 | 90% of clips remain well below viral breakout scale |
| **Top 3 Clips Concentration** | **94.3%** | 1,678,900 views generated by just 3 outliers ($\ge 100\text{k}$) |
| **Gini Coefficient** | **0.937** | Textbook heavy-tailed / power-law reach distribution |

### Heavy-Tailed Distribution & Cumulative Reach

![Empirical Reach Distribution](docs/views_distribution.png)

![Cumulative Reach](docs/cumulative_reach.png)

![Platform Analytics Snapshot](docs/platform_analytics.png)
*TikTok Studio account-level overview (2.2M total views, 34.8K profile views, $0.00 estimated rewards). The empirical study above strictly audits the N = 55 active clips extracted via yt-dlp on Dec 4 (1.78M views), excluding removed tests.*

<details>
<summary>View raw platform output (OpenCV split-screen & ASS subtitle proof — Top 3 pinned clips)</summary>

![Top 3 Pinned Clips Progression](docs/pinned_proof.png)

</details>

### Non-i.i.d. Dynamics: The 12-Hour Post-Viral "Halo Effect"

A critical pitfall when evaluating social-media pipelines is treating clip outcomes as independent and identically distributed (i.i.d.). In production, $\log_{10}(\text{views})$ exhibits clear positive serial autocorrelation (**lag-1: $r_1 = 0.272$**, **lag-2: $r_2 = 0.358$**).

Splitting the 55 clips by temporal proximity to breakout videos ($\ge 100\text{k}$ views) reveals a strong profile-spillover regime:

| Regime | Clips | Median Views | Mean Views | Range |
| :--- | :---: | :---: | :---: | :---: |
| **Breakout Outliers ($\ge 100\text{k}$)** | 3 | **631,300** | 559,633 | 195,400 – 852,200 |
| **12h Post-Viral Halo Window** | 8 | **4,351** | 7,653 | 1,189 – 29,600 |
| **Organic Baseline (Outside Halo)** | 44 | **626** | 933 | 141 – 4,341 |

Clips published within 12 hours of a breakout outlier achieve nearly **7× the organic median** (4,351 vs. 626 views). Accounting for this temporal confounding—as well as right-censoring on clips younger than 24 hours—is mandatory before labeling clips as ground truth for offline LLM evaluation.

---

## 4. Core Takeaway

Because short-form reach follows a heavy-tailed, temporally correlated stochastic process ($\text{Gini} = 0.937$), manual editing has poor unit economics on the median clip (~902 views). The engineering lever is not searching for a mythical "magic prompt," but **driving marginal production cost close to zero while systematically improving selection precision via offline evaluation**.

---

## 5. Offline Evaluation & Next Write-Up (Part 2)

An offline, creator-blind evaluation suite (quality-gating + order-swapped pairwise ranking, excluding 12h halo-contaminated and right-censored clips) has **already been built and run** against this dataset. Two findings immediately stood out—and will be covered in detail in Part 2:

* **Quota vs. Quality-Gated Selection:** Moving from fixed-quota prompting (`v1`) to strict quality-gated selection (`v2`) sharply increased precision and hard-negative rejection without sacrificing viral recall.
* **Schema Reliability → Structured Outputs:** The offline benchmark exposed silent JSON parsing failures under stricter criteria—confirming that prompt-guided JSON + regex cleanup is insufficient and directly driving the migration to schema-enforced **Structured Outputs**.
* **Unimodal Ceiling & Telemetry:** Audio-only transcripts struggle on visually driven hooks (motivating keyframe cues in `v3`), alongside adding lightweight telemetry (`clips_log.jsonl`, <1 KB/clip) while preserving disk-stateless media cleanup.
