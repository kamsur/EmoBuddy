using System.Collections;

using UnityEngine;
using UnityEngine.EventSystems;

public class Gardener : MonoBehaviour
{
    // 1. REFERENCES
    [Header("Required References")]
    public Camera mainCamera;
    public GameObject wateringCanModel;
    public LayerMask soilLayer; // <-- ADD THIS LINE
    public Transform waterSpoutPosition; // Where water particles spawn (tip of watering can)

    [Header("Watering Settings")]
    public float wateringMoveSpeed = 8f;
    public float wateringDuration = 1.0f;
    public Vector3 wateringOffset = new Vector3(0, 0.75f, 0);
    
    [Header("Water Effect")]
    public bool showWaterEffect = true;
    public Color waterColor = new Color(0.4f, 0.7f, 1f, 1f); // Bright blue water

    // 2. STATE
    private bool isWatering = false;
    private Vector3 wateringCanHomePos;
    private Quaternion wateringCanHomeRot;
    private ParticleSystem waterParticles;

    void Start()
    {
        Debug.Log("Gardener script started!");
        
        if (wateringCanModel != null)
        {
            wateringCanHomePos = wateringCanModel.transform.position;
            wateringCanHomeRot = wateringCanModel.transform.rotation;
            Debug.Log("Watering can initialized at position: " + wateringCanHomePos);
            
            // Create water particle system
            if (showWaterEffect)
            {
                CreateWaterParticleSystem();
            }
        }
        else
        {
            Debug.LogError("Watering Can Model is not assigned in the Gardener script!");
        }

        if (mainCamera == null)
        {
            Debug.LogError("Main Camera is not assigned in the Gardener script!");
        }
        else
        {
            Debug.Log("Main Camera assigned successfully.");
        }
        
        Debug.Log("Soil Layer Mask value: " + soilLayer.value);
    }

    void CreateWaterParticleSystem()
    {
        // Create a new GameObject for the particle system
        GameObject particleObj = new GameObject("WaterParticles");
        particleObj.transform.SetParent(wateringCanModel.transform);
        
        // Position it at the spout, or slightly forward if no spout specified
        if (waterSpoutPosition != null)
        {
            particleObj.transform.position = waterSpoutPosition.position;
            particleObj.transform.rotation = waterSpoutPosition.rotation;
        }
        else
        {
            // Position at the handle edge/spout of the watering can
            particleObj.transform.localPosition = new Vector3(0.8f, 0.2f, 0);
            particleObj.transform.localRotation = Quaternion.Euler(60, 0, 0); // Angled down
        }
        
        // Add and configure the particle system
        waterParticles = particleObj.AddComponent<ParticleSystem>();
        
        var main = waterParticles.main;
        main.startLifetime = 0.5f;
        main.startSpeed = 4f;
        main.startSize = 0.05f;
        main.startColor = waterColor;
        main.gravityModifier = 2.5f;
        main.maxParticles = 200;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        
        // Set render mode to fix pink color issue
        var renderer = waterParticles.GetComponent<ParticleSystemRenderer>();
        renderer.material = new Material(Shader.Find("Particles/Standard Unlit"));
        renderer.material.SetColor("_Color", waterColor);
        renderer.material.EnableKeyword("_ALPHABLEND_ON");
        renderer.renderMode = ParticleSystemRenderMode.Billboard;
        
        var emission = waterParticles.emission;
        emission.rateOverTime = 80;
        
        var shape = waterParticles.shape;
        shape.shapeType = ParticleSystemShapeType.Cone;
        shape.angle = 15f; // Wider spread for realistic water pour
        shape.radius = 0.05f;
        shape.radiusThickness = 0.5f; // Makes particles spread from center to edge
        
        // Collision with ground
        var collision = waterParticles.collision;
        collision.enabled = true;
        collision.type = ParticleSystemCollisionType.World;
        collision.mode = ParticleSystemCollisionMode.Collision3D;
        collision.dampen = 0.5f;
        collision.bounce = 0.1f;
        collision.lifetimeLoss = 0.3f;
        
        // Make particles fade out
        var colorOverLifetime = waterParticles.colorOverLifetime;
        colorOverLifetime.enabled = true;
        Gradient gradient = new Gradient();
        gradient.SetKeys(
            new GradientColorKey[] { 
                new GradientColorKey(waterColor, 0.0f), 
                new GradientColorKey(waterColor, 1.0f) 
            },
            new GradientAlphaKey[] { 
                new GradientAlphaKey(0.8f, 0.0f), 
                new GradientAlphaKey(0.0f, 1.0f) 
            }
        );
        colorOverLifetime.color = gradient;
        
        // Start with particles disabled
        waterParticles.Stop();
        
        Debug.Log("Water particle system created!");
    }

    void Update()
    {
        if (Input.GetMouseButtonDown(0) && !isWatering)
        {
            Debug.Log("Mouse clicked!");
            
            if (EventSystem.current.IsPointerOverGameObject())
            {
                Debug.Log("Click was over UI element, ignoring.");
                return;
            }

            Ray ray = mainCamera.ScreenPointToRay(Input.mousePosition);
            RaycastHit hit;

            Debug.Log("Casting ray from mouse position: " + Input.mousePosition);
            
            // First, try raycast on ALL layers to see what we're hitting
            if (Physics.Raycast(ray, out hit, 100f))
            {
                Debug.Log("GENERAL Raycast hit: " + hit.collider.gameObject.name + " on layer: " + LayerMask.LayerToName(hit.collider.gameObject.layer));
            }
            
            // --- THIS IS THE MODIFIED LINE ---
            // It now ONLY looks for objects on the 'soilLayer'
            if (Physics.Raycast(ray, out hit, 100f, soilLayer)) // 100f is max distance
            {
                Debug.Log("Raycast HIT something! Object: " + hit.collider.gameObject.name + " at position: " + hit.point);
                
                // We no longer need to check the component, because we know
                // only soil patches are on this layer.
                GrowableSpot growable = hit.collider.GetComponent<GrowableSpot>();

                if (growable != null) // Still a good safety check
                {
                    Debug.Log("Found GrowableSpot component! Starting watering sequence.");
                    StartCoroutine(WaterTheSpot(growable, hit.point));
                }
                else
                {
                    Debug.LogWarning("Hit object has no GrowableSpot component!");
                }
            }
            else
            {
                Debug.Log("Raycast MISSED - no object with soil layer was hit.");
            }
        }
    }

    private IEnumerator WaterTheSpot(GrowableSpot growable, Vector3 hitPoint)
    {
        Debug.Log("=== Starting WaterTheSpot Coroutine ===");
        isWatering = true;
        
        // Make sure watering can is visible
        wateringCanModel.SetActive(true);
        
        // Get CURRENT position as the starting point (in case it was moved in editor)
        Vector3 originalPos = wateringCanModel.transform.position;
        Quaternion originalRot = wateringCanModel.transform.rotation;
        
        Debug.Log("Original position: " + originalPos);
        Debug.Log("Watering can current Y: " + wateringCanModel.transform.position.y);

        // --- 1. Move to position above the clicked soil patch ---
        Vector3 targetPosAboveSoil = hitPoint + new Vector3(0, 1.5f, 0); // Position above the soil
        
        Debug.Log("Moving to position above soil: " + targetPosAboveSoil);
        
        float moveTimer = 0;
        float moveDuration = 0.8f; // Time to move to soil patch
        
        // Move watering can to above the soil patch
        while (moveTimer < moveDuration)
        {
            float t = moveTimer / moveDuration;
            wateringCanModel.transform.position = Vector3.Lerp(originalPos, targetPosAboveSoil, t);
            
            if (Time.frameCount % 10 == 0)
            {
                Debug.Log("Moving to soil - Progress: " + (t * 100f).ToString("F1") + "%, Current pos: " + wateringCanModel.transform.position);
            }
            
            moveTimer += Time.deltaTime;
            yield return null;
        }
        
        // Ensure final position
        wateringCanModel.transform.position = targetPosAboveSoil;
        
        Debug.Log("Reached position above soil!");

        // --- 2. Tilt the watering can to pour ---
        // Simply tilt forward from current rotation, don't look at the target
        Quaternion tiltedRotation = originalRot * Quaternion.Euler(45, 0, 0); // Tilt forward 45 degrees

        Debug.Log("Tilting watering can to pour");

        float tiltTimer = 0;
        float tiltDuration = 0.5f;
        
        // Animate tilt
        while (tiltTimer < tiltDuration)
        {
            float t = tiltTimer / tiltDuration;
            wateringCanModel.transform.rotation = Quaternion.Lerp(originalRot, tiltedRotation, t);
            
            tiltTimer += Time.deltaTime;
            yield return null;
        }
        
        wateringCanModel.transform.rotation = tiltedRotation;
        
        Debug.Log("Tilt complete! Starting water pour.");

        // --- 3. Pour water (pause at tilted position) ---
        Debug.Log("Watering can pouring! Calling Water() on GrowableSpot.");
        
        // Start water particles
        if (waterParticles != null)
        {
            waterParticles.Play();
            Debug.Log("Water particles started!");
        }
        
        growable.Water();
        
        yield return new WaitForSeconds(wateringDuration);
        
        // Stop water particles
        if (waterParticles != null)
        {
            waterParticles.Stop();
            Debug.Log("Water particles stopped!");
        }

        // --- 4. Return to upright position ---
        Debug.Log("Returning to upright rotation");
        
        float untiltTimer = 0;
        float untiltDuration = 0.5f;
        
        while (untiltTimer < untiltDuration)
        {
            float t = untiltTimer / untiltDuration;
            wateringCanModel.transform.rotation = Quaternion.Lerp(tiltedRotation, originalRot, t);
            
            untiltTimer += Time.deltaTime;
            yield return null;
        }
        
        wateringCanModel.transform.rotation = originalRot;

        // --- 5. Return to original position ---
        Debug.Log("Returning watering can to original position");
        
        float returnTimer = 0;
        float returnDuration = 0.8f;
        
        while (returnTimer < returnDuration)
        {
            float t = returnTimer / returnDuration;
            wateringCanModel.transform.position = Vector3.Lerp(targetPosAboveSoil, originalPos, t);
            
            if (Time.frameCount % 10 == 0)
            {
                Debug.Log("Returning - Progress: " + (t * 100f).ToString("F1") + "%, Current pos: " + wateringCanModel.transform.position);
            }
            
            returnTimer += Time.deltaTime;
            yield return null;
        }
        
        // Ensure back at original
        wateringCanModel.transform.position = originalPos;
        wateringCanModel.transform.rotation = originalRot;
        
        Debug.Log("Return complete! Final position: " + wateringCanModel.transform.position);

        // --- 6. Clean up ---
        isWatering = false;
        Debug.Log("=== Watering sequence complete! ===");
    }
}