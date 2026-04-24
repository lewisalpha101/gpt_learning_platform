# learning/ai_engine.py
from django.conf import settings

def generate_explanation(topic):
    return f"This is a mock explanation for {topic}."

def generate_quiz_data(lesson_content):
    return [
        {
            "question": "What is the primary function of a CPU?",
            "A": "Storage", "B": "Processing", "C": "Input", "D": "Networking",
            "answer": "B"
        }
    ]