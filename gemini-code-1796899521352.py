import os
import json
import streamlit as st
from groq import Groq
from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")

st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq API & Llama 3.3 (Free Tier)")

# Sidebar for API Key and Quiz Settings
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        type="password",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Get a free API key from console.groq.com",
    )
    model_choice = st.selectbox(
        "Free Model",
        options=["llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        index=0,
    )
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

# Initialize session state to store quiz data
if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(topic: str, count: int, level: str, key: str, model: str):
    client = Groq(api_key=key)

    prompt = f"""
    Generate a {level}-difficulty multiple-choice quiz with {count} questions about "{topic}".
    Return ONLY a valid JSON object with the exact following structure:
    {{
        "questions": [
            {{
                "question": "Question text here?",
                "options": ["Option A", "Option B", "Option C", "Option D"],
                "answer": "Exact string matching the correct option",
                "explanation": "Brief explanation of why this answer is correct."
            }}
        ]
    }}
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful quiz generator that strictly outputs valid JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.7,
    )

    return json.loads(response.choices[0].message.content)


# Main UI: Topic Input
topic = st.text_input(
    "Enter a topic or paste study notes:",
    placeholder="e.g., Python Data Structures, World War II, Photosynthesis...",
)

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your Groq API Key in the sidebar.")
    elif not topic.strip():
        st.warning("Please enter a topic first.")
    else:
        with st.spinner("Generating questions..."):
            try:
                st.session_state.quiz_data = generate_quiz(
                    topic, num_questions, difficulty, api_key, model_choice
                )
                st.session_state.submitted = False
            except Exception as e:
                st.error(f"Error generating quiz: {e}")

# Render the Quiz Form
if st.session_state.quiz_data:
    st.divider()
    questions = st.session_state.quiz_data.get("questions", [])

    with st.form("quiz_form"):
        user_answers = {}
        for idx, q in enumerate(questions):
            st.subheader(f"Q{idx + 1}. {q['question']}")
            user_answers[idx] = st.radio(
                label=f"Select an answer for question {idx + 1}:",
                options=q["options"],
                key=f"q_{idx}",
                index=None,
                label_visibility="collapsed",
            )
            st.write("")

        submit_btn = st.form_submit_button("Submit Quiz")
        if submit_btn:
            st.session_state.submitted = True

    # Grade and Show Results
    if st.session_state.submitted:
        score = 0
        st.divider()
        st.header("Results")

        for idx, q in enumerate(questions):
            chosen = st.session_state.get(f"q_{idx}")
            correct = q["answer"]

            if chosen == correct:
                score += 1
                st.success(f"**Q{idx + 1}: Correct!** ({chosen})")
            else:
                st.error(f"**Q{idx + 1}: Incorrect.** Your answer: {chosen or 'None'} | Correct: **{correct}**")

            st.info(f"💡 {q['explanation']}")

        st.metric(label="Final Score", value=f"{score} / {len(questions)}")