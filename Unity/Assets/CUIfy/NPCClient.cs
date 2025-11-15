using System;
using System.Collections;
using System.Collections.Generic;
using System.Net.Sockets;
using UnityEngine;
using System.Text;
using TMPro;   // <-- add TextMeshPro
using UnityEngine.SceneManagement;  // <-- add Scene Management

public class NPCClient : MonoBehaviour
{
    public enum TextToSpeechModels
    {
        [InspectorName("Facebook TTS Model")] Local_TTS,
        [InspectorName("Amazon Polly Model")] Amazon_polly,
        [InspectorName("OpenAI TTS Model")] OpenAI_tts
    }
    public TextToSpeechModels TTSModel = TextToSpeechModels.OpenAI_tts;

    private string OpenAIVoice = "alloy";

    public enum LLMModels
    {
        [InspectorName("Base Model")] Local_base,
        [InspectorName("OpenAI GPT 3.5 Model")] OpenAI_gpt3_5_turbo,
        [InspectorName("OpenAI GPT 3.5 Model with Streaming mode")] OpenAI_gpt3_5_turbo_stream,
        [InspectorName("OpenAI GPT 4 Model")] OpenAI_gpt4_turbo,
        [InspectorName("OpenAI GPT 4 Model with Streaming mode")] OpenAI_gpt4_turbo_stream,
        [InspectorName("OpenAI GPT 4o Model")] OpenAI_gpt4o,
        [InspectorName("OpenAI GPT 4o Model with Streaming mode")] OpenAI_gpt4o_stream,
        [InspectorName("OpenAI GPT 4o-mini Model")] OpenAI_gpt4o_mini,
        [InspectorName("OpenAI GPT 4o-mini Model with Streaming mode")] OpenAI_gpt4o_mini_stream,
        [InspectorName("OpenAI Gemini Model")] Google_gemini,
        [InspectorName("HuggingFace Custom Model")] HuggingFace
    }
    public LLMModels LLM = LLMModels.OpenAI_gpt4o_mini_stream;
    public enum SpeechToTextModels
    {
        [InspectorName("Facebook STT Model")] Local_STT,
        [InspectorName("OpenAI Whisper Model")] OpenAI_whisper,
        [InspectorName("Amazon Transcribe Model")] Amazon_transcribe
    }
    public SpeechToTextModels STTModel = SpeechToTextModels.OpenAI_whisper;
    public string CustomLLM = "";
    [TextArea(5, 15)] public string systemPrompt = "";

    [Header("Server Settings")]
    public string serverIP = "127.0.0.1";
    public int serverPort = 9999;

    [Header("OpenAI")]
    public string SecretAPIKey = "";

    [Header("Amazon")]
    public string AccessKeyID = "";
    public string SecretKey = "";

    [Header("Google")]
    public string APIKey = "";

    [Header("Other Settings")]
    public bool storeHistory = true;
    public int recordTime = 10;

    [Header("NPC Expression")]
    public NPCExpressionController expressionController;

    [Header("LLM Debug / UI")]
    public string lastLLMText = "";
    public string lastEmotion = "";
    
    [Header("UI Elements")]
    public TMP_Text dialogueText;

    private bool isRecording = false;
    private AudioClip recordedClip;
    private TcpClient client;
    private NetworkStream stream;

    private byte[] lengthDataReceived = new byte[4];
    private int expectedDataLength = -1;

    private int expectedExpressionLength = -1;
    private byte[] receivedData;
    private byte[] receivedExpressionData;
    private int totalBytesRead = 0;
    private int totalExpressionBytesRead = 0;

    // NEW: emotion payload state
    private int expectedEmotionLength = -1;
    private byte[] receivedEmotionData;
    private int totalEmotionBytesRead = 0;

    private int expectedTextLength = -1;
    private byte[] receivedTextData;
    private int totalTextBytesRead = 0;

    private bool connectionEstablished = false;
    private IEnumerator coroutine;
    private float lastSentTime;
    private AudioSource audioSource;
    int lastPartFlag = 0;
    private Queue<AudioClip> audioQueue = new Queue<AudioClip>();

    void Start()
    {
        StartSocketConnection();
        audioSource = GetComponent<AudioSource>();
        if (audioSource == null)
        {
            audioSource = gameObject.AddComponent<AudioSource>();
        }
    }

    void Update()
    {
        if (Input.GetKeyDown(KeyCode.Space) && connectionEstablished)
        {
            if (!isRecording)
            {
                StartRecording();
            }
            else
            {
                StopRecording();
                SendReceiveRecordedAudio();
            }
        }
        if (!audioSource.isPlaying && audioQueue.Count > 0)
        {
            AudioClip clip = audioQueue.Dequeue();
            audioSource.PlayOneShot(clip);
        }
    }

    void StartSocketConnection()
    {
        try
        {
            client = new TcpClient(serverIP, serverPort);
            stream = client.GetStream();
            Debug.Log("Connected to Python server.");
            string message = "";
            if (LLM == LLMModels.HuggingFace)
                message = STTModel + "," + "HuggingFace_" + CustomLLM + "," + TTSModel;
            else
                message = STTModel + "," + LLM + "," + TTSModel;
            message += "," + SecretAPIKey + "," + AccessKeyID + "," + SecretKey + "," + APIKey;
            if (storeHistory)
                message += "," + "store";
            else
                message += "," + "nostore";
            message += "," + OpenAIVoice;
            message += "," + systemPrompt;
            byte[] messageData = System.Text.Encoding.ASCII.GetBytes(message);
            byte[] lengthData = BitConverter.GetBytes(messageData.Length);
            byte[] bytesDataWithLength = new byte[messageData.Length + lengthData.Length];
            lengthData.CopyTo(bytesDataWithLength, 0);
            messageData.CopyTo(bytesDataWithLength, lengthData.Length);
            stream.Write(bytesDataWithLength, 0, bytesDataWithLength.Length);
            Debug.Log("Message" + message + " sent to Python server.");
            Debug.Log("Save path: " + Application.persistentDataPath);
            InvokeRepeating("checkConnection", 0.1f, 0.1f);
        }
        catch (SocketException e)
        {
            Debug.Log("SocketException: " + e);
        }
    }

    void checkConnection()
    {
        byte[] buffer = new byte[3];
        if (stream.DataAvailable && stream.Read(buffer, 0, buffer.Length) == buffer.Length)
        {
            string response = System.Text.Encoding.ASCII.GetString(buffer);
            if (response == "!OK")
            {
                connectionEstablished = true;
                Debug.Log("Connection established with Python server.");
                CancelInvoke("checkConnection");
            }
            else
            {
                Debug.Log("Connection failed with Python server.");
                CancelInvoke("checkConnection");
            }
        }
    }

    void StartRecording()
    {
        isRecording = true;
        recordedClip = Microphone.Start(null, true, recordTime, 44100);
        coroutine = sendRecordingPart();
        StartCoroutine(coroutine);
    }

    IEnumerator sendRecordingPart()
    {
        int partNumber = 1;
        while (true)
        {
            yield return new WaitForSeconds(recordTime);
            string partFile = "Assets/recorded" + partNumber + ".wav";
            SavWav.Save(partFile, recordedClip);
            lastSentTime = Time.time;
            string filePath = Application.persistentDataPath + "/" + partFile;
            byte[] bytesData = System.IO.File.ReadAllBytes(filePath);
            Debug.Log("Audio data length: " + bytesData.Length + " bytes.");
            byte[] lengthData = BitConverter.GetBytes(bytesData.Length);
            byte[] finishedFlag = new byte[1] { 0 };
            byte[] bytesDataWithLength = new byte[bytesData.Length + lengthData.Length + 1];
            lengthData.CopyTo(bytesDataWithLength, 0);
            finishedFlag.CopyTo(bytesDataWithLength, lengthData.Length);
            bytesData.CopyTo(bytesDataWithLength, lengthData.Length + 1);
            stream.Write(bytesDataWithLength, 0, bytesDataWithLength.Length);
            Debug.Log("Audio data sent to Python server.");
        }
    }

    void StopRecording()
    {
        Microphone.End(null);
        StopCoroutine(coroutine);
        isRecording = false;
        string partFile = "Assets/recorded0.wav";
        var samples = new float[recordedClip.samples];
        int alreadySent = (int)((recordTime - (Time.time - lastSentTime)) * recordedClip.frequency * recordedClip.channels);
        recordedClip.GetData(samples, 0);
        for (int i = 0; i < alreadySent; i++)
        {
            samples[recordedClip.samples - i - 1] = 0;
        }
        recordedClip = AudioClip.Create("trimmed", recordedClip.samples, recordedClip.channels, recordedClip.frequency, false);
        recordedClip.SetData(samples, 0);
        SavWav.Save(partFile, recordedClip);
        string filePath = Application.persistentDataPath + "/" + partFile;
        byte[] bytesData = System.IO.File.ReadAllBytes(filePath);
        byte[] lengthData = BitConverter.GetBytes(bytesData.Length);
        byte[] finishedFlag = new byte[1] { 1 };
        byte[] bytesDataWithLength = new byte[bytesData.Length + lengthData.Length + 1];
        lengthData.CopyTo(bytesDataWithLength, 0);
        finishedFlag.CopyTo(bytesDataWithLength, lengthData.Length);
        bytesData.CopyTo(bytesDataWithLength, lengthData.Length + 1);
        stream.Write(bytesDataWithLength, 0, bytesDataWithLength.Length);
        Debug.Log("Audio data sent to Python server.");
    }

    private float[] ConvertByteToFloat(byte[] array)
    {
        float[] floatArr = new float[array.Length / 4];
        for (int i = 0; i < floatArr.Length; i++)
        {
            if (BitConverter.IsLittleEndian)
                Array.Reverse(array, i * 4, 4);
            floatArr[i] = BitConverter.ToSingle(array, i * 4);
        }
        return floatArr;
    }

    void SendReceiveRecordedAudio()
    {
        // Save audio to file and send to server
        string partFile = "Assets/recorded_final.wav";
        SavWav.Save(partFile, recordedClip);
        string filePath = Application.persistentDataPath + "/" + partFile;
        byte[] bytesData = System.IO.File.ReadAllBytes(filePath);
        byte[] lengthData = BitConverter.GetBytes(bytesData.Length);
        byte[] finishedFlag = new byte[1] { 1 };
        byte[] bytesDataWithLength = new byte[bytesData.Length + lengthData.Length + 1];
        lengthData.CopyTo(bytesDataWithLength, 0);
        finishedFlag.CopyTo(bytesDataWithLength, lengthData.Length);
        bytesData.CopyTo(bytesDataWithLength, lengthData.Length + 1);
        stream.Write(bytesDataWithLength, 0, bytesDataWithLength.Length);
        Debug.Log("Audio data sent to Python server.");
        
        // Always use non-streaming mode (receive complete response at once)
        InvokeRepeating("ReceiveData", 0.1f, 0.01f);
    }

    void ReceiveData()
{
    if (expectedDataLength == -1) // audio length
    {
        if (stream.DataAvailable && stream.Read(lengthDataReceived, 0, lengthDataReceived.Length) == lengthDataReceived.Length)
        {
            expectedDataLength = BitConverter.ToInt32(lengthDataReceived, 0);
            receivedData = new byte[expectedDataLength];
        }
    }
    else if (expectedExpressionLength == -1) // expression length
    {
        byte[] exprLengthData = new byte[4];
        if (stream.DataAvailable && stream.Read(exprLengthData, 0, exprLengthData.Length) == exprLengthData.Length)
        {
            expectedExpressionLength = BitConverter.ToInt32(exprLengthData, 0);
            receivedExpressionData = new byte[expectedExpressionLength];
        }
    }
    else if (totalExpressionBytesRead < expectedExpressionLength) // expression JSON
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(
                receivedExpressionData,
                totalExpressionBytesRead,
                expectedExpressionLength - totalExpressionBytesRead
            );
            totalExpressionBytesRead += bytesRead;

            if (totalExpressionBytesRead >= expectedExpressionLength)
            {
                string expressionJson = Encoding.UTF8.GetString(receivedExpressionData);
                if (expressionController != null)
                {
                    expressionController.ApplyExpression(expressionJson);
                    Debug.Log("Expression data applied: " + expressionJson);
                }
            }
        }
    }
    else if (expectedEmotionLength == -1) // emotion length
    {
        byte[] emoLengthData = new byte[4];
        if (stream.DataAvailable && stream.Read(emoLengthData, 0, emoLengthData.Length) == emoLengthData.Length)
        {
            expectedEmotionLength = BitConverter.ToInt32(emoLengthData, 0);
            receivedEmotionData = new byte[expectedEmotionLength];
        }
    }
    else if (totalEmotionBytesRead < expectedEmotionLength) // emotion JSON
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(
                receivedEmotionData,
                totalEmotionBytesRead,
                expectedEmotionLength - totalEmotionBytesRead
            );
            totalEmotionBytesRead += bytesRead;

            if (totalEmotionBytesRead >= expectedEmotionLength)
            {
                string emotionJson = Encoding.UTF8.GetString(receivedEmotionData);
                Debug.Log("=== Raw emotion JSON received: " + emotionJson);
                
                // Try to extract emotion value from JSON
                string emotionValue = ExtractEmotionValue(emotionJson);
                if (!string.IsNullOrEmpty(emotionValue))
                {
                    lastEmotion = emotionValue;
                    Debug.Log("=== Emotion extracted from emotion payload: " + emotionValue);
                }
                else
                {
                    lastEmotion = emotionJson; // fallback to raw
                    Debug.Log("=== Using raw emotion data: " + emotionJson);
                }
                
                UpdateDialogueUI();
            }
        }
    }
    else if (expectedTextLength == -1) // NEW: text length
    {
        byte[] textLengthData = new byte[4];
        if (stream.DataAvailable && stream.Read(textLengthData, 0, textLengthData.Length) == textLengthData.Length)
        {
            expectedTextLength = BitConverter.ToInt32(textLengthData, 0);
            receivedTextData = new byte[expectedTextLength];
        }
    }
    else if (totalTextBytesRead < expectedTextLength) // NEW: text bytes
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(
                receivedTextData,
                totalTextBytesRead,
                expectedTextLength - totalTextBytesRead
            );
            totalTextBytesRead += bytesRead;

            if (totalTextBytesRead >= expectedTextLength)
            {
                string llmText = Encoding.UTF8.GetString(receivedTextData);
                Debug.Log("=== LLM text received: " + llmText);
                
                // Try to extract sentiment from text JSON first
                string sentiment = ExtractSentiment(llmText);
                Debug.Log("=== Sentiment from text: '" + sentiment + "'");
                
                // If no sentiment in text, use the emotion from the separate emotion payload
                if (string.IsNullOrEmpty(sentiment))
                {
                    sentiment = lastEmotion; // Use emotion from previous emotion payload
                    Debug.Log("=== Using emotion from emotion payload: '" + sentiment + "'");
                }
                else
                {
                    lastEmotion = sentiment; // Update lastEmotion with text sentiment
                    Debug.Log("=== lastEmotion updated from text: " + lastEmotion);
                }
                
                // Extract redacted text for dialogue display
                lastLLMText = ExtractRedactedText(llmText);
                Debug.Log("=== Extracted text: " + lastLLMText);
                
                UpdateDialogueUI();
                
                // Check for scene switching based on emotion AFTER displaying text
                if (!string.IsNullOrEmpty(sentiment))
                {
                    Debug.Log("=== Starting scene switch coroutine with sentiment: '" + sentiment + "'");
                    StartCoroutine(SwitchSceneAfterDelay(sentiment, 6.0f)); // Wait 3 seconds
                }
                else
                {
                    Debug.LogWarning("=== Scene switch skipped - no emotion/sentiment available");
                }
            }
        }
    }
    else // audio bytes
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(receivedData, totalBytesRead, expectedDataLength - totalBytesRead);
            totalBytesRead += bytesRead;

            if (totalBytesRead >= expectedDataLength)
            {
                Debug.Log("All audio data received.");
                ProcessReceivedData();

                // reset state
                expectedDataLength = -1;
                expectedExpressionLength = -1;
                expectedEmotionLength = -1;
                expectedTextLength = -1;

                totalBytesRead = 0;
                totalExpressionBytesRead = 0;
                totalEmotionBytesRead = 0;
                totalTextBytesRead = 0;

                receivedData = null;
                receivedExpressionData = null;
                receivedEmotionData = null;
                receivedTextData = null;

                lengthDataReceived = new byte[4];
                CancelInvoke("ReceiveData");
            }
        }
    }
}


    // DEPRECATED: This method is no longer used since streaming mode has been removed
    // All responses are now received as complete packets via ReceiveData()
    void ReceiveDataParts()
{
    if (expectedDataLength == -1) // audio length + lastPartFlag
    {
        if (stream.DataAvailable && stream.Read(lengthDataReceived, 0, lengthDataReceived.Length) == lengthDataReceived.Length)
        {
            expectedDataLength = BitConverter.ToInt32(lengthDataReceived, 0);
            receivedData = new byte[expectedDataLength];
            lastPartFlag = stream.ReadByte();
        }
    }
    else if (expectedExpressionLength == -1) // expression length
    {
        byte[] exprLengthData = new byte[4];
        if (stream.DataAvailable && stream.Read(exprLengthData, 0, exprLengthData.Length) == exprLengthData.Length)
        {
            expectedExpressionLength = BitConverter.ToInt32(exprLengthData, 0);
            receivedExpressionData = new byte[expectedExpressionLength];
        }
    }
    else if (totalExpressionBytesRead < expectedExpressionLength) // expression JSON
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(
                receivedExpressionData,
                totalExpressionBytesRead,
                expectedExpressionLength - totalExpressionBytesRead
            );
            totalExpressionBytesRead += bytesRead;

            if (totalExpressionBytesRead >= expectedExpressionLength)
            {
                string expressionJson = Encoding.UTF8.GetString(receivedExpressionData);
                if (expressionController != null)
                {
                    expressionController.ApplyExpression(expressionJson);
                    Debug.Log("Expression data applied: " + expressionJson);
                }
            }
        }
    }
    else if (expectedEmotionLength == -1) // emotion length
    {
        byte[] emoLengthData = new byte[4];
        if (stream.DataAvailable && stream.Read(emoLengthData, 0, emoLengthData.Length) == emoLengthData.Length)
        {
            expectedEmotionLength = BitConverter.ToInt32(emoLengthData, 0);
            receivedEmotionData = new byte[expectedEmotionLength];
        }
    }
    else if (totalEmotionBytesRead < expectedEmotionLength) // emotion JSON
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(
                receivedEmotionData,
                totalEmotionBytesRead,
                expectedEmotionLength - totalEmotionBytesRead
            );
            totalEmotionBytesRead += bytesRead;

            if (totalEmotionBytesRead >= expectedEmotionLength)
            {
                string emotionJson = Encoding.UTF8.GetString(receivedEmotionData);
                lastEmotion = emotionJson;
                Debug.Log("Emotion data: " + emotionJson);
                UpdateDialogueUI();
            }
        }
    }
    else if (expectedTextLength == -1) // NEW: text length
    {
        byte[] textLengthData = new byte[4];
        if (stream.DataAvailable && stream.Read(textLengthData, 0, textLengthData.Length) == textLengthData.Length)
        {
            expectedTextLength = BitConverter.ToInt32(textLengthData, 0);
            receivedTextData = new byte[expectedTextLength];
        }
    }
    else if (totalTextBytesRead < expectedTextLength) // NEW: text bytes
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(
                receivedTextData,
                totalTextBytesRead,
                expectedTextLength - totalTextBytesRead
            );
            totalTextBytesRead += bytesRead;

            if (totalTextBytesRead >= expectedTextLength)
            {
                string llmTextPart = Encoding.UTF8.GetString(receivedTextData);
                Debug.Log("LLM JSON part received: " + llmTextPart);
                
                // Extract sentiment for emotion display
                string sentiment = ExtractSentiment(llmTextPart);
                if (!string.IsNullOrEmpty(sentiment))
                {
                    lastEmotion = sentiment;
                }
                
                // Extract and append redacted text
                string extractedText = ExtractRedactedText(llmTextPart);
                lastLLMText += extractedText;
                Debug.Log("Extracted text part: " + extractedText);
                
                UpdateDialogueUI();
            }
        }
    }
    else // audio bytes
    {
        if (stream.DataAvailable)
        {
            int bytesRead = stream.Read(receivedData, totalBytesRead, expectedDataLength - totalBytesRead);
            totalBytesRead += bytesRead;

            if (totalBytesRead >= expectedDataLength)
            {
                if (lastPartFlag == 1)
                {
                    if (expectedDataLength != 0)
                    {
                        Debug.Log("All audio data received for streaming.");
                        ProcessReceivedData();
                    }
                    Debug.Log("Finish audio data received for streaming.");

                    expectedDataLength = -1;
                    expectedExpressionLength = -1;
                    expectedEmotionLength = -1;
                    expectedTextLength = -1;

                    totalBytesRead = 0;
                    totalExpressionBytesRead = 0;
                    totalEmotionBytesRead = 0;
                    totalTextBytesRead = 0;

                    receivedData = null;
                    receivedExpressionData = null;
                    receivedEmotionData = null;
                    receivedTextData = null;

                    lengthDataReceived = new byte[4];
                    lastPartFlag = 0;
                    CancelInvoke("ReceiveDataParts");
                }
                else
                {
                    Debug.Log("Part of audio data received for streaming.");
                    ProcessReceivedData();

                    expectedDataLength = -1;
                    expectedExpressionLength = -1;
                    expectedEmotionLength = -1;
                    expectedTextLength = -1;

                    totalBytesRead = 0;
                    totalExpressionBytesRead = 0;
                    totalEmotionBytesRead = 0;
                    totalTextBytesRead = 0;

                    receivedData = null;
                    receivedExpressionData = null;
                    receivedEmotionData = null;
                    receivedTextData = null;

                    lastPartFlag = 0;
                    lengthDataReceived = new byte[4];
                }
            }
        }
        else if (lastPartFlag == 1)
        {
            Debug.Log("Finish audio data received for streaming without audio.");

            expectedDataLength = -1;
            expectedExpressionLength = -1;
            expectedEmotionLength = -1;
            expectedTextLength = -1;

            totalBytesRead = 0;
            totalExpressionBytesRead = 0;
            totalEmotionBytesRead = 0;
            totalTextBytesRead = 0;

            receivedData = null;
            receivedExpressionData = null;
            receivedEmotionData = null;
            receivedTextData = null;

            lengthDataReceived = new byte[4];
            lastPartFlag = 0;
            CancelInvoke("ReceiveDataParts");
        }
    }
}


    void ProcessReceivedData()
    {
        string receivedFilePath = Application.persistentDataPath + "/Assets/received.wav";
        System.IO.File.WriteAllBytes(receivedFilePath, receivedData);
        AudioClip receivedClip = WavUtility.ToAudioClip(receivedFilePath);
        audioQueue.Enqueue(receivedClip);
        Debug.Log("Received audio data processed and played.");
    }

    public string GetLastLLMText()
    {
        return lastLLMText;
    }

    private void UpdateDialogueUI()
    {
        if (dialogueText != null)
        {
            // Display only the LLM response text
            dialogueText.text = lastLLMText;
        }
    }

    private string ExtractEmotionValue(string emotionJson)
    {
        try
        {
            // Try to extract "sentiment" field first (from LLM response)
            int sentimentIndex = emotionJson.IndexOf("\"sentiment\"");
            if (sentimentIndex != -1)
            {
                int colonIndex = emotionJson.IndexOf(":", sentimentIndex);
                if (colonIndex != -1)
                {
                    int startQuote = emotionJson.IndexOf("\"", colonIndex);
                    if (startQuote != -1)
                    {
                        int endQuote = emotionJson.IndexOf("\"", startQuote + 1);
                        if (endQuote != -1)
                        {
                            return emotionJson.Substring(startQuote + 1, endQuote - startQuote - 1);
                        }
                    }
                }
            }
            
            // Fallback to "emotion" field
            int emotionIndex = emotionJson.IndexOf("\"emotion\"");
            if (emotionIndex != -1)
            {
                int colonIndex = emotionJson.IndexOf(":", emotionIndex);
                if (colonIndex != -1)
                {
                    int startQuote = emotionJson.IndexOf("\"", colonIndex);
                    if (startQuote != -1)
                    {
                        int endQuote = emotionJson.IndexOf("\"", startQuote + 1);
                        if (endQuote != -1)
                        {
                            return emotionJson.Substring(startQuote + 1, endQuote - startQuote - 1);
                        }
                    }
                }
            }
            
            // If neither field found, return empty string to avoid showing JSON
            return "";
        }
        catch
        {
            return "";
        }
    }

    private string ExtractSentiment(string llmJson)
    {
        try
        {
            int sentimentIndex = llmJson.IndexOf("\"sentiment\"");
            if (sentimentIndex == -1) return "";
            
            int colonIndex = llmJson.IndexOf(":", sentimentIndex);
            if (colonIndex == -1) return "";
            
            int startQuote = llmJson.IndexOf("\"", colonIndex);
            if (startQuote == -1) return "";
            
            int endQuote = llmJson.IndexOf("\"", startQuote + 1);
            if (endQuote == -1) return "";
            
            return llmJson.Substring(startQuote + 1, endQuote - startQuote - 1);
        }
        catch
        {
            return "";
        }
    }

    private string ExtractRedactedText(string llmJson)
    {
        try
        {
            // Simple JSON parsing to extract "redacted_text" field
            int textIndex = llmJson.IndexOf("\"redacted_text\"");
            if (textIndex == -1)
            {
                Debug.LogWarning("No 'redacted_text' field found in JSON. Returning raw text.");
                return llmJson; // Return the raw text if no field found
            }
            
            int colonIndex = llmJson.IndexOf(":", textIndex);
            if (colonIndex == -1) return llmJson;
            
            int startQuote = llmJson.IndexOf("\"", colonIndex);
            if (startQuote == -1) return llmJson;
            
            // Find the matching end quote, handling escaped quotes
            int endQuote = startQuote + 1;
            while (endQuote < llmJson.Length)
            {
                if (llmJson[endQuote] == '\"' && llmJson[endQuote - 1] != '\\')
                {
                    break;
                }
                endQuote++;
            }
            
            if (endQuote >= llmJson.Length) return llmJson;
            
            return llmJson.Substring(startQuote + 1, endQuote - startQuote - 1);
        }
        catch (Exception e)
        {
            Debug.LogError("Error extracting redacted text: " + e.Message);
            return llmJson; // Return raw text on error
        }
    }

    private IEnumerator SwitchSceneAfterDelay(string emotion, float delay)
    {
        Debug.Log("=== [SwitchSceneAfterDelay] Started with emotion: '" + emotion + "', delay: " + delay);
        yield return new WaitForSeconds(delay);
        
        // Normalize emotion to lowercase for comparison
        string normalizedEmotion = emotion.ToLower().Trim();
        
        Debug.Log("=== [SwitchSceneAfterDelay] After delay. Normalized emotion: '" + normalizedEmotion + "'");
        
        // Switch to GardenScene when user is sad
        if (normalizedEmotion.Contains("sad") || normalizedEmotion.Contains("sadness"))
        {
            Debug.Log("=== [SwitchSceneAfterDelay] Condition matched: SAD - Loading GardenScene now!");
            SceneManager.LoadScene("GardenScene");
        }
        // Switch to BreathingScene when user has anxiety
        else if (normalizedEmotion.Contains("anxiety") || normalizedEmotion.Contains("anxious") || 
                 normalizedEmotion.Contains("worried") || normalizedEmotion.Contains("nervous"))
        {
            Debug.Log("=== [SwitchSceneAfterDelay] Condition matched: ANXIETY - Loading BreathingScene now!");
            SceneManager.LoadScene("BreathingScene");
        }
        else
        {
            Debug.LogWarning("=== [SwitchSceneAfterDelay] No scene switch condition matched for emotion: " + normalizedEmotion);
        }
    }
}
