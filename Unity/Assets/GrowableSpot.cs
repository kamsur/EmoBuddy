//using System.Diagnostics;
using UnityEngine;

public class GrowableSpot : MonoBehaviour
{
    // Assign these in the Inspector
    public GameObject smallGrass;
    public GameObject tallGrass;
    public GameObject tulip;

    private int clickCount = 0;

    void Start()
    {
        // Hide all plants at start
        if (smallGrass != null) smallGrass.SetActive(false);
        if (tallGrass != null) tallGrass.SetActive(false);
        if (tulip != null) tulip.SetActive(false);
        
        Debug.Log("GrowableSpot initialized - all plants hidden");
    }

    public void Water()
    {
        clickCount++;
        Debug.Log("Click " + clickCount + " on " + gameObject.name);

        if (clickCount == 1)
        {
            // First click: show small grass
            if (smallGrass != null)
            {
                smallGrass.SetActive(true);
                Debug.Log("Small grass visible");
            }
        }
        else if (clickCount == 2)
        {
            // Second click: hide small grass, show tall grass
            if (smallGrass != null) smallGrass.SetActive(false);
            if (tallGrass != null)
            {
                tallGrass.SetActive(true);
                Debug.Log("Tall grass visible");
            }
        }
        else if (clickCount == 3)
        {
            // Third click: show tulip (keep tall grass)
            if (tulip != null)
            {
                tulip.SetActive(true);
                Debug.Log("Tulip visible");
            }
        }
        else
        {
            Debug.Log("Already fully grown!");
        }
    }
}
