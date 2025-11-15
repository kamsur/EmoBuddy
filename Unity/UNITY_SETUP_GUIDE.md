# Unity NPC Expression Setup Guide

## Overview
The Unity client now supports real-time NPC facial expressions based on the emotional content of LLM responses. This guide will help you set up and configure the system.

## Components

### 1. NPCExpressionController.cs
Handles NPC expression animations including:
- Blend shape animations for facial expressions
- Animator controller integration
- Smooth transitions between expressions
- Auto-reset to neutral state

### 2. Modified NPCClient.cs
Enhanced to receive and process expression data from the server including:
- Expression JSON parsing
- Network protocol handling for both streaming and non-streaming modes
- Integration with NPCExpressionController

## Setup Instructions

### Step 1: Add Components to Your NPC

1. **Add NPCExpressionController to your NPC GameObject:**
   - Select your NPC GameObject in the Hierarchy
   - Click "Add Component"
   - Search for "NPCExpressionController"
   - Add it to the GameObject

2. **Configure NPCExpressionController Inspector:**
   - **Animator**: Drag your NPC's Animator component (if using animation controller)
   - **Face Mesh**: Drag your SkinnedMeshRenderer that has blend shapes for facial expressions
   - **Transition Speed**: Set how fast expressions change (default: 2.0)
   - **Expression Duration**: How long expressions last (default: 2.0 seconds)
   - **Debug Mode**: Enable to see expression logs in console

### Step 2: Configure Blend Shape Indices

If your 3D model uses blend shapes for facial expressions:

1. Open your NPC's SkinnedMeshRenderer in the Inspector
2. Find the blend shape names (usually in the mesh asset)
3. In NPCExpressionController, set the indices:
   - **Smile Blend Shape Index**: Index for smile/happy expressions
   - **Frown Blend Shape Index**: Index for sad/frown expressions
   - **Surprised Blend Shape Index**: Index for surprised expressions
   - **Angry Blend Shape Index**: Index for angry expressions
   - **Thinking Blend Shape Index**: Index for thinking expressions

**Example:**
If your model has blend shapes like:
- Index 0: "smile"
- Index 1: "frown"
- Index 2: "eyebrows_up" (for surprise)
- Index 3: "angry"
- Index 4: "ponder" (for thinking)

Set the corresponding index numbers in the Inspector.

### Step 3: Link to NPCClient

1. Select the GameObject with your **NPCClient** component
2. In the Inspector, find the "NPC Expression" section
3. Drag the GameObject with **NPCExpressionController** to the "Expression Controller" field

### Step 4: (Optional) Setup Animator Controller

If you're using Unity's Animator for body animations along with expressions:

1. Create animation triggers for each expression in your Animator Controller:
   - smile, big_smile, laugh, cheerful
   - sad, frown, concerned, sympathetic
   - angry, frustrated, stern, annoyed
   - surprised, shocked, amazed, curious
   - thinking, pondering, confused, contemplating
   - confident, proud, determined, focused
   - worried, anxious, nervous, scared
   - neutral, calm, idle, listening

2. Set up float parameters:
   - "Intensity" (0.0 to 1.0)

## Expression Mapping

The system supports 36+ expressions organized into 8 emotion categories:

### Happy Expressions
- smile, big_smile, laugh, cheerful

### Sad Expressions
- sad, frown, concerned, sympathetic

### Angry Expressions
- angry, frustrated, stern, annoyed

### Surprised Expressions
- surprised, shocked, amazed, curious

### Thinking Expressions
- thinking, pondering, confused, contemplating

### Confident Expressions
- confident, proud, determined, focused

### Worried Expressions
- worried, anxious, nervous, scared

### Neutral Expressions
- neutral, calm, idle, listening

## Network Protocol

### Non-Streaming Mode
```
[4 bytes: audio_length]
[4 bytes: expression_length]
[N bytes: expression_json (UTF-8)]
[M bytes: audio_data]
```

### Streaming Mode
```
[4 bytes: audio_length]
[1 byte: lastPartFlag]
[4 bytes: expression_length]
[N bytes: expression_json (UTF-8)]
[M bytes: audio_data]
```

### Expression JSON Format
```json
{
  "expression": "smile",
  "emotion": "happy",
  "confidence": 0.75,
  "intensity": "medium",
  "all_emotions": {
    "happy": 0.75,
    "sad": 0.0,
    "angry": 0.0,
    "surprised": 0.2,
    "thinking": 0.1,
    "confident": 0.3,
    "worried": 0.0,
    "neutral": 0.1
  }
}
```

## Testing

### Manual Expression Test

You can test expressions in Play mode using the public method:

```csharp
// Get the expression controller
NPCExpressionController controller = GetComponent<NPCExpressionController>();

// Test different expressions
controller.TestExpression("smile");
controller.TestExpression("thinking");
controller.TestExpression("surprised");
```

### Debug Mode

Enable "Debug Mode" in the NPCExpressionController Inspector to see detailed logs:
- Expression changes
- Confidence scores
- Intensity levels
- Animation states

## Common Scenarios

### Scenario 1: Model Without Blend Shapes

If your NPC model doesn't have blend shapes:
- Leave the "Face Mesh" field empty
- Set up an Animator Controller with animation clips for each expression
- The system will use animator triggers instead

### Scenario 2: Simple Character (No Facial Animation)

If you want basic expression feedback without facial animation:
- Enable "Debug Mode" to see expressions in the console
- Use the expression data to trigger other effects (particles, UI indicators, etc.)
- Access `currentExpression` from scripts

### Scenario 3: Custom Expression Mapping

To add custom expressions or modify existing ones:

1. Edit `NPCExpressionController.cs`
2. Modify the `InitializeBlendShapeMapping()` method
3. Add your custom expression names and corresponding blend shape indices

```csharp
blendShapeIndices = new Dictionary<string, int>()
{
    {"your_custom_expression", yourBlendShapeIndex},
    // ... other mappings
};
```

## Troubleshooting

### Expressions Not Showing

**Problem**: NPC doesn't change expression
**Solutions**:
- Check if "Expression Controller" is assigned in NPCClient
- Verify blend shape indices are correct
- Enable Debug Mode to see if expression data is received
- Check if the SkinnedMeshRenderer has blend shapes

### Jerky Animations

**Problem**: Expression changes are not smooth
**Solutions**:
- Increase "Transition Speed" in NPCExpressionController
- Check if blend shape weights are conflicting
- Ensure only one expression is active at a time

### Wrong Expressions

**Problem**: Expression doesn't match the emotion
**Solutions**:
- Review blend shape mapping
- Check if blend shape indices match your model
- Test individual expressions using `TestExpression()`

### No Expression Data Received

**Problem**: Console shows no expression logs even with Debug Mode on
**Solutions**:
- Verify server is sending expression data (check server logs)
- Ensure `npc_expressions_enabled: true` in server config
- Check network connection
- Verify protocol matches (streaming vs non-streaming)

## Performance Tips

1. **Optimize Blend Shapes**: Use only necessary blend shapes
2. **Cache References**: Components are cached on Start()
3. **Adjust Update Rate**: Expressions update every frame by default
4. **Use LOD**: Disable expressions for distant NPCs
5. **Pool Objects**: Reuse NPC instances to avoid initialization overhead

## Advanced Customization

### Custom Intensity Calculation

Modify `GetIntensityValue()` to customize expression intensity:

```csharp
private float GetIntensityValue(string intensity)
{
    switch (intensity.ToLower())
    {
        case "low": return 0.2f;      // Subtle
        case "high": return 1.0f;      // Full intensity
        case "medium": return 0.5f;    // Moderate
        default: return 0.6f;
    }
}
```

### Expression Event System

Add UnityEvents for expression changes:

```csharp
[Header("Events")]
public UnityEvent<string> OnExpressionChanged;

private void SetExpression(string expression, ...)
{
    // ... existing code ...
    OnExpressionChanged?.Invoke(expression);
}
```

### Multiple NPCs

To manage multiple NPCs:
- Each NPC should have its own NPCExpressionController
- Each NPCClient references its own NPC's controller
- Expressions are applied independently per NPC

## Resources

- See `EXPRESSION_MAPPING_REFERENCE.md` for complete expression list
- See `NPC_EXPRESSIONS_GUIDE.md` for backend integration details
- See `GAME_ENGINE_EXAMPLES.md` for more implementation examples

## Example Scene Setup

```
Scene Hierarchy:
├── NPC_Character
│   ├── NPCClient (script)
│   │   └── Expression Controller: NPCExpressionController
│   ├── NPCExpressionController (script)
│   │   ├── Animator: Animator
│   │   ├── Face Mesh: SkinnedMeshRenderer
│   │   └── Settings configured
│   ├── Animator
│   └── SkinnedMeshRenderer (with blend shapes)
```

## Support

For issues or questions:
1. Enable Debug Mode and check console logs
2. Review documentation files in the project
3. Test with manual expression triggers first
4. Verify server is sending correct data format

---

**Your NPC is now ready to express emotions! 🎭**
