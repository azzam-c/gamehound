from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import Pipeline
from sklearn.metrics import accuracy_score, confusion_matrix


def get_labeled_review_data(reviews):
    texts = []
    labels = []

    for review in reviews:
        text = review["review"].strip()

        if len(text) >= 10:
            texts.append(text)
            labels.append(review["voted_up"])   ##append true or false

    return texts, labels    ##matches each review to each label using lists


def train_recommendation_model(texts, labels):
    positive_count = labels.count(True)
    negative_count = labels.count(False)

    if len(texts) < 20 or positive_count < 4 or negative_count < 4:
        return None #not enough data here

    training_texts, test_texts, training_labels, test_labels = (
        train_test_split(texts,labels,
        test_size=0.20,
        random_state=42,
        stratify=labels
    ))  ##splits both lists in a matching way and sets values

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2)
            )
        ),
        (
            "classifier",
            OneVsRestClassifier(
                LogisticRegression(max_iter=1000)
            )
        )
    ])

    model.fit(training_texts, training_labels)
    predictions = model.predict(test_texts)
    accuracy = accuracy_score(test_labels, predictions)
    return test_texts, test_labels, predictions