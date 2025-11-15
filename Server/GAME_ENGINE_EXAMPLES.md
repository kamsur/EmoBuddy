# Quick Start Examples for Game Engines

## Unity C# Integration

### Basic Expression Controller

```csharp
using UnityEngine;
using System;
using System.Collections.Generic;

[Serializable]
public class ExpressionData
{
    public string expression;
    public string emotion;
    public float confidence;
    public string intensity;
    public Dictionary<string, float> all_emotions;
}

public class NPCExpressionController : MonoBehaviour
{
    [Header("Animation Components")]
    public Animator animator;
    public SkinnedMeshRenderer faceMesh;
    
    [Header("Expression Settings")]
    public float transitionSpeed = 2.0f;
    public float expressionDuration = 2.0f;
    
    private ExpressionData currentExpression;
    private float expressionTimer = 0f;
    
    // Blend shape indices (configure based on your model)
    private Dictionary<string, int> blendShapeIndices = new Dictionary<string, int>()
    {
        {"smile", 0},
        {"frown", 1},
        {"surprised", 2},
        {"angry", 3},
        {"thinking", 4}
    };
    
    void Start()
    {
        if (animator == null)
            animator = GetComponent<Animator>();
        if (faceMesh == null)
            faceMesh = GetComponentInChildren<SkinnedMeshRenderer>();
    }
    
    void Update()
    {
        // Auto-reset to neutral after expression duration
        if (expressionTimer > 0)
        {
            expressionTimer -= Time.deltaTime;
            if (expressionTimer <= 0)
            {
                SetExpression("neutral", "neutral", 1.0f, "medium");
            }
        }
    }
    
    public void ApplyExpression(string jsonData)
    {
        try
        {
            ExpressionData data = JsonUtility.FromJson<ExpressionData>(jsonData);
            SetExpression(data.expression, data.emotion, data.confidence, data.intensity);
            currentExpression = data;
        }
        catch (Exception e)
        {
            Debug.LogError($"Failed to parse expression data: {e.Message}");
        }
    }
    
    private void SetExpression(string expression, string emotion, float confidence, string intensity)
    {
        // Reset expression timer
        expressionTimer = expressionDuration;
        
        // Apply animation trigger
        if (animator != null)
        {
            animator.SetTrigger(expression);
            animator.SetFloat("Intensity", GetIntensityValue(intensity));
        }
        
        // Apply blend shapes if available
        if (faceMesh != null && blendShapeIndices.ContainsKey(expression))
        {
            StartCoroutine(AnimateBlendShape(blendShapeIndices[expression], 
                                            confidence * 100f, 
                                            transitionSpeed));
        }
        
        Debug.Log($"NPC Expression: {expression} ({emotion}) - Confidence: {confidence:P0}");
    }
    
    private float GetIntensityValue(string intensity)
    {
        switch (intensity.ToLower())
        {
            case "low": return 0.3f;
            case "high": return 1.0f;
            default: return 0.6f; // medium
        }
    }
    
    private System.Collections.IEnumerator AnimateBlendShape(int index, float targetWeight, float speed)
    {
        float currentWeight = faceMesh.GetBlendShapeWeight(index);
        float elapsed = 0f;
        
        while (elapsed < 1f)
        {
            elapsed += Time.deltaTime * speed;
            float newWeight = Mathf.Lerp(currentWeight, targetWeight, elapsed);
            faceMesh.SetBlendShapeWeight(index, newWeight);
            yield return null;
        }
    }
}
```

### Network Client Integration

```csharp
using UnityEngine;
using System;
using System.Net.Sockets;
using System.Text;

public class NPCNetworkClient : MonoBehaviour
{
    [Header("Server Settings")]
    public string serverHost = "localhost";
    public int serverPort = 9999;
    
    [Header("References")]
    public NPCExpressionController expressionController;
    public AudioSource audioSource;
    
    private TcpClient client;
    private NetworkStream stream;
    
    public void ConnectToServer()
    {
        try
        {
            client = new TcpClient(serverHost, serverPort);
            stream = client.GetStream();
            Debug.Log("Connected to NPC expression server");
        }
        catch (Exception e)
        {
            Debug.LogError($"Failed to connect: {e.Message}");
        }
    }
    
    public void ReceiveResponse(bool isStreaming = false)
    {
        if (stream == null || !stream.CanRead)
            return;
        
        try
        {
            if (isStreaming)
            {
                ReceiveStreamingResponse();
            }
            else
            {
                ReceiveNonStreamingResponse();
            }
        }
        catch (Exception e)
        {
            Debug.LogError($"Error receiving response: {e.Message}");
        }
    }
    
    private void ReceiveNonStreamingResponse()
    {
        // Read audio length (4 bytes)
        byte[] audioLengthBytes = new byte[4];
        stream.Read(audioLengthBytes, 0, 4);
        int audioLength = BitConverter.ToInt32(audioLengthBytes, 0);
        
        // Read expression length (4 bytes)
        byte[] expressionLengthBytes = new byte[4];
        stream.Read(expressionLengthBytes, 0, 4);
        int expressionLength = BitConverter.ToInt32(expressionLengthBytes, 0);
        
        // Read expression JSON
        byte[] expressionBytes = new byte[expressionLength];
        stream.Read(expressionBytes, 0, expressionLength);
        string expressionJson = Encoding.UTF8.GetString(expressionBytes);
        
        // Apply expression
        expressionController.ApplyExpression(expressionJson);
        
        // Read audio data
        byte[] audioData = new byte[audioLength];
        int received = 0;
        while (received < audioLength)
        {
            int bytesRead = stream.Read(audioData, received, audioLength - received);
            received += bytesRead;
        }
        
        // Play audio (convert WAV to AudioClip)
        AudioClip clip = ConvertWavToAudioClip(audioData);
        audioSource.clip = clip;
        audioSource.Play();
    }
    
    private void ReceiveStreamingResponse()
    {
        while (true)
        {
            // Read audio length (4 bytes)
            byte[] audioLengthBytes = new byte[4];
            stream.Read(audioLengthBytes, 0, 4);
            int audioLength = BitConverter.ToInt32(audioLengthBytes, 0);
            
            // Read last part flag (1 byte)
            byte[] lastPartFlagBytes = new byte[1];
            stream.Read(lastPartFlagBytes, 0, 1);
            int lastPartFlag = lastPartFlagBytes[0];
            
            // Read expression length (4 bytes)
            byte[] expressionLengthBytes = new byte[4];
            stream.Read(expressionLengthBytes, 0, 4);
            int expressionLength = BitConverter.ToInt32(expressionLengthBytes, 0);
            
            // Read expression JSON
            byte[] expressionBytes = new byte[expressionLength];
            stream.Read(expressionBytes, 0, expressionLength);
            string expressionJson = Encoding.UTF8.GetString(expressionBytes);
            
            // Apply expression
            expressionController.ApplyExpression(expressionJson);
            
            // Read and play audio
            if (audioLength > 0)
            {
                byte[] audioData = new byte[audioLength];
                int received = 0;
                while (received < audioLength)
                {
                    int bytesRead = stream.Read(audioData, received, audioLength - received);
                    received += bytesRead;
                }
                
                AudioClip clip = ConvertWavToAudioClip(audioData);
                audioSource.PlayOneShot(clip);
            }
            
            // Check if this was the last part
            if (lastPartFlag == 1)
                break;
        }
    }
    
    private AudioClip ConvertWavToAudioClip(byte[] wavData)
    {
        // Simplified WAV conversion - implement proper WAV parsing for production
        // This is a placeholder - use a proper audio library
        AudioClip clip = AudioClip.Create("Response", 44100, 1, 44100, false);
        return clip;
    }
    
    void OnDestroy()
    {
        if (stream != null)
            stream.Close();
        if (client != null)
            client.Close();
    }
}
```

## Unreal Engine C++ Integration

### NPC Expression Component

```cpp
// NPCExpressionComponent.h
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Animation/AnimInstance.h"
#include "NPCExpressionComponent.generated.h"

USTRUCT(BlueprintType)
struct FExpressionData
{
    GENERATED_BODY()

    UPROPERTY(BlueprintReadOnly)
    FString Expression;

    UPROPERTY(BlueprintReadOnly)
    FString Emotion;

    UPROPERTY(BlueprintReadOnly)
    float Confidence;

    UPROPERTY(BlueprintReadOnly)
    FString Intensity;

    UPROPERTY(BlueprintReadOnly)
    TMap<FString, float> AllEmotions;
};

UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class YOURPROJECT_API UNPCExpressionComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UNPCExpressionComponent();

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Expression")
    UAnimInstance* AnimInstance;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Expression")
    float TransitionSpeed = 2.0f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Expression")
    float ExpressionDuration = 2.0f;

    UFUNCTION(BlueprintCallable, Category = "Expression")
    void ApplyExpression(const FString& JsonData);

    UFUNCTION(BlueprintCallable, Category = "Expression")
    void SetExpression(const FString& Expression, const FString& Emotion, 
                      float Confidence, const FString& Intensity);

protected:
    virtual void BeginPlay() override;
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, 
                              FActorComponentTickFunction* ThisTickFunction) override;

private:
    FExpressionData CurrentExpression;
    float ExpressionTimer = 0.0f;

    float GetIntensityValue(const FString& Intensity);
    void ParseExpressionJson(const FString& JsonData, FExpressionData& OutData);
};
```

### Implementation

```cpp
// NPCExpressionComponent.cpp
#include "NPCExpressionComponent.h"
#include "Json.h"
#include "JsonUtilities.h"

UNPCExpressionComponent::UNPCExpressionComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
}

void UNPCExpressionComponent::BeginPlay()
{
    Super::BeginPlay();
}

void UNPCExpressionComponent::TickComponent(float DeltaTime, ELevelTick TickType, 
                                           FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

    // Auto-reset to neutral after duration
    if (ExpressionTimer > 0)
    {
        ExpressionTimer -= DeltaTime;
        if (ExpressionTimer <= 0)
        {
            SetExpression(TEXT("neutral"), TEXT("neutral"), 1.0f, TEXT("medium"));
        }
    }
}

void UNPCExpressionComponent::ApplyExpression(const FString& JsonData)
{
    FExpressionData Data;
    ParseExpressionJson(JsonData, Data);
    
    SetExpression(Data.Expression, Data.Emotion, Data.Confidence, Data.Intensity);
    CurrentExpression = Data;
}

void UNPCExpressionComponent::SetExpression(const FString& Expression, 
                                           const FString& Emotion, 
                                           float Confidence, 
                                           const FString& Intensity)
{
    ExpressionTimer = ExpressionDuration;
    
    if (AnimInstance)
    {
        // Set animation parameters
        AnimInstance->Montage_Play(/* Get montage by expression name */);
        
        float IntensityValue = GetIntensityValue(Intensity);
        // Set blend parameters, etc.
    }
    
    UE_LOG(LogTemp, Log, TEXT("NPC Expression: %s (%s) - Confidence: %.2f"), 
           *Expression, *Emotion, Confidence);
}

float UNPCExpressionComponent::GetIntensityValue(const FString& Intensity)
{
    if (Intensity.Equals(TEXT("low")))
        return 0.3f;
    else if (Intensity.Equals(TEXT("high")))
        return 1.0f;
    else
        return 0.6f; // medium
}

void UNPCExpressionComponent::ParseExpressionJson(const FString& JsonData, 
                                                 FExpressionData& OutData)
{
    TSharedPtr<FJsonObject> JsonObject;
    TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonData);
    
    if (FJsonSerializer::Deserialize(Reader, JsonObject) && JsonObject.IsValid())
    {
        OutData.Expression = JsonObject->GetStringField(TEXT("expression"));
        OutData.Emotion = JsonObject->GetStringField(TEXT("emotion"));
        OutData.Confidence = JsonObject->GetNumberField(TEXT("confidence"));
        OutData.Intensity = JsonObject->GetStringField(TEXT("intensity"));
        
        // Parse all_emotions map
        const TSharedPtr<FJsonObject>* EmotionsObject;
        if (JsonObject->TryGetObjectField(TEXT("all_emotions"), EmotionsObject))
        {
            for (const auto& Pair : (*EmotionsObject)->Values)
            {
                OutData.AllEmotions.Add(Pair.Key, Pair.Value->AsNumber());
            }
        }
    }
}
```

## Godot GDScript Integration

```gdscript
# NPCExpressionController.gd
extends Node

@export var animation_player: AnimationPlayer
@export var skeleton_3d: Skeleton3D
@export var transition_speed: float = 2.0
@export var expression_duration: float = 2.0

var current_expression: Dictionary = {}
var expression_timer: float = 0.0

# Blend shape indices (configure based on your model)
var blend_shapes = {
    "smile": 0,
    "frown": 1,
    "surprised": 2,
    "angry": 3,
    "thinking": 4
}

func _ready():
    if not animation_player:
        animation_player = get_node_or_null("AnimationPlayer")

func _process(delta):
    if expression_timer > 0:
        expression_timer -= delta
        if expression_timer <= 0:
            set_expression("neutral", "neutral", 1.0, "medium")

func apply_expression(json_data: String):
    var json = JSON.new()
    var result = json.parse(json_data)
    
    if result == OK:
        var data = json.get_data()
        set_expression(
            data.get("expression", "neutral"),
            data.get("emotion", "neutral"),
            data.get("confidence", 1.0),
            data.get("intensity", "medium")
        )
        current_expression = data
    else:
        push_error("Failed to parse expression JSON")

func set_expression(expression: String, emotion: String, confidence: float, intensity: String):
    expression_timer = expression_duration
    
    # Play animation
    if animation_player and animation_player.has_animation(expression):
        animation_player.play(expression)
        animation_player.speed_scale = get_intensity_value(intensity)
    
    # Apply blend shapes
    if skeleton_3d and expression in blend_shapes:
        var blend_index = blend_shapes[expression]
        animate_blend_shape(blend_index, confidence * 100.0)
    
    print("NPC Expression: ", expression, " (", emotion, ") - Confidence: ", confidence)

func get_intensity_value(intensity: String) -> float:
    match intensity.to_lower():
        "low": return 0.3
        "high": return 1.0
        _: return 0.6  # medium

func animate_blend_shape(index: int, target_weight: float):
    # Implement smooth blend shape animation
    var tween = create_tween()
    var current_weight = skeleton_3d.get_bone_pose(index).origin.x
    tween.tween_property(skeleton_3d, "bones/" + str(index) + "/pose:origin:x", 
                        target_weight, 1.0 / transition_speed)
```

## JavaScript/Three.js Web Integration

```javascript
// NPCExpressionController.js
class NPCExpressionController {
    constructor(scene, model) {
        this.scene = scene;
        this.model = model;
        this.currentExpression = null;
        this.expressionTimer = 0;
        this.expressionDuration = 2000; // milliseconds
        this.transitionSpeed = 0.5;
        
        // Morph target indices (configure based on your model)
        this.morphTargets = {
            'smile': 0,
            'frown': 1,
            'surprised': 2,
            'angry': 3,
            'thinking': 4
        };
    }
    
    update(deltaTime) {
        if (this.expressionTimer > 0) {
            this.expressionTimer -= deltaTime;
            if (this.expressionTimer <= 0) {
                this.setExpression('neutral', 'neutral', 1.0, 'medium');
            }
        }
    }
    
    applyExpression(jsonData) {
        try {
            const data = JSON.parse(jsonData);
            this.setExpression(
                data.expression,
                data.emotion,
                data.confidence,
                data.intensity
            );
            this.currentExpression = data;
        } catch (error) {
            console.error('Failed to parse expression data:', error);
        }
    }
    
    setExpression(expression, emotion, confidence, intensity) {
        this.expressionTimer = this.expressionDuration;
        
        // Apply morph target animation
        if (this.model && this.morphTargets[expression] !== undefined) {
            const morphIndex = this.morphTargets[expression];
            this.animateMorphTarget(morphIndex, confidence);
        }
        
        console.log(`NPC Expression: ${expression} (${emotion}) - Confidence: ${(confidence * 100).toFixed(0)}%`);
    }
    
    animateMorphTarget(index, targetValue) {
        if (!this.model.morphTargetInfluences) return;
        
        const currentValue = this.model.morphTargetInfluences[index] || 0;
        
        // Use TWEEN.js or similar for smooth animation
        new TWEEN.Tween({ value: currentValue })
            .to({ value: targetValue }, 1000 / this.transitionSpeed)
            .onUpdate(function(obj) {
                this.model.morphTargetInfluences[index] = obj.value;
            }.bind(this))
            .start();
    }
    
    getIntensityValue(intensity) {
        switch (intensity.toLowerCase()) {
            case 'low': return 0.3;
            case 'high': return 1.0;
            default: return 0.6; // medium
        }
    }
}

// Usage example
const expressionController = new NPCExpressionController(scene, npcModel);

// In your animation loop
function animate() {
    requestAnimationFrame(animate);
    const deltaTime = clock.getDelta() * 1000;
    expressionController.update(deltaTime);
    TWEEN.update();
    renderer.render(scene, camera);
}

// When receiving data from server
socket.on('expression', (expressionJson) => {
    expressionController.applyExpression(expressionJson);
});
```

## Best Practices

1. **Smooth Transitions**: Always use interpolation between expressions
2. **Expression Duration**: Keep expressions visible for 2-3 seconds minimum
3. **Confidence Threshold**: Consider ignoring low-confidence expressions (<0.3)
4. **Fallback to Neutral**: Always return to neutral after expression duration
5. **Thread Safety**: Handle network data on appropriate threads
6. **Error Handling**: Always validate and parse JSON safely
7. **Performance**: Cache expression data and animations
8. **Testing**: Test with various emotional responses from the LLM

## Troubleshooting

- **Expressions not showing**: Check animation/blend shape names match your model
- **Jerky animations**: Increase transition speed or use better interpolation
- **Wrong timing**: Adjust expression duration based on audio length
- **Performance issues**: Optimize by caching and reducing update frequency
