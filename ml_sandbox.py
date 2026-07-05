from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from main import get_review_texts

texts = get_review_texts()

labels = [
    True,
    True,
    True,
    True,
    False,
    False,
    False,
    False
]

training_texts, test_texts, training_labels, test_labels = train_test_split(
    texts,
    labels,
    test_size=0.25,
    random_state=42,
    stratify=labels
)

model = Pipeline([
    ("tfidf", TfidfVectorizer()),
    ("classifier", LogisticRegression())
])

model.fit(training_texts, training_labels)
predictions = model.predict(test_texts)

print()
print("TEST RESULTS")
print("-" * 60)

for text, actual, predicted in zip(test_texts, test_labels, predictions): ##for each parameter in the matched zip:
    print(f"Review: {text}")
    print(f"Actual Steam vote: {actual}")
    print(f"Model prediction: {predicted}")
    print("-" * 60)