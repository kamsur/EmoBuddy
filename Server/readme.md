# Python Server for Speech and Language Processing

This Python server integrates multiple speech and language processing models including speech-to-text (STT), large language models (LLM), and text-to-speech (TTS). It is designed to handle requests over a network and utilize environment-specific API keys for various services.

## Features

- **Speech-to-Text Conversion:** Utilizes speech recognition models to convert audio input to text.
- **Text-to-Speech Synthesis:** Implements text-to-speech models to convert text input to audio.
- **Large Language Model Integration:** Supports models like OpenAI's GPT-3.5 Turbo for processing natural language.
- **Dynamic Configuration:** Configurable through a YAML file for easy adaptation to different environments and use cases.

## Getting Started

### Prerequisites

- Python 3.x
- Required packages (install using `pip install -r requirements.txt`)
- API keys for the services you want to use (e.g., OpenAI, Google, etc.)
- HuggingFace Access Token (if using private Hugging Face repositories)

### Installation

1. Clone the repository:
   ```bash
   git clone git@gitlab.lrz.de:hctl/cuify.git
    ```
2. Install the required packages:
    ```bash
    pip install -r requirements.txt
    ```
3. Setup FFmpeg:

    •	If conda is installed, run the following command:
      ```bash
      conda install ffmpeg
      ```

    •	Otherwise, follow these steps:
      ```bash
      - Download the latest version of ffmpeg from https://ffmpeg.org/download.html.
      - Extract the downloaded file and add the `bin` folder to the system path.
    ```  
     
    •	Verify the installation by running `ffmpeg -version` in the terminal.
    
4. Create a `.env` file in this folder and add your API keys:
    ```bash
    OPENAI_API_KEY=your_OpenAI_API_key
    Amazon_Access_Key_ID=your_Amazon_Access_Key_ID
    Amazon_Secret_Access_Key=your_Amazon_Secret_Access_Key
    Google_API_Key=your_Google_API_Key
    ```
    
5.	(Optional) Configure Hugging Face Access Token: If using Hugging Face private repositories, set the HF_TOKEN environment variable with your Hugging Face user access token.

	•	Windows:
      ```bash
      setx HF_TOKEN "your_HuggingFace_Access_Token"
      ```
	•	macOS and Linux:
      ```bash
      export HF_TOKEN="your_HuggingFace_Access_Token"
      ```
      
6. Run the server:
    ```bash
    python server.py
    ```

## NPC Expression System

This server now includes an advanced **NPC Expression System** that analyzes LLM responses and provides appropriate facial expressions and emotions for NPCs (Non-Player Characters). The system uses **OpenAI's GPT models** for intelligent, context-aware emotion detection, creating a truly immersive and emotionally engaging user experience.

### Features

- **🤖 AI-Powered Analysis**: Uses OpenAI LLM for context-aware emotion detection (with keyword-based fallback)
- **🎯 36+ Expression Types**: Comprehensive set including happy, sad, angry, surprised, thinking, confident, worried, and neutral expressions
- **📊 Sentiment Scoring**: Provides confidence scores and reasoning for all detected emotions
- **⚡ Real-time Processing**: <5ms for keyword-based, ~300ms for OpenAI analysis
- **🔄 Streaming Support**: Works with both streaming and non-streaming LLM responses
- **🎚️ Customizable Intensity**: Configure expression intensity levels (low, medium, high)
- **📦 JSON Metadata**: Expression data sent alongside audio responses
- **🌐 Multi-language**: OpenAI analysis supports multiple languages

### Quick Start

The NPC expression system is enabled by default with OpenAI analysis. Expression metadata is automatically included with all audio responses sent to clients.

### Configuration

Edit `Configs/default.yaml` to customize expression settings:

```yaml
# NPC Expression Settings
npc_expressions_enabled: true
npc_use_openai_analysis: true  # Use OpenAI LLM for better accuracy
npc_expression_intensity: "medium"  # Options: low, medium, high
```

**Note**: OpenAI analysis requires an API key in your `.env` file. If unavailable, the system automatically falls back to keyword-based analysis.

### Client Integration

Clients receive expression data in JSON format along with audio:

```json
{
  "expression": "smile",
  "emotion": "happy",
  "confidence": 0.75,
  "intensity": "medium",
  "reasoning": "Text expresses positive emotion and willingness to help",
  "all_emotions": { ... }
}
```

See `NPC_EXPRESSIONS_GUIDE.md` for detailed integration instructions, `EXPRESSION_MAPPING_REFERENCE.md` for a complete expression reference, and `OPENAI_EXPRESSION_GUIDE.md` for OpenAI LLM integration details.

### Testing

Test with keyword-based analysis:
```bash
python NPCExpression.py
```

Test with OpenAI analysis:
```bash
python NPCExpression.py YOUR_OPENAI_API_KEY
```

Or test with the server:
```bash
python test_npc_client.py
```

### Documentation

- **OPENAI_EXPRESSION_GUIDE.md** - OpenAI LLM integration for intelligent expression analysis ⭐ NEW
- **NPC_EXPRESSIONS_GUIDE.md** - Complete implementation guide, protocol specs, and examples
- **EXPRESSION_MAPPING_REFERENCE.md** - Expression catalog, animation timing, and best practices
- **GAME_ENGINE_EXAMPLES.md** - Unity, Unreal, Godot, Web integration examples
- **test_npc_client.py** - Example client demonstrating expression reception

## Docker Support

You can also run the server using Docker. First create a `.env` file in the Server folder:

```bash
OPENAI_API_KEY=your_OpenAI_API_key
Amazon_Access_Key_ID=your_Amazon_Access_Key_ID
Amazon_Secret_Access_Key=your_Amazon_Secret_Access_Key
Google_API_Key=your_Google_API_Key
```

Then to build the Docker image, run following command on the parent directory (If CUDA is available on the system, use the DockerFileWithCUDA instead):

```bash
docker build -f DockerFile -t speech-and-language-server .
```

To run the Docker container, use:

```bash
docker run -it -p 9999:9999 speech-and-language-server
```
