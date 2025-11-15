"""
Comparison Demo: Keyword-based vs OpenAI LLM Expression Analysis

This script demonstrates the difference between keyword-based and OpenAI-powered
expression analysis for various text samples.
"""

from NPCExpression import NPCExpressionAnalyzer


def print_comparison(text, keyword_result, openai_result):
    """Print a formatted comparison of both analysis methods."""
    print("\n" + "=" * 80)
    print(f"TEXT: {text}")
    print("=" * 80)

    print("\n📋 KEYWORD-BASED ANALYSIS:")
    print(f"  Expression:  {keyword_result['expression']}")
    print(f"  Emotion:     {keyword_result['emotion']}")
    print(f"  Confidence:  {keyword_result['confidence']:.2%}")
    print(f"  Intensity:   {keyword_result['intensity']}")

    if openai_result:
        print("\n🤖 OPENAI LLM ANALYSIS:")
        print(f"  Expression:  {openai_result['expression']}")
        print(f"  Emotion:     {openai_result['emotion']}")
        print(f"  Confidence:  {openai_result['confidence']:.2%}")
        print(f"  Intensity:   {openai_result['intensity']}")
        if "reasoning" in openai_result:
            print(f"  Reasoning:   {openai_result['reasoning']}")

        # Highlight differences
        if keyword_result["expression"] != openai_result["expression"]:
            print("\n⚠️  Different expressions detected!")
    else:
        print("\n🤖 OPENAI LLM ANALYSIS:")
        print("  (Not available - no API key provided)")

    print("-" * 80)


def main():
    import sys

    print(
        """
╔════════════════════════════════════════════════════════════════════════╗
║         NPC Expression Analysis Comparison Demo                        ║
║         Keyword-based vs OpenAI LLM                                    ║
╚════════════════════════════════════════════════════════════════════════╝
    """
    )

    # Get API key if provided
    api_key = None
    if len(sys.argv) > 1:
        api_key = sys.argv[1]
        print("✅ OpenAI API key provided - Full comparison enabled")
    else:
        print("⚠️  No OpenAI API key provided")
        print("   Usage: python compare_expressions.py YOUR_OPENAI_API_KEY")
        print("   Showing keyword-based analysis only...\n")

    # Initialize analyzers
    keyword_analyzer = NPCExpressionAnalyzer(use_openai=False)
    openai_analyzer = (
        NPCExpressionAnalyzer(openai_api_key=api_key, use_openai=True)
        if api_key
        else None
    )

    # Test cases that show differences
    test_cases = [
        # Sarcasm - keyword-based misses context
        "Oh great, another problem to solve. Just what I needed today.",
        # Subtle emotion - keyword-based has low confidence
        "I suppose that could work, but I'm not entirely convinced.",
        # Complex emotion mix
        "I'm excited about the possibilities, but worried about the challenges ahead.",
        # Context-dependent
        "Well, that's interesting. I didn't expect that outcome.",
        # Strong positive
        "This is absolutely amazing! I can't believe how well this turned out!",
        # Neutral with hidden emotion
        "Let me know if you need anything else.",
        # Thinking with uncertainty
        "Hmm, perhaps we should consider alternative approaches before deciding.",
        # Professional concern
        "I appreciate your effort, but there are some issues we need to address.",
    ]

    print("\n" + "🔍" * 40)
    print("\nAnalyzing test cases...\n")

    for text in test_cases:
        # Get keyword-based result
        keyword_result = keyword_analyzer.get_expression(text)

        # Get OpenAI result if available
        openai_result = None
        if openai_analyzer and openai_analyzer.use_openai:
            openai_result = openai_analyzer.get_expression(text)

        # Print comparison
        print_comparison(text, keyword_result, openai_result)

    print("\n" + "=" * 80)
    print("\n📊 SUMMARY:")
    print("\nKeyword-based Analysis:")
    print("  ✅ Pros: Fast (<5ms), free, works offline")
    print("  ❌ Cons: Limited context, misses sarcasm, lower confidence")

    print("\nOpenAI LLM Analysis:")
    print("  ✅ Pros: Context-aware, high accuracy, natural understanding")
    print("  ❌ Cons: ~300ms latency, costs ~$0.0002 per analysis, requires API key")

    print("\n💡 RECOMMENDATION:")
    print("  Use OpenAI analysis for production environments where accuracy matters.")
    print(
        "  The minimal cost is worth the significant improvement in expression quality."
    )
    print("\n" + "=" * 80 + "\n")


if __name__ == "__main__":
    main()
