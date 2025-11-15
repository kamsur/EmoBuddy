# NPC Expression Mapping Reference

## Quick Reference Table

| Expression Name | Emotion Category | Use Case | Example Trigger |
|----------------|------------------|----------|-----------------|
| smile | Happy | Friendly, positive | "I'm happy to help!" |
| big_smile | Happy | Very positive, excited | "That's fantastic!" |
| laugh | Happy | Amused, joyful | "Haha! That's great!" |
| cheerful | Happy | Generally upbeat | "Wonderful news!" |
| sad | Sad | Unfortunate news | "I'm sorry to hear that" |
| frown | Sad | Displeasure | "Unfortunately..." |
| concerned | Sad | Worried sympathy | "That's concerning" |
| sympathetic | Sad | Empathetic | "I understand your pain" |
| angry | Angry | Strong displeasure | "This is outrageous!" |
| frustrated | Angry | Annoyed | "This is frustrating" |
| stern | Angry | Serious warning | "You must not do that" |
| annoyed | Angry | Mild irritation | "That's annoying" |
| surprised | Surprised | Unexpected info | "Wow! Really?" |
| shocked | Surprised | Very surprised | "I can't believe it!" |
| amazed | Surprised | Wonder | "That's amazing!" |
| curious | Surprised | Interested | "Interesting!" |
| thinking | Thinking | Contemplating | "Let me think..." |
| pondering | Thinking | Deep thought | "Hmm, perhaps..." |
| confused | Thinking | Uncertain | "I'm not sure..." |
| contemplating | Thinking | Considering | "Well, maybe..." |
| confident | Confident | Certain | "Absolutely!" |
| proud | Confident | Achievement | "I'm proud of this" |
| determined | Confident | Resolved | "Definitely!" |
| focused | Confident | Concentrated | "Clearly, the answer is" |
| worried | Worried | Concern | "I'm worried about" |
| anxious | Worried | Nervous | "This makes me anxious" |
| nervous | Worried | Uneasy | "I'm a bit nervous" |
| scared | Worried | Fear | "That's scary!" |
| neutral | Neutral | Default | General statements |
| calm | Neutral | Relaxed | Factual information |
| idle | Neutral | Waiting | Between responses |
| listening | Neutral | Attentive | Receiving input |

## Expression Intensity Levels

### Low Intensity
- Subtle expressions
- Minimal animation
- Professional/formal contexts
- Background NPC interactions

**Examples:**
- smile (gentle)
- thinking (slight head tilt)
- neutral (minimal movement)

### Medium Intensity (Default)
- Noticeable expressions
- Standard animation
- Most conversational contexts
- Main NPC interactions

**Examples:**
- big_smile (clear smile)
- surprised (raised eyebrows)
- thinking (hand on chin)

### High Intensity
- Exaggerated expressions
- Dramatic animation
- Emotional moments
- Important story beats

**Examples:**
- laugh (full animation)
- shocked (very wide eyes)
- angry (strong gestures)

## Animation Timing Recommendations

### Short Expressions (< 1 second)
- Blink
- Eyebrow raise
- Quick smile

### Medium Expressions (1-3 seconds)
- Smile
- Thinking
- Neutral transitions

### Long Expressions (3-5 seconds)
- Laugh
- Deep thought
- Complex emotions

### Sustained Expressions (5+ seconds)
- Idle/Listening
- Waiting
- Background states

## Expression Transition Matrix

Shows which expressions naturally flow into each other:

```
FROM/TO    | Happy | Sad | Angry | Surprised | Thinking | Confident | Worried | Neutral
-----------|-------|-----|-------|-----------|----------|-----------|---------|--------
Happy      | ✓     | △   | ✗     | ✓         | ○        | ✓         | △       | ✓
Sad        | △     | ✓   | ○     | △         | ✓        | ✗         | ✓       | ✓
Angry      | △     | ○   | ✓     | △         | ○        | ○         | ○       | △
Surprised  | ✓     | ○   | ○     | ✓         | ✓        | ○         | ○       | ✓
Thinking   | ○     | ○   | ○     | ○         | ✓        | ✓         | ○       | ✓
Confident  | ✓     | △   | △     | ○         | ○        | ✓         | ✗       | ✓
Worried    | △     | ✓   | ○     | ○         | ✓        | ✗         | ✓       | ○
Neutral    | ✓     | ✓   | ✓     | ✓         | ✓        | ✓         | ✓       | ✓

✓ = Natural transition (smooth)
○ = Possible transition (neutral)
△ = Abrupt transition (needs blend)
✗ = Very abrupt (avoid if possible)
```

## Blend Time Recommendations

Based on transition types:

- **Natural (✓)**: 0.2-0.5 seconds
- **Possible (○)**: 0.5-1.0 seconds
- **Abrupt (△)**: 1.0-1.5 seconds
- **Very Abrupt (✗)**: 1.5-2.0 seconds (add intermediate expression)

## Context-Specific Expression Sets

### Helpful Assistant NPC
Primary expressions:
- smile, cheerful, thinking, confident, neutral

Rare expressions:
- angry, scared, frustrated

### Wise Elder NPC
Primary expressions:
- thinking, contemplating, confident, neutral, calm

Secondary expressions:
- concerned, sympathetic, proud

### Anxious Character NPC
Primary expressions:
- worried, nervous, anxious, thinking, surprised

Secondary expressions:
- neutral, scared, confused

### Enthusiastic Guide NPC
Primary expressions:
- big_smile, cheerful, surprised, amazed, confident

Secondary expressions:
- thinking, happy, excited

## Technical Animation Parameters

### Morph Target / Blend Shape Values

Example for Unity/Unreal blend shapes:

```json
{
  "smile": {
    "mouth_smile": 0.8,
    "cheek_raise": 0.6,
    "eye_squint": 0.3
  },
  "thinking": {
    "brow_raise": 0.5,
    "eye_narrow": 0.4,
    "mouth_press": 0.3,
    "head_tilt": 15.0
  },
  "surprised": {
    "eye_wide": 1.0,
    "brow_raise": 0.9,
    "mouth_open": 0.5
  },
  "sad": {
    "brow_inner_up": 0.7,
    "mouth_frown": 0.6,
    "eye_droop": 0.4
  }
}
```

### Skeletal Animation Parameters

For rigged characters:

```json
{
  "confident": {
    "spine_rotation": 5.0,
    "chest_lift": 0.3,
    "head_up": 10.0,
    "shoulders_back": 0.2
  },
  "worried": {
    "spine_rotation": -3.0,
    "shoulders_forward": 0.4,
    "head_down": 5.0
  }
}
```

## Platform-Specific Implementation Notes

### Unity
- Use Animator Controller with blend trees
- Create transitions between expression states
- Use Animation Events for expression changes
- Consider using Timeline for complex sequences

### Unreal Engine
- Use Animation Blueprints
- Implement blend spaces for smooth transitions
- Use Animation Montages for discrete expressions
- Consider Control Rig for procedural expressions

### Web/Three.js
- Use morph targets for facial expressions
- Implement TWEEN.js for smooth transitions
- Consider using facial-animation-engine libraries
- Optimize for real-time performance

### Native Apps
- Use platform-specific animation frameworks
- Consider using ARKit/ARCore for advanced facial tracking
- Optimize for mobile performance
- Implement expression caching

## Performance Optimization Tips

1. **Preload Expressions**: Cache common expression animations
2. **Use LOD**: Reduce expression complexity for distant NPCs
3. **Batch Updates**: Update multiple NPCs together
4. **Interpolation**: Use smooth interpolation, not instant changes
5. **Priority System**: Update important NPCs more frequently
6. **Expression Pooling**: Reuse animation instances
7. **Async Updates**: Don't block rendering for expression changes

## Accessibility Considerations

1. **Subtitles**: Always include text with expressions
2. **Audio Cues**: Consider adding subtle audio for expression changes
3. **Visual Indicators**: Use icons or text labels for expressions
4. **Contrast**: Ensure expressions are visible in all lighting
5. **Colorblind Mode**: Don't rely solely on color for emotion
6. **Reduced Motion**: Provide option to minimize animations

## Testing Checklist

- [ ] All expressions render correctly
- [ ] Transitions are smooth
- [ ] Expression matches audio sentiment
- [ ] Performance is acceptable (60+ FPS)
- [ ] Network latency handled gracefully
- [ ] Expressions work in all lighting conditions
- [ ] Mobile devices supported
- [ ] Accessibility features implemented
- [ ] Expression data logged for debugging
- [ ] Edge cases handled (empty text, errors, etc.)

## Expression Priority System

For simultaneous emotions, use this priority order:

1. **Surprised** (highest priority - immediate reactions)
2. **Angry** (strong emotions override subtle ones)
3. **Worried** (concern is important)
4. **Happy** (positive emotions)
5. **Sad** (lower arousal emotions)
6. **Confident** (cognitive states)
7. **Thinking** (neutral cognitive)
8. **Neutral** (default fallback)

## Sample Expression Sequences

### Greeting Sequence
1. idle → neutral (0.5s)
2. neutral → smile (0.3s)
3. smile → cheerful (0.5s)
4. cheerful → smile (0.4s)
5. smile → neutral (0.3s)

### Problem-Solving Sequence
1. listening → thinking (0.5s)
2. thinking → pondering (0.6s)
3. pondering → thinking (0.4s)
4. thinking → confident (0.5s)
5. confident → smile (0.3s)

### Sympathetic Response Sequence
1. listening → concerned (0.5s)
2. concerned → sad (0.4s)
3. sad → sympathetic (0.5s)
4. sympathetic → concerned (0.3s)
5. concerned → neutral (0.5s)
