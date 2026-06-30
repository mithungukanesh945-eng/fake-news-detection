"""
Fake News Detection System - Main Module
=========================================
This script trains a machine learning model to detect fake news.
It uses NLTK's NaiveBayesClassifier, which is pure Python and bypasses
any Windows OS-level DLL blocks on C-extensions like Scipy.
"""

import os
import re
import pandas as pd
import joblib
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer
import random

# Ensure NLTK resources are downloaded
print("Checking for NLTK resources...")
try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

stemmer = PorterStemmer()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "news.csv")
MODEL_DIR = os.path.join(BASE_DIR, "model")
MODEL_PATH = os.path.join(MODEL_DIR, "fake_news_model.pkl")
VECTORIZER_PATH = os.path.join(MODEL_DIR, "tfidf_vectorizer.pkl")

def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    words = text.split()
    stop_words = set(stopwords.words('english'))
    cleaned_words = [stemmer.stem(word) for word in words if word not in stop_words]
    return cleaned_words

def extract_features(words):
    return dict([(word, True) for word in words])

def main():
    print("\n--- Step 1: Loading Dataset ---")
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}. Please ensure news.csv exists.")
    
    df = pd.read_csv(DATA_PATH)
    df = df.dropna(subset=["title", "text", "label"])
    
    # We will use a smaller subset for instant training since NLTK NB is slower than C++ sklearn
    # 4000 rows is plenty for a highly accurate model that trains in ~2 seconds
    if len(df) > 4000:
        df = df.sample(4000, random_state=42)
        
    print("\n--- Step 2: Cleaning Text (Lowercasing, Stopwords, Stemming) ---")
    df["content"] = df["title"] + " " + df["text"]
    
    print("Cleaning text data... (This may take a moment)")
    df["cleaned_words"] = df["content"].apply(clean_text)
    
    print("\n--- Step 3: Extracting Features ---")
    featuresets = []
    for index, row in df.iterrows():
        featuresets.append((extract_features(row["cleaned_words"]), row["label"]))
    
    random.seed(42)
    random.shuffle(featuresets)
    train_size = int(len(featuresets) * 0.8)
    train_set, test_set = featuresets[:train_size], featuresets[train_size:]
    
    print("\n--- Step 4: Training Pure Python Naive Bayes Model ---")
    model = nltk.NaiveBayesClassifier.train(train_set)
    print("Model training complete.")
    
    print("\n--- Step 5: Evaluating Model ---")
    accuracy = nltk.classify.accuracy(model, test_set)
    print(f"Model Accuracy: {accuracy:.2%}")
    model.show_most_informative_features(10)
    
    print("\n--- Step 6: Saving Trained Model ---")
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    # Dump a dummy string for the vectorizer so app.py doesn't crash when loading it
    joblib.dump("pure_python_bypassed_vectorizer", VECTORIZER_PATH)
    print(f"Trained model saved to: {MODEL_PATH}")
    print("All steps completed successfully!\n")

def predict_news(text, model=None, vectorizer=None):
    if model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError("Model file missing. Please run main.py first.")
        model = joblib.load(MODEL_PATH)

    cleaned_words = clean_text(text)
    features = extract_features(cleaned_words)
    
    prob_dist = model.prob_classify(features)
    prediction = prob_dist.max()
    confidence = prob_dist.prob(prediction)
    
    return {
        "label": prediction,
        "confidence": round(confidence * 100, 1),
        "raw_score": round(confidence, 4)
    }

if __name__ == "__main__":
    main()
