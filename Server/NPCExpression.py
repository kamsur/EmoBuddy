"""
NPC Expression Module
Analyzes LLM responses and assigns appropriate NPC expressions based on sentiment and content.
Uses OpenAI LLM for advanced emotion analysis.
"""

import re
from typing import Dict, List, Optional

try:
    import json
    from openai import OpenAI
except ImportError:
    OpenAI = None
    import json


class NPCExpressionAnalyzer:
    """Analyzes text and determines appropriate NPC expressions using OpenAI LLM or keyword-based fallback."""

    def __init__(self, openai_api_key: Optional[str] = None, use_openai: bool = True):
        self.openai_api_key = openai_api_key
        self.use_openai = use_openai and OpenAI is not None and openai_api_key
        self.client = None

        if self.use_openai:
            try:
                self.client = OpenAI(api_key=openai_api_key)
                print("NPC Expression: OpenAI LLM analysis enabled")
            except Exception as e:
                print(f"NPC Expression: Failed to initialize OpenAI client: {e}")
                self.use_openai = False

        if not self.use_openai:
            print("NPC Expression: Using keyword-based analysis (fallback mode)")

        # Define emotion keywords and their associated expressions
        self.emotion_patterns = {
            "happy": {
                "keywords": [
                    "happy",
                    "great",
                    "wonderful",
                    "excellent",
                    "fantastic",
                    "glad",
                    "pleased",
                    "delighted",
                    "joy",
                    "smile",
                    "laugh",
                    "!",
                    "😊",
                ],
                "expressions": ["smile", "big_smile", "laugh", "cheerful"],
            },
            "sad": {
                "keywords": [
                    "sad",
                    "sorry",
                    "unfortunately",
                    "regret",
                    "disappointed",
                    "apologize",
                    "tragic",
                    "unfortunate",
                ],
                "expressions": ["sad", "frown", "concerned", "sympathetic"],
            },
            "angry": {
                "keywords": [
                    "angry",
                    "furious",
                    "annoyed",
                    "frustrated",
                    "irritated",
                    "outraged",
                    "mad",
                ],
                "expressions": ["angry", "frustrated", "stern", "annoyed"],
            },
            "surprised": {
                "keywords": [
                    "surprise",
                    "surprised",
                    "wow",
                    "amazing",
                    "incredible",
                    "unexpected",
                    "shocking",
                    "astonishing",
                    "!",
                ],
                "expressions": ["surprised", "shocked", "amazed", "curious"],
            },
            "thinking": {
                "keywords": [
                    "think",
                    "consider",
                    "perhaps",
                    "maybe",
                    "possibly",
                    "let me",
                    "hmm",
                    "well",
                    "actually",
                ],
                "expressions": ["thinking", "pondering", "confused", "contemplating"],
            },
            "confident": {
                "keywords": [
                    "certainly",
                    "definitely",
                    "absolutely",
                    "sure",
                    "confident",
                    "of course",
                    "indeed",
                    "clearly",
                ],
                "expressions": ["confident", "proud", "determined", "focused"],
            },
            "worried": {
                "keywords": [
                    "worried",
                    "concerned",
                    "anxious",
                    "nervous",
                    "afraid",
                    "fear",
                    "scary",
                    "dangerous",
                ],
                "expressions": ["worried", "anxious", "nervous", "scared"],
            },
            "neutral": {
                "keywords": ["is", "are", "the", "and", "or"],
                "expressions": ["neutral", "calm", "idle", "listening"],
            },
        }

        # Punctuation-based expression hints
        self.punctuation_hints = {
            "!": ["excited", "surprised", "happy"],
            "?": ["curious", "questioning", "confused"],
            ".": ["neutral", "calm"],
            "...": ["thinking", "pondering", "uncertain"],
        }

        # Available avatar expressions for OpenAI
        self.available_expressions = [
            "smile",
            "big_smile",
            "laugh",
            "cheerful",
            "sad",
            "frown",
            "concerned",
            "sympathetic",
            "angry",
            "frustrated",
            "stern",
            "annoyed",
            "surprised",
            "shocked",
            "amazed",
            "curious",
            "thinking",
            "pondering",
            "confused",
            "contemplating",
            "confident",
            "proud",
            "determined",
            "focused",
            "worried",
            "anxious",
            "nervous",
            "scared",
            "neutral",
            "calm",
            "idle",
            "listening",
        ]

    def analyze_with_openai(self, text: str) -> Optional[Dict]:
        """
        Use OpenAI LLM to analyze emotion and determine expression.

        Args:
            text: The text to analyze

        Returns:
            Dictionary with expression analysis or None if failed
        """
        if not self.use_openai or not self.client:
            return None

        try:
            prompt = f"""Analyze the emotional content of the following text and determine the best avatar expression.

Text: "{text}"

Available expressions: {', '.join(self.available_expressions)}

Provide a JSON response with:
1. "expression": The most appropriate expression from the available list
2. "emotion": The primary emotion category (happy, sad, angry, surprised, thinking, confident, worried, or neutral)
3. "confidence": A score from 0.0 to 1.0 indicating how confident you are
4. "intensity": Either "low", "medium", or "high" based on the emotional strength
5. "reasoning": A brief explanation of why you chose this expression

Respond only with valid JSON, no other text."""

            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an emotion analysis expert for avatar expressions. Respond only with valid JSON.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=200,
            )

            result_text = response.choices[0].message.content.strip()

            # Remove markdown code blocks if present
            if result_text.startswith("```"):
                result_text = re.sub(
                    r"^```(?:json)?\s*|\s*```$", "", result_text, flags=re.MULTILINE
                )

            result = json.loads(result_text)

            # Validate expression is in available list
            if result.get("expression") not in self.available_expressions:
                print(
                    f"OpenAI returned invalid expression: {result.get('expression')}, using fallback"
                )
                return None

            # Ensure all required fields are present
            required_fields = ["expression", "emotion", "confidence", "intensity"]
            if not all(field in result for field in required_fields):
                print("OpenAI response missing required fields, using fallback")
                return None

            # Add all_emotions for compatibility
            result["all_emotions"] = {result["emotion"]: result["confidence"]}

            return result

        except Exception as e:
            print(f"OpenAI expression analysis failed: {e}")
            return None

    def analyze_sentiment(self, text: str) -> Dict[str, float]:
        """
        Analyze the sentiment of text and return emotion scores.

        Args:
            text: The text to analyze

        Returns:
            Dictionary of emotion names and their scores (0-1)
        """
        text_lower = text.lower()
        emotion_scores = {}

        for emotion, config in self.emotion_patterns.items():
            score = 0
            for keyword in config["keywords"]:
                # Count occurrences of each keyword
                count = len(
                    re.findall(r"\b" + re.escape(keyword.lower()) + r"\b", text_lower)
                )
                score += count

            # Normalize score
            emotion_scores[emotion] = min(score / 10.0, 1.0)

        return emotion_scores

    def get_expression(self, text: str, intensity: str = "medium") -> Dict:
        """
        Get the appropriate NPC expression for the given text.
        Uses OpenAI LLM if available, otherwise falls back to keyword-based analysis.

        Args:
            text: The text to analyze
            intensity: Expression intensity ('low', 'medium', 'high') - used for fallback only

        Returns:
            Dictionary containing expression data
        """
        # Try OpenAI analysis first
        if self.use_openai:
            openai_result = self.analyze_with_openai(text)
            if openai_result:
                return openai_result

        # Fallback to keyword-based analysis
        emotion_scores = self.analyze_sentiment(text)

        # Find dominant emotion
        dominant_emotion = max(emotion_scores.items(), key=lambda x: x[1])
        emotion_name = dominant_emotion[0]
        emotion_score = dominant_emotion[1]

        # If no strong emotion detected, use neutral
        if emotion_score < 0.1:
            emotion_name = "neutral"

        # Get expressions for this emotion
        expressions = self.emotion_patterns[emotion_name]["expressions"]

        # Select expression based on intensity
        intensity_map = {"low": 0, "medium": 1, "high": 2}
        idx = min(intensity_map.get(intensity, 1), len(expressions) - 1)
        selected_expression = (
            expressions[idx] if len(expressions) > idx else expressions[0]
        )

        return {
            "expression": selected_expression,
            "emotion": emotion_name,
            "confidence": emotion_score,
            "intensity": intensity,
            "all_emotions": emotion_scores,
        }

    def get_expression_for_sentence(self, sentence: str) -> Dict:
        """
        Get expression for a single sentence, considering punctuation.

        Args:
            sentence: The sentence to analyze

        Returns:
            Dictionary containing expression data
        """
        # Check for exclamation or question marks
        if "!" in sentence:
            intensity = "high"
        elif "?" in sentence:
            intensity = "medium"
        elif "..." in sentence:
            intensity = "low"
        else:
            intensity = "medium"

        return self.get_expression(sentence, intensity)

    def get_expression_sequence(self, text: str) -> List[Dict]:
        """
        Get a sequence of expressions for longer text (sentence by sentence).

        Args:
            text: The full text to analyze

        Returns:
            List of expression dictionaries with timing information
        """
        # Split into sentences
        sentences = re.split(r"([.!?]+)", text)

        expressions = []
        sentence_buffer = ""

        for i, part in enumerate(sentences):
            if part.strip() in [".", "!", "?", "..."]:
                sentence_buffer += part
                if sentence_buffer.strip():
                    expr = self.get_expression_for_sentence(sentence_buffer)
                    expr["text"] = sentence_buffer.strip()
                    expressions.append(expr)
                sentence_buffer = ""
            else:
                sentence_buffer += part

        # Handle any remaining text
        if sentence_buffer.strip():
            expr = self.get_expression_for_sentence(sentence_buffer)
            expr["text"] = sentence_buffer.strip()
            expressions.append(expr)

        return expressions


def get_npc_expression_analyzer(
    openai_api_key: Optional[str] = None, use_openai: bool = True
):
    """
    Factory function to get NPC Expression Analyzer instance.

    Args:
        openai_api_key: OpenAI API key for LLM-based analysis
        use_openai: Whether to use OpenAI LLM (if False, uses keyword-based fallback)

    Returns:
        NPCExpressionAnalyzer instance
    """
    return NPCExpressionAnalyzer(openai_api_key=openai_api_key, use_openai=use_openai)


# Example usage and testing
if __name__ == "__main__":
    import sys

    # Check if API key is provided for testing
    api_key = None
    use_openai_flag = True

    if len(sys.argv) > 1:
        api_key = sys.argv[1]
        print("Testing with OpenAI LLM analysis...")
    else:
        print("Testing with keyword-based analysis (no API key provided)")
        print("To test with OpenAI: python NPCExpression.py YOUR_API_KEY\n")
        use_openai_flag = False

    analyzer = NPCExpressionAnalyzer(openai_api_key=api_key, use_openai=use_openai_flag)

    # Test sentences
    test_texts = [
        "I'm so happy to help you with that!",
        "I'm sorry, but I cannot assist with that request.",
        "That's an amazing discovery! This is incredible!",
        "Let me think about this for a moment...",
        "I'm absolutely certain that this is the correct answer.",
        "I'm worried that this might not work as expected.",
        "Here is the information you requested.",
    ]

    print("NPC Expression Analyzer Test Results:\n")
    for text in test_texts:
        result = analyzer.get_expression(text)
        print(f"Text: {text}")
        print(f"Expression: {result['expression']}")
        print(f"Emotion: {result['emotion']} (confidence: {result['confidence']:.2f})")
        print(f"Intensity: {result['intensity']}")
        print("-" * 60)
