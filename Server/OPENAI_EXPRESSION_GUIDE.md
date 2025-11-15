# OpenAI LLM-Powered Expression Analysis

## Overview

The NPC Expression System now uses **OpenAI's GPT models** to provide intelligent, context-aware emotion analysis and avatar expression selection. This provides significantly more accurate results compared to keyword-based analysis.

## How It Works

### OpenAI Analysis Mode
When enabled, the system sends each LLM response to OpenAI's GPT-3.5-turbo with a specialized prompt that:
1. Analyzes the emotional content and context
2. Selects the most appropriate avatar expression
3. Provides confidence scoring
4. Determines intensity level
5. Includes reasoning for the selection

### Fallback Mode
If OpenAI analysis is disabled or fails, the system automatically falls back to keyword-based analysis to ensure continuous operation.

## Configuration

### Enable/Disable OpenAI Analysis

Edit `Configs/default.yaml`:
```yaml
# NPC Expression Settings
npc_expressions_enabled: true
npc_use_openai_analysis: true  # Set to false to use keyword-based fallback
npc_expression_intensity: "medium"
```

### Requirements

1. **OpenAI API Key**: Set in your `.env` file:
   ```
   OPENAI_API_KEY=sk-your-api-key-here
   ```

2. **Python Package**: Install the OpenAI SDK:
   ```bash
   pip install openai
   ```

## Benefits of OpenAI Analysis

### 1. Context-Aware Understanding
**Keyword-based**: Looks for specific words like "happy" or "sad"
**OpenAI**: Understands context, sarcasm, and nuance

Example:
```python
Text: "Oh great, another problem to solve..."

Keyword-based → "happy" (detected "great")
OpenAI → "frustrated" or "sarcastic" (understands context)
```

### 2. Better Emotion Detection
**Keyword-based**: Limited to predefined word lists
**OpenAI**: Understands complex emotional expressions

Example:
```python
Text: "I suppose that could work, but I'm not entirely convinced."

Keyword-based → "neutral" (no strong keywords)
OpenAI → "skeptical" or "uncertain" (understands doubt)
```

### 3. Intensity Calibration
**Keyword-based**: Fixed intensity rules
**OpenAI**: Dynamic intensity based on emotional strength

Example:
```python
Text: "I'm absolutely thrilled beyond words!"

Keyword-based → "medium" intensity
OpenAI → "high" intensity (recognizes extreme emotion)
```

### 4. Multi-lingual Support
OpenAI can analyze emotions in multiple languages, while keyword-based is English-only.

## Response Format

### OpenAI Response
```json
{
  "expression": "concerned",
  "emotion": "worried",
  "confidence": 0.85,
  "intensity": "medium",
  "reasoning": "The text expresses concern about potential issues, suggesting a worried but controlled emotional state",
  "all_emotions": {
    "worried": 0.85
  }
}
```

### Keyword-Based Fallback Response
```json
{
  "expression": "anxious",
  "emotion": "worried",
  "confidence": 0.10,
  "intensity": "medium",
  "all_emotions": {
    "happy": 0.0,
    "sad": 0.0,
    "angry": 0.0,
    "surprised": 0.0,
    "thinking": 0.0,
    "confident": 0.0,
    "worried": 0.10,
    "neutral": 0.05
  }
}
```

## Testing

### Test with Keyword-Based Analysis
```bash
python NPCExpression.py
```

### Test with OpenAI Analysis
```bash
python NPCExpression.py YOUR_OPENAI_API_KEY
```

Expected output with OpenAI:
```
Testing with OpenAI LLM analysis...
NPC Expression: OpenAI LLM analysis enabled

Text: I'm so happy to help you with that!
Expression: smile
Emotion: happy (confidence: 0.95)
Intensity: high
Reasoning: Strong positive emotion with enthusiasm
```

## Performance Considerations

### Latency
- **OpenAI Analysis**: ~200-500ms per request
- **Keyword-Based**: <5ms per request

### Recommendation
For real-time applications where every millisecond counts, consider:
1. Using keyword-based analysis for initial response
2. Caching common expressions
3. Using OpenAI analysis only for complex or ambiguous responses

### Cost
- OpenAI analysis uses GPT-3.5-turbo with ~100-200 tokens per request
- Approximate cost: $0.0002 per expression analysis
- For 1000 user interactions: ~$0.20

## API Usage

### Programmatic Usage

```python
from NPCExpression import get_npc_expression_analyzer

# With OpenAI
analyzer = get_npc_expression_analyzer(
    openai_api_key="sk-your-api-key",
    use_openai=True
)

# Analyze text
result = analyzer.get_expression("I'm really excited about this!")
print(f"Expression: {result['expression']}")
print(f"Confidence: {result['confidence']:.2%}")
print(f"Reasoning: {result.get('reasoning', 'N/A')}")

# Without OpenAI (fallback)
analyzer = get_npc_expression_analyzer(use_openai=False)
result = analyzer.get_expression("I'm really excited about this!")
```

### Integration with ClientListener

The ClientListener automatically uses OpenAI analysis when configured:

```python
# In ClientListener.py
use_openai_expressions = getattr(args, 'npc_use_openai_analysis', True)
npc_analyzer = get_npc_expression_analyzer(
    openai_api_key=args.openai_api_key,
    use_openai=use_openai_expressions
)

# Later in the code
expression_data = npc_analyzer.get_expression(response_text)
```

## Available Expressions

All 36 expressions are available to OpenAI for selection:

### Happy Family
- smile, big_smile, laugh, cheerful

### Sad Family
- sad, frown, concerned, sympathetic

### Angry Family
- angry, frustrated, stern, annoyed

### Surprised Family
- surprised, shocked, amazed, curious

### Thinking Family
- thinking, pondering, confused, contemplating

### Confident Family
- confident, proud, determined, focused

### Worried Family
- worried, anxious, nervous, scared

### Neutral Family
- neutral, calm, idle, listening

## Error Handling

The system gracefully handles errors:

```python
try:
    # Attempt OpenAI analysis
    result = analyzer.analyze_with_openai(text)
except Exception as e:
    print(f"OpenAI failed: {e}")
    # Automatic fallback to keyword-based
    result = analyzer.analyze_sentiment(text)
```

Common scenarios:
- **No API Key**: Falls back to keyword-based
- **Rate Limit**: Falls back to keyword-based
- **Network Error**: Falls back to keyword-based
- **Invalid Response**: Falls back to keyword-based

## Prompt Engineering

The OpenAI prompt is designed for optimal expression selection:

```python
prompt = f"""Analyze the emotional content of the following text and determine the best avatar expression.

Text: "{text}"

Available expressions: smile, big_smile, laugh, cheerful, sad, frown, ...

Provide a JSON response with:
1. "expression": The most appropriate expression from the available list
2. "emotion": The primary emotion category
3. "confidence": A score from 0.0 to 1.0
4. "intensity": Either "low", "medium", or "high"
5. "reasoning": A brief explanation

Respond only with valid JSON, no other text."""
```

### Customizing the Prompt

Edit `NPCExpression.py` in the `analyze_with_openai` method:

```python
# Add custom instructions
prompt = f"""[Your custom instructions here]

Text: "{text}"

[Your custom output format]"""
```

## Best Practices

### 1. Use OpenAI for Production
For the best user experience, enable OpenAI analysis in production environments.

### 2. Monitor API Usage
Track OpenAI API calls and costs:
```python
# Log each analysis
if result.get('reasoning'):
    print(f"OpenAI analysis: {result['reasoning']}")
```

### 3. Cache Common Responses
Implement caching for frequently occurring responses:
```python
expression_cache = {}

def get_cached_expression(text):
    if text in expression_cache:
        return expression_cache[text]
    
    result = analyzer.get_expression(text)
    expression_cache[text] = result
    return result
```

### 4. Hybrid Approach
Use OpenAI for important interactions, keyword-based for simple ones:
```python
if is_important_dialogue:
    result = analyzer.get_expression(text)  # Uses OpenAI
else:
    result = analyzer.analyze_sentiment(text)  # Uses keywords
```

### 5. A/B Testing
Compare OpenAI vs keyword-based results to measure improvement:
```python
openai_result = analyzer.analyze_with_openai(text)
keyword_result = analyzer.analyze_sentiment(text)

log_comparison(openai_result, keyword_result)
```

## Troubleshooting

### OpenAI Not Working

**Check 1: API Key**
```bash
# Verify API key is set
echo $OPENAI_API_KEY  # Linux/Mac
echo %OPENAI_API_KEY%  # Windows
```

**Check 2: Package Installed**
```bash
pip list | grep openai
# Should show: openai x.x.x
```

**Check 3: Config File**
```yaml
# In default.yaml
npc_use_openai_analysis: true
```

**Check 4: Logs**
```
# Look for this in console output:
NPC Expression: OpenAI LLM analysis enabled

# If you see this, it's working!
```

### Slow Response Times

**Solution 1: Reduce max_tokens**
```python
# In analyze_with_openai method
max_tokens=150  # Reduce from 200
```

**Solution 2: Use faster model**
```python
model="gpt-3.5-turbo"  # Already optimal for speed
```

**Solution 3: Implement timeout**
```python
response = self.client.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[...],
    timeout=2.0  # 2 second timeout
)
```

### Wrong Expressions Selected

**Solution: Adjust temperature**
```python
# More consistent (less creative)
temperature=0.1

# More varied (more creative)
temperature=0.5
```

**Solution: Add examples to prompt**
```python
prompt = f"""Analyze emotional content...

Examples:
- "I'm thrilled!" → expression: "laugh", emotion: "happy", intensity: "high"
- "That's concerning" → expression: "worried", emotion: "worried", intensity: "medium"

Text: "{text}"
"""
```

## Migration Guide

### From Keyword-Based to OpenAI

1. **Add API Key to .env**
   ```
   OPENAI_API_KEY=sk-your-key
   ```

2. **Install OpenAI Package**
   ```bash
   pip install openai
   ```

3. **Update Configuration**
   ```yaml
   npc_use_openai_analysis: true
   ```

4. **Test**
   ```bash
   python NPCExpression.py YOUR_API_KEY
   ```

5. **Deploy**
   - Server automatically uses OpenAI when configured
   - Clients receive same JSON format (no changes needed)

### Rollback to Keyword-Based

Simply set in `default.yaml`:
```yaml
npc_use_openai_analysis: false
```

No other changes required!

## Future Enhancements

Potential improvements:
- Fine-tuned model for expression selection
- Batch processing for multiple expressions
- Expression history context
- Multi-modal analysis (text + audio tone)
- Custom expression vocabularies per character
- Emotion trajectory tracking over conversation

## Summary

| Feature | Keyword-Based | OpenAI LLM |
|---------|---------------|------------|
| **Accuracy** | Moderate | High |
| **Context Understanding** | Limited | Excellent |
| **Speed** | <5ms | ~300ms |
| **Cost** | Free | ~$0.0002 per analysis |
| **Offline** | Yes | No |
| **Multi-language** | No | Yes |
| **Customization** | Easy | Moderate |

**Recommendation**: Use OpenAI analysis for production environments where accuracy and natural emotion detection are priorities. The minimal cost and latency are well worth the significant improvement in expression quality.

---

**Your avatars now have intelligent, context-aware expressions powered by OpenAI! 🎭✨**
