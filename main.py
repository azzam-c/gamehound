import requests

from ml_analyzer import (
    CATEGORIES,
    CATEGORY_DESCRIPTIONS,
    build_bark_model,
    classify_review_records,
)

MAX_REVIEWS = 500
TOP_EXAMPLES_PER_CATEGORY = 5

def run():
    app_id = read_app_id()
    reviews = fetch_reviews(app_id, max_reviews=MAX_REVIEWS)
    if not reviews:
        return
    review_records = create_review_records(reviews)
    print("\nTraining BARK topic classifier...")
    model, label_encoder = build_bark_model()
    classified_reviews = classify_review_records(
        model,
        label_encoder,
        review_records,
    )
    print_bark_report(classified_reviews, len(reviews))


def read_app_id():
    while True:
        raw_value = input("Enter Steam app ID: ").strip()
        try:
            return int(raw_value)
        except ValueError:
            print("Please enter a numeric Steam app ID.")

def fetch_reviews(app_id, max_reviews=MAX_REVIEWS):
    url = f"https://store.steampowered.com/appreviews/{app_id}"
    reviews = []
    cursor = "*"
    seen_cursors = set()
    while len(reviews) < max_reviews:
        if cursor in seen_cursors:
            break
        seen_cursors.add(cursor)
        params = {
            "json": 1,
            "filter": "recent",
            "language": "english",
            "review_type": "all",
            "purchase_type": "all",
            "num_per_page": 100,
            "cursor": cursor,
        }
        try:
            response = requests.get(
                url,
                params=params,
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as error:
            print(f"Could not fetch Steam reviews: {error}")
            return []
        if data.get("success") != 1:
            print("Steam could not find reviews for that app ID.")
            return []
        batch = data.get("reviews", [])
        if not batch:
            break
        reviews.extend(batch)
        cursor = data.get("cursor")
        if not cursor:
            break
    return reviews[:max_reviews]

def create_review_records(reviews):
    records = []

    for review in reviews:
        text = review.get("review", "").strip()

        if len(text) < 10:
            continue

        author = review.get("author", {})

        records.append({
            "id": review.get("recommendationid"),
            "text": text,
            "voted_up": bool(review.get("voted_up")),
            "playtime_minutes": author.get("playtime_at_review", 0),
            "helpful_votes": review.get("votes_up", 0),
            "timestamp": review.get("timestamp_created"),
        })

    return records

def get_reviews_for_category(classified_reviews, category):
    matching_reviews = [
        review
        for review in classified_reviews
        if category in review["bark_labels"]
    ]

    return sorted(
        matching_reviews,
        key=lambda review: review["bark_scores"][category],
        reverse=True,
    )

def recommendation_rate(reviews):
    if not reviews:
        return 0.0

    recommended_count = sum(review["voted_up"] for review in reviews)
    return recommended_count / len(reviews) * 100


def print_bark_report(classified_reviews, fetched_count):
    relevant_reviews = [
        review
        for review in classified_reviews
        if review["bark_labels"]
    ]

    print("\nBARK REVIEW SCAN")
    print("=" * 80)
    print(f"Reviews fetched:  {fetched_count}")
    print(f"Reviews prepared: {len(classified_reviews)}")
    print(f"BARK matches:     {len(relevant_reviews)}")

    for category in CATEGORIES:
        category_reviews = get_reviews_for_category(
            classified_reviews,
            category,
        )

        print("\n" + category.upper())
        print("-" * 80)
        print(CATEGORY_DESCRIPTIONS[category].capitalize() + ".")
        print(f"Matched reviews: {len(category_reviews)}")

        if not category_reviews:
            print("No confident matches.")
            continue

        print(
            "Recommended within category: "
            f"{recommendation_rate(category_reviews):.1f}%"
        )

        print("\nHighest-confidence examples:")

        for review in category_reviews[:TOP_EXAMPLES_PER_CATEGORY]:
            score = review["bark_scores"][category]
            vote = "Recommended" if review["voted_up"] else "Not Recommended"
            evidence = review["bark_evidence"][category]
            preview = single_line_preview(evidence)

            print(f"\n[{score:.0%} confidence | {vote}]")
            print(preview)


def single_line_preview(text, max_length=360):
    preview = " ".join(text.split())
    if len(preview) <= max_length:
        return preview
    return preview[: max_length - 3].rstrip() + "..."

def analyze_basic_stats(reviews):
    if not reviews:
        return {
            "total_reviews": 0,
            "positive_count": 0,
            "negative_count": 0,
            "recommendation_rate": 0.0,
            "average_playtime_hours": 0.0,
        }

    positive_count = sum(review["voted_up"] for review in reviews)
    negative_count = len(reviews) - positive_count
    total_playtime_minutes = sum(
        review.get("author", {}).get("playtime_at_review", 0)
        for review in reviews
    )

    return {
        "total_reviews": len(reviews),
        "positive_count": positive_count,
        "negative_count": negative_count,
        "recommendation_rate": positive_count / len(reviews) * 100,
        "average_playtime_hours": (
            total_playtime_minutes / len(reviews) / 60
        ),
    }

if __name__ == "__main__":
    run()