# NPC Expression System Architecture Diagram

## System Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CLIENT APPLICATION                          │
│  (Unity / Unreal / Godot / Web / Custom)                           │
└────────────┬────────────────────────────────────────────┬───────────┘
             │                                            │
             │ 1. Send Audio (WAV)                       │ 4. Receive Audio + Expression
             │                                            │
┌────────────▼────────────────────────────────────────────▼───────────┐
│                         SERVER (Python)                              │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                    ClientListener.py                          │  │
│  │                                                               │  │
│  │  2. Speech-to-Text                                           │  │
│  │     ↓                                                         │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │  STT Engine (OpenAI/Amazon/Transformers)            │   │  │
│  │  │  Input: Audio WAV                                    │   │  │
│  │  │  Output: "Hello, how are you today?"                │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  │     ↓                                                         │  │
│  │  3. Large Language Model                                     │  │
│  │     ↓                                                         │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │  LLM Engine (OpenAI/Google/HuggingFace)             │   │  │
│  │  │  Input: "Hello, how are you today?"                 │   │  │
│  │  │  Output: "I'm doing great! How can I help you?"     │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  │     ↓                                                         │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │         NEW: NPCExpression.py                        │   │  │
│  │  │                                                       │   │  │
│  │  │  Expression Analyzer                                 │   │  │
│  │  │  • Analyzes sentiment                                │   │  │
│  │  │  • Detects emotions                                  │   │  │
│  │  │  • Maps to expressions                               │   │  │
│  │  │  • Calculates confidence                             │   │  │
│  │  │                                                       │   │  │
│  │  │  Input: "I'm doing great! How can I help you?"      │   │  │
│  │  │  Output: {                                           │   │  │
│  │  │    "expression": "smile",                            │   │  │
│  │  │    "emotion": "happy",                               │   │  │
│  │  │    "confidence": 0.75,                               │   │  │
│  │  │    "intensity": "medium"                             │   │  │
│  │  │  }                                                   │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  │     ↓                                                         │  │
│  │  4. Text-to-Speech                                           │  │
│  │     ↓                                                         │  │
│  │  ┌──────────────────────────────────────────────────────┐   │  │
│  │  │  TTS Engine (OpenAI/Amazon/Transformers)            │   │  │
│  │  │  Input: "I'm doing great! How can I help you?"      │   │  │
│  │  │  Output: Audio WAV                                   │   │  │
│  │  └──────────────────────────────────────────────────────┘   │  │
│  │     ↓                                                         │  │
│  │  5. Package Response                                         │  │
│  │     • Audio data (WAV)                                       │  │
│  │     • Expression metadata (JSON)                             │  │
│  │                                                               │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
             │
             │ Network Protocol
             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENT RECEIVES                               │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │  Network Data Package                                        │  │
│  │                                                               │  │
│  │  [4 bytes] Audio Length: 12450                              │  │
│  │  [4 bytes] Expression Length: 156                           │  │
│  │  [156 bytes] Expression JSON                                │  │
│  │  [12450 bytes] Audio WAV Data                               │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  Parse and Apply                                                    │
│     ↓                           ↓                                   │
│  ┌──────────────────┐    ┌──────────────────┐                      │
│  │  Play Audio      │    │  Set Expression  │                      │
│  │  via AudioSource │    │  on NPC          │                      │
│  │                  │    │  • Smile         │                      │
│  │  🔊 "I'm doing   │    │  • Happy emotion │                      │
│  │   great!"        │    │  • Medium intensity                     │
│  └──────────────────┘    └──────────────────┘                      │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              Rendered NPC with Expression                    │  │
│  │                                                               │  │
│  │                      😊                                       │  │
│  │                   /  |  \                                     │  │
│  │                  🔊 Audio playing                             │  │
│  │                   "I'm doing great!"                          │  │
│  │                                                               │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

## Expression Analysis Detail

```
┌──────────────────────────────────────────────────────────────────┐
│                   NPCExpressionAnalyzer                          │
└──────────────────────────────────────────────────────────────────┘
                            │
           Input Text: "I'm so happy to help you with that!"
                            │
                            ▼
         ┌──────────────────────────────────────┐
         │    Step 1: Keyword Detection         │
         │                                       │
         │    Found keywords:                    │
         │    • "happy" → happy emotion          │
         │    • "help" → confident emotion       │
         │    • "!" → high intensity             │
         └───────────────┬───────────────────────┘
                         │
                         ▼
         ┌──────────────────────────────────────┐
         │    Step 2: Emotion Scoring           │
         │                                       │
         │    Scores:                            │
         │    • happy: 0.80                      │
         │    • confident: 0.30                  │
         │    • surprised: 0.10                  │
         │    • neutral: 0.05                    │
         │    • others: 0.00                     │
         └───────────────┬───────────────────────┘
                         │
                         ▼
         ┌──────────────────────────────────────┐
         │    Step 3: Dominant Emotion          │
         │                                       │
         │    Selected: "happy" (0.80)          │
         └───────────────┬───────────────────────┘
                         │
                         ▼
         ┌──────────────────────────────────────┐
         │    Step 4: Expression Mapping        │
         │                                       │
         │    Happy emotions map to:             │
         │    [smile, big_smile, laugh, cheerful]│
         │                                       │
         │    Intensity "high" → Select index 2  │
         │    Selected: "laugh"                  │
         └───────────────┬───────────────────────┘
                         │
                         ▼
         ┌──────────────────────────────────────┐
         │    Step 5: Generate Output           │
         │                                       │
         │    {                                  │
         │      "expression": "laugh",           │
         │      "emotion": "happy",              │
         │      "confidence": 0.80,              │
         │      "intensity": "high",             │
         │      "all_emotions": {...}            │
         │    }                                  │
         └───────────────────────────────────────┘
```

## Data Flow - Streaming vs Non-Streaming

### Non-Streaming Mode
```
LLM generates complete response at once
         ↓
NPCExpressionAnalyzer.get_expression(full_text)
         ↓
Single expression for entire response
         ↓
TTS converts full text to audio
         ↓
Send: [audio_length][expression_length][expression_json][audio_data]
         ↓
Client displays single expression while playing full audio
```

### Streaming Mode
```
LLM generates response sentence by sentence
         ↓
    ┌─────────────────────┐
    │  For each sentence: │
    │                     │
    │  1. Buffer text     │
    │  2. Detect ".", "!", "?" │
    │  3. Analyze expression │
    │  4. Generate TTS     │
    │  5. Send packet      │
    └─────────────────────┘
         ↓
Multiple packets sent (one per sentence)
         ↓
Each packet: [audio_length][last_flag][expression_length][expression_json][audio_data]
         ↓
Client changes expression with each sentence for dynamic animation
```

## Expression State Machine

```
                    ┌──────────┐
                    │  IDLE    │
                    │ (neutral)│
                    └────┬─────┘
                         │
          New expression received
                         │
                    ┌────▼─────┐
                    │TRANSITION│ (0.3-0.5s)
                    └────┬─────┘
                         │
                    ┌────▼──────┐
                    │  ACTIVE   │
                    │(expression)│
                    │  Timer:   │
                    │  2-3 sec  │
                    └────┬──────┘
                         │
           Timer expires OR new expression
                         │
                    ┌────▼─────┐
                    │TRANSITION│ (0.3-0.5s)
                    └────┬─────┘
                         │
                    ┌────▼─────┐
                    │  IDLE    │
                    │ (neutral)│
                    └──────────┘
```

## File Dependencies

```
Server.py
    ↓
ClientListener.py
    ↓ imports
    ├── SpeechToText (STT)
    ├── TextToSpeech (TTS)
    ├── LargeLanguageModels (LLM)
    └── NPCExpression ← NEW MODULE
            ↓
    NPCExpressionAnalyzer
            ↓
    Returns: Expression JSON
```

## Configuration Flow

```
default.yaml
    ↓
    npc_expressions_enabled: true
    npc_expression_intensity: "medium"
    ↓
Server.py → Config object
    ↓
ClientListener.py
    ↓
NPCExpressionAnalyzer
    ↓
Uses intensity setting for expression selection
```

## Client Implementation Pattern

```
┌─────────────────────────────────────────┐
│         Your Game/Application           │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │   Network Client Component        │ │
│  │   • Connect to server             │ │
│  │   • Send audio                    │ │
│  │   • Receive responses             │ │
│  └────────────┬──────────────────────┘ │
│               │                         │
│   Parse response into:                 │
│   • Audio data                         │
│   • Expression JSON                    │
│               │                         │
│       ┌───────┴────────┐               │
│       ▼                ▼               │
│  ┌─────────┐    ┌──────────────┐      │
│  │ Audio   │    │  Expression  │      │
│  │ Player  │    │  Controller  │      │
│  │         │    │              │      │
│  │ Play    │    │ Set NPC      │      │
│  │ sound   │    │ animation    │      │
│  └─────────┘    └──────────────┘      │
│                                         │
│  ┌───────────────────────────────────┐ │
│  │      Rendered NPC Character       │ │
│  │   • Facial expression active      │ │
│  │   • Audio synchronized            │ │
│  └───────────────────────────────────┘ │
└─────────────────────────────────────────┘
```

## Timeline Example

```
Time  │ Client                   │ Server                    │ NPC
──────┼──────────────────────────┼───────────────────────────┼─────────
0.0s  │ Record audio             │ Waiting                   │ Idle
1.0s  │ Send audio →             │                           │ Idle
1.1s  │ Waiting...               │ Receive audio             │ Idle
1.2s  │ Waiting...               │ STT processing            │ Idle
1.5s  │ Waiting...               │ LLM generating            │ Idle
2.0s  │ Waiting...               │ Expression analysis ★     │ Idle
2.1s  │ Waiting...               │ TTS generating            │ Idle
2.5s  │ ← Receive response       │ Send response             │ Idle
2.6s  │ Parse expression         │ Done                      │ Idle
2.7s  │ Apply expression         │ Done                      │ Smile ★
2.8s  │ Play audio               │ Done                      │ Smile
3.0s  │ Audio playing...         │ Done                      │ Smile
4.0s  │ Audio playing...         │ Done                      │ Smile
5.0s  │ Audio ended              │ Done                      │ Smile
5.5s  │                          │                           │ → Neutral
```

## Performance Metrics

```
┌─────────────────────────────────────────────────────────┐
│            Processing Time Breakdown                    │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  STT:        ████████████████ 1000ms                    │
│  LLM:        ████████████████████████ 1500ms           │
│  Expression: █ 5ms ← NEW (negligible overhead)          │
│  TTS:        ████████████ 800ms                         │
│                                                         │
│  Total:      ~3305ms (Expression adds <0.2%)           │
└─────────────────────────────────────────────────────────┘
```

---

This architecture provides:
✓ Real-time emotion detection
✓ Minimal performance impact
✓ Seamless integration
✓ Support for all LLM models
✓ Extensible expression system
✓ Production-ready implementation
