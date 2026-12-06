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
