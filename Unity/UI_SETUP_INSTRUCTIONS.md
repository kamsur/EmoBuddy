# UI Setup Instructions for NPC Dialogue Display

## Overview
The `NPCClient.cs` script has been updated to display LLM text responses and emotion data in your Unity scene using TextMeshPro (TMP).

## Setup Steps

### 1. Create UI Canvas (if you don't have one already)
1. Right-click in the Hierarchy window
2. Select **UI > Canvas**
3. This will create a Canvas and EventSystem in your scene

### 2. Add TextMeshPro Text Elements

#### For Dialogue Text:
1. Right-click on the Canvas in Hierarchy
2. Select **UI > Text - TextMeshPro**
3. Rename it to "DialogueText"
4. In the Inspector:
   - Set the **Text** field to a placeholder like "NPC dialogue will appear here..."
   - Adjust **Font Size** (e.g., 24-36)
   - Set **Alignment** as desired (e.g., Center/Top)
   - Position it where you want the dialogue to appear (e.g., bottom of screen)
   - Adjust **Width** and **Height** in RectTransform
   - Consider enabling **Word Wrapping** in the TextMeshPro component

#### For Emotion Display:
1. Right-click on the Canvas in Hierarchy
2. Select **UI > Text - TextMeshPro**
3. Rename it to "EmotionText"
4. In the Inspector:
   - Set the **Text** field to "Emotion: neutral"
   - Set **Font Size** (e.g., 18-24)
   - Position it (e.g., top corner of screen)
   - You might want to make this smaller/less prominent

### 3. Connect UI Elements to NPCClient Script

1. Select the GameObject that has the **NPCClient** component attached
2. In the Inspector, find the **NPCClient** script component
3. Look for the **UI Elements** section:
   - Drag the **DialogueText** GameObject into the **Dialogue Text** field
   - Drag the **EmotionText** GameObject into the **Emotion Text** field

### 4. Optional: Style Your UI

You can customize the appearance:
- **Background Panel**: Add a Panel behind the text for better readability
  - Right-click Canvas > UI > Panel
  - Adjust color/opacity in Image component
  - Place it behind your text elements
- **Font**: Import custom fonts and assign them in TMP settings
- **Colors**: Change text color in the TextMeshPro component
- **Effects**: Add outline, shadow, or other effects in TMP

### 5. Test

1. Enter Play Mode
2. Press **Space** to start/stop recording (as configured in NPCClient)
3. The LLM response text should appear in the **DialogueText** element
4. The emotion should appear in the **EmotionText** element

## How It Works

The script now has two public fields for UI:
```csharp
public TMP_Text dialogueText;
public TMP_Text emotionText;
```

When data is received from the server:
- **LLM Text**: Updates `dialogueText.text` with the full response
- **Emotion**: Updates `emotionText.text` with "Emotion: [emotion_value]"
- Both are also stored in public variables (`lastLLMText`, `lastEmotion`) for debugging/other uses

## Troubleshooting

**If text doesn't appear:**
1. Make sure the UI elements are assigned in the Inspector
2. Check the Console for "LLM text:" and "Emotion data:" debug messages
3. Verify the Canvas is set to "Screen Space - Overlay" rendering mode
4. Ensure the TextMeshPro text objects are visible and not behind other UI elements

**If you get TMP import prompt:**
- When you first add TextMeshPro text, Unity may ask to import TMP Essentials
- Click "Import TMP Essentials" button to set it up
