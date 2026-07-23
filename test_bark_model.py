from ml_analyzer import build_bark_model, classify_texts


TEST_CASES = [
    (
        "The game keeps crashing and the frame rate is terrible.",
        {"reliability"},
    ),
    (
        "The campaign is much too short for a seventy dollar game.",
        {"value"},
    ),
    (
        "The servers are deserted and I cannot find a lobby.",
        {"activity"},
    ),
    (
        "Combat is satisfying and the soundtrack is fantastic.",
        set(),
    ),
    (
        "It runs smoothly. The price is fair. Matches fill immediately.",
        {"reliability", "value", "activity"},
    ),
]


def run_tests():
    model, label_encoder = build_bark_model()
    texts = [text for text, expected in TEST_CASES]
    predictions = classify_texts(model, label_encoder, texts)

    failed = []

    for (text, expected), prediction in zip(TEST_CASES, predictions):
        actual = set(prediction["labels"])

        if actual != expected:
            failed.append((text, expected, actual, prediction["scores"]))

    if failed:
        for text, expected, actual, scores in failed:
            print("FAILED")
            print(text)
            print(f"Expected: {sorted(expected)}")
            print(f"Actual:   {sorted(actual)}")
            print(f"Scores:   {scores}")
            print()

        raise SystemExit(1)

    print(f"All {len(TEST_CASES)} BARK smoke tests passed.")


if __name__ == "__main__":
    run_tests()
