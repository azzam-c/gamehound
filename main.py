import requests
from sklearn.metrics import accuracy_score
from ml_analyzer import train_recommendation_model
from ml_analyzer import get_labeled_review_data

REL_KEYWORDS = [
    "crash",
    "crashes",
    "crashed",
    "stutter",
    "stuttering",
    "fps",
    "frame rate",
    "performance",
    "optimization",
    "optimized",
    "lag",
    "freeze",
    "freezing",
    "bug",
    "bugs",
    "glitch",
    "memory leak"
]
def run():
    app_id = int(input("Enter Steam app ID: "))
    reviews = fetch_reviews(app_id)
    review_records = create_review_records(reviews)
    reliability_reviews = find_rel_reviews(review_records)
    print()
    print("GAMEHOUND RELIABILITY SCAN")
    print("-" * 80)
    print(f"Reviews fetched: {len(reviews)}")
    print(f"Reviews prepared: {len(review_records)}")
    print(f"Potential reliability reviews: {len(reliability_reviews)}")
    run_classifier = input(
        "\nRun experimental sentiment classifier? (y/n): "
    ).strip().lower()
    if run_classifier == "y":
        classifier(reviews)

def print_review_predictions(texts, labels, predictions):
    print()
    print("MODEL RESULTS")
    print("-" * 80)
    for text, actual, predicted in zip(texts, labels, predictions):
        print(f"Review: {text}")
        print("")
        print(f"Actual Steam vote: {format_vote(actual)}")
        print(f"Model prediction: {format_vote(predicted)}")
        print("-" * 80)
    print(f"Accuracy: {accuracy_score(labels, predictions):.2%}")

def print_rel_reviews(reviews):
    print()
    print("MATCHED RELIABILITY REVIEWS")
    print("-" * 80)
    for review in reviews:
        text = review["text"]
        lowercase_text = text.lower()
        matched_keywords = [
            keyword
            for keyword in REL_KEYWORDS
            if keyword in lowercase_text
        ]
        print(text)
        print()
        print(f"Matched keywords: {', '.join(matched_keywords)}")
        print(f"Steam vote: {format_vote(review['voted_up'])}")
        print("-" * 80)

def format_vote(vote):
    if vote:
        return "Recommended"
    else:
        return "Not Recommended"

def classifier(app_id):
    reviews = fetch_reviews(app_id, max_reviews=200)
    if not reviews:
        return
    texts, labels = get_labeled_review_data(reviews)
    if not texts:
        print("No usable review text.")
        return
    results = train_recommendation_model(texts, labels)
    if results is None:
        print("Not enough review data to train the model.")
        return
    test_texts, test_labels, predictions = results
    print_review_predictions(test_texts, test_labels, predictions)

def print_reviews(reviews):
    for review in reviews:
        playtime_minutes = review["author"]["playtime_at_review"]
        playtime_hours = playtime_minutes / 60
        username = review["author"]["personaname"]
        review_text = review["review"]
        print()
        print(f"---> {username}, with {playtime_hours:.1f} hours, says:")
        print(review_text)
        print("-" * 80)

def get_review_texts(reviews):
    review_texts = []
    for review in reviews:
        text = review["review"].strip()
        if len(text) >= 10:
            review_texts.append(text)
    return review_texts

def find_rel_reviews(review_records):
    rel_reviews = []
    for review in review_records:
        text = review["text"].lower()
        contains_reliability_keyword = any(
            keyword in text
            for keyword in REL_KEYWORDS
        )
        if contains_reliability_keyword:
            rel_reviews.append(review)  ##if the model finds a word that is in the list, it adds that review
    return rel_reviews

def fetch_reviews(app_id, max_reviews=200):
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
            "purchase_type": "steam",
            "num_per_page": 100,
            "cursor": cursor
        }

        response = requests.get(url, params=params)
        response.raise_for_status()

        data = response.json()

        if not data.get("success"):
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

def analyze_basic_stats(reviews):
    positive_count = 0
    negative_count = 0
    total_playtime_minutes = 0
    for review in reviews:
        if review["voted_up"]:
            positive_count += 1
        else:
            negative_count += 1
        total_playtime_minutes += review["author"]["playtime_at_review"]
    total_reviews = len(reviews)
    recommendation_rate = positive_count / total_reviews * 100
    average_playtime_hours = total_playtime_minutes / total_reviews / 60
    return {
        "total_reviews": total_reviews,
        "positive_count": positive_count,
        "negative_count": negative_count,
        "recommendation_rate": recommendation_rate,
        "average_playtime_hours": average_playtime_hours
    }
def create_review_records(reviews):
    records = []
    for review in reviews:
        text = review.get("review", "").strip()
        if not text:
            continue
        author = review.get("author", {})
        record = {
            "id": review.get("recommendationid"),
            "text": text,
            "voted_up": review.get("voted_up"),
            "playtime_minutes": author.get("playtime_at_review", 0),
            "helpful_votes": review.get("votes_up", 0),
            "timestamp": review.get("timestamp_created")
        }
        records.append(record)
    return records
run()