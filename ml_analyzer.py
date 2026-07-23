import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MultiLabelBinarizer


CATEGORIES = ("reliability", "value", "activity")

CATEGORY_DESCRIPTIONS = {
    "reliability": "performance, optimization, crashes, bugs, stability, and frame rate",
    "value": "price, amount of content, DLC, microtransactions, and whether the game is worth its cost",
    "activity": "player population, matchmaking, online community, lobbies, and server availability",
}

DEFAULT_THRESHOLDS = {
    "reliability": 0.45,
    "value": 0.45,
    "activity": 0.45,
}

TRAINING_DATA_PATH = Path(__file__).with_name("bark_training_data.json")


def load_training_examples(path=TRAINING_DATA_PATH):
    with open(path, "r", encoding="utf-8") as file:
        examples = json.load(file)

    texts = []
    label_sets = []

    for example in examples:
        text = example.get("text", "").strip()
        labels = example.get("labels", [])

        if not text:
            continue

        unknown_labels = set(labels) - set(CATEGORIES)
        if unknown_labels:
            unknown = ", ".join(sorted(unknown_labels))
            raise ValueError(f"Unknown BARK labels in training data: {unknown}")

        texts.append(text)
        label_sets.append(labels)

    if not texts:
        raise ValueError("BARK training data is empty.")

    for category in CATEGORIES:
        positive_count = sum(category in labels for labels in label_sets)
        negative_count = len(label_sets) - positive_count

        if positive_count < 10 or negative_count < 10:
            raise ValueError(
                f"Training data needs at least 10 positive and 10 negative "
                f"examples for '{category}'."
            )

    return texts, label_sets


def build_bark_model(training_data_path=TRAINING_DATA_PATH):
    texts, label_sets = load_training_examples(training_data_path)

    label_encoder = MultiLabelBinarizer(classes=CATEGORIES)
    encoded_labels = label_encoder.fit_transform(label_sets)

    text_features = FeatureUnion([
        (
            "word_features",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True,
                max_features=12000,
            ),
        ),
        (
            "character_features",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                analyzer="char_wb",
                ngram_range=(3, 5),
                sublinear_tf=True,
                max_features=18000,
            ),
        ),
    ])

    model = Pipeline([
        ("features", text_features),
        (
            "classifier",
            OneVsRestClassifier(
                LogisticRegression(
                    max_iter=2000,
                    class_weight="balanced",
                    C=3.0,
                    random_state=42,
                )
            ),
        ),
    ])

    model.fit(texts, encoded_labels)
    return model, label_encoder


def create_analysis_segments(text, max_segment_length=450):
    normalized_text = " ".join(text.split())

    if not normalized_text:
        return []

    segments = [normalized_text]
    sentences = re.split(r"(?<=[.!?])\s+|[\r\n]+", normalized_text)

    for sentence in sentences:
        sentence = sentence.strip()

        if len(sentence) < 10 or sentence == normalized_text:
            continue

        if len(sentence) <= max_segment_length:
            segments.append(sentence)
            continue

        words = sentence.split()
        current_chunk = []
        current_length = 0

        for word in words:
            added_length = len(word) + (1 if current_chunk else 0)

            if current_chunk and current_length + added_length > max_segment_length:
                segments.append(" ".join(current_chunk))
                current_chunk = [word]
                current_length = len(word)
            else:
                current_chunk.append(word)
                current_length += added_length

        if current_chunk:
            segments.append(" ".join(current_chunk))

    return list(dict.fromkeys(segments))


def classify_texts(model, label_encoder, texts, thresholds=None):
    if thresholds is None:
        thresholds = DEFAULT_THRESHOLDS

    all_segments = []
    segment_ranges = []

    for text in texts:
        segments = create_analysis_segments(text)
        start_index = len(all_segments)
        all_segments.extend(segments)
        segment_ranges.append((start_index, len(all_segments), segments))

    segment_probabilities = model.predict_proba(all_segments)
    predictions = []

    for start_index, end_index, segments in segment_ranges:
        review_probabilities = segment_probabilities[start_index:end_index]
        category_scores = {}
        category_evidence = {}

        for category_index, category in enumerate(label_encoder.classes_):
            best_segment_index = max(
                range(len(review_probabilities)),
                key=lambda index: review_probabilities[index][category_index],
            )
            best_score = review_probabilities[best_segment_index][category_index]

            category_scores[category] = float(best_score)
            category_evidence[category] = segments[best_segment_index]

        labels = [
            category
            for category, score in category_scores.items()
            if score >= thresholds.get(category, 0.5)
        ]

        predictions.append({
            "labels": labels,
            "scores": category_scores,
            "evidence": category_evidence,
        })

    return predictions


def classify_review_records(model, label_encoder, review_records, thresholds=None):
    if not review_records:
        return []

    texts = [review["text"] for review in review_records]
    predictions = classify_texts(
        model,
        label_encoder,
        texts,
        thresholds=thresholds,
    )

    classified_reviews = []

    for review, prediction in zip(review_records, predictions):
        classified_review = review.copy()
        classified_review["bark_labels"] = prediction["labels"]
        classified_review["bark_scores"] = prediction["scores"]
        classified_review["bark_evidence"] = prediction["evidence"]
        classified_reviews.append(classified_review)

    return classified_reviews