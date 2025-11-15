using UnityEngine;
using System;
using System.Collections;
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
    public bool debugMode = false;
    
    [Header("Expression Blend Shape Mapping")]
    [Tooltip("Configure these indices based on your 3D model's blend shapes")]
    public int smileBlendShapeIndex = 0;
    public int frownBlendShapeIndex = 1;
    public int surprisedBlendShapeIndex = 2;
    public int angryBlendShapeIndex = 3;
    public int thinkingBlendShapeIndex = 4;
    
    private ExpressionData currentExpression;
    private float expressionTimer = 0f;
    
    // Blend shape indices mapping
    private Dictionary<string, int> blendShapeIndices;
    
    // Animator parameter names (if using Animator)
    private readonly string ANIM_EXPRESSION = "Expression";
    private readonly string ANIM_INTENSITY = "Intensity";
    private readonly string ANIM_EMOTION = "Emotion";
    
    void Start()
    {
        InitializeBlendShapeMapping();
        
        if (animator == null)
        {
            animator = GetComponent<Animator>();
        }
        
        if (faceMesh == null)
        {
            faceMesh = GetComponentInChildren<SkinnedMeshRenderer>();
        }
        
        if (debugMode)
        {
            Debug.Log("NPCExpressionController initialized. Animator: " + (animator != null) + ", FaceMesh: " + (faceMesh != null));
        }
    }
    
    void InitializeBlendShapeMapping()
    {
        blendShapeIndices = new Dictionary<string, int>()
        {
            // Happy expressions
            {"smile", smileBlendShapeIndex},
            {"big_smile", smileBlendShapeIndex},
            {"laugh", smileBlendShapeIndex},
            {"cheerful", smileBlendShapeIndex},
            
            // Sad expressions
            {"sad", frownBlendShapeIndex},
            {"frown", frownBlendShapeIndex},
            {"concerned", frownBlendShapeIndex},
            {"sympathetic", frownBlendShapeIndex},
            
            // Angry expressions
            {"angry", angryBlendShapeIndex},
            {"frustrated", angryBlendShapeIndex},
            {"stern", angryBlendShapeIndex},
            {"annoyed", angryBlendShapeIndex},
            
            // Surprised expressions
            {"surprised", surprisedBlendShapeIndex},
            {"shocked", surprisedBlendShapeIndex},
            {"amazed", surprisedBlendShapeIndex},
            {"curious", surprisedBlendShapeIndex},
            
            // Thinking expressions
            {"thinking", thinkingBlendShapeIndex},
            {"pondering", thinkingBlendShapeIndex},
            {"confused", thinkingBlendShapeIndex},
            {"contemplating", thinkingBlendShapeIndex},
            
            // Neutral/default
            {"neutral", -1},
            {"calm", -1},
            {"idle", -1},
            {"listening", -1}
        };
    }
    
    void Update()
    {
        // Auto-reset to neutral after expression duration
        if (expressionTimer > 0)
        {
            expressionTimer -= Time.deltaTime;
            if (expressionTimer <= 0)
            {
                SetExpression("neutral", "neutral", 1.0f, "low");
            }
        }
    }
    
    public void ApplyExpression(string jsonData)
    {
        try
        {
            ExpressionData data = JsonUtility.FromJson<ExpressionData>(jsonData);
            if (data != null)
            {
                SetExpression(data.expression, data.emotion, data.confidence, data.intensity);
                currentExpression = data;
            }
        }
        catch (Exception e)
        {
            Debug.LogError("Failed to parse expression JSON: " + e.Message);
        }
    }
    
    private void SetExpression(string expression, string emotion, float confidence, string intensity)
    {
        // Reset expression timer
        expressionTimer = expressionDuration;
        
        float intensityValue = GetIntensityValue(intensity);
        
        // Apply to Animator if available and has a valid controller
        if (animator != null && animator.runtimeAnimatorController != null)
        {
            animator.SetTrigger(expression);
            animator.SetFloat(ANIM_INTENSITY, intensityValue);
        }
        
        // Apply to blend shapes if available
        if (faceMesh != null && faceMesh.sharedMesh != null && blendShapeIndices.ContainsKey(expression))
        {
            int blendShapeIndex = blendShapeIndices[expression];
            if (blendShapeIndex >= 0 && blendShapeIndex < faceMesh.sharedMesh.blendShapeCount)
            {
                float targetWeight = intensityValue * 100f * confidence;
                StartCoroutine(AnimateBlendShape(blendShapeIndex, targetWeight, transitionSpeed));
            }
        }
        
        if (debugMode)
        {
            Debug.Log($"NPC Expression: {expression} ({emotion}) - Confidence: {confidence:P0}, Intensity: {intensity}");
        }
    }
    
    private float GetIntensityValue(string intensity)
    {
        switch (intensity.ToLower())
        {
            case "low": return 0.3f;
            case "high": return 1.0f;
            case "medium":
            default: return 0.6f;
        }
    }
    
    private IEnumerator AnimateBlendShape(int index, float targetWeight, float speed)
    {
        float currentWeight = faceMesh.GetBlendShapeWeight(index);
        float elapsedTime = 0f;
        
        while (elapsedTime < 1f / speed)
        {
            elapsedTime += Time.deltaTime;
            float t = Mathf.Clamp01(elapsedTime * speed);
            float newWeight = Mathf.Lerp(currentWeight, targetWeight, t);
            faceMesh.SetBlendShapeWeight(index, newWeight);
            yield return null;
        }
        
        faceMesh.SetBlendShapeWeight(index, targetWeight);
    }
    
    // Public method to manually trigger expressions (useful for testing)
    public void TestExpression(string expressionName)
    {
        SetExpression(expressionName, "test", 1.0f, "medium");
    }
    
    // Reset all blend shapes to neutral
    public void ResetToNeutral()
    {
        if (faceMesh != null && faceMesh.sharedMesh != null)
        {
            for (int i = 0; i < faceMesh.sharedMesh.blendShapeCount; i++)
            {
                StartCoroutine(AnimateBlendShape(i, 0f, transitionSpeed * 2));
            }
        }
        
        if (animator != null && animator.runtimeAnimatorController != null)
        {
            animator.SetTrigger("neutral");
        }
    }
}
