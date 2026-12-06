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
    A[Multi-Strategy Discovery<br/>VIP Channels · Creator Queries · Trends · LLM Seeds] --> B[Zero-Token Pre-Filtering<br/>Duration · Language Metadata · Regex · Subscriber Floor]
    B --> C[Audio Extraction + ASR<br/>FFmpeg 32k Mono + Whisper]
    C --> D[Language Guardrail<br/>Reject non-EN/ES before LLM spend]
    D --> E[Semantic Selection & Routing<br/>Claude Sonnet]

    E -->|Reaction / Commentary| F1[Cascaded Facecam Vision<br/>OpenCV Local → Claude Vision Fallback]
    E -->|Cutscene / Dialogue| F2[Center 9:16 Crop +<br/>Conditional EN→ES Translation]
    E -->|Silent Gameplay| F3[Audio Word-Count Guardrail →<br/>LLM Script + ElevenLabs TTS + Whisper Sync]

    F1 --> G[Local Video Rendering<br/>FFmpeg 9:16 Full / Split-Screen + ASS Subtitles]
    F2 --> G
    F3 --> G

    G --> H[Human-in-the-Loop Gate<br/>Telegram Bot Delivery & Manual Publish]
    H --> I[Stateless Cleanup<br/>Purge Raw MP4, Audio & Cache · Log Video ID]
