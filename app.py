import json
import re
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from google.genai.errors import APIError

# 1. Secure API Key check
if "GEMINI_API_KEY" in st.secrets:
    api_key = st.secrets["GEMINI_API_KEY"]
else:
    st.error("Missing GEMINI_API_KEY in Streamlit Secrets.")
    st.stop()

client = genai.Client(api_key=api_key)
MODEL_NAME = "gemini-2.5-flash"  # Confirm availability in your project/region

st.set_page_config(page_title="Agentic AI 3D Kids Lab", layout="centered")
st.title("🤔 Curio3D AI")
st.write("An Interactive 3D Simulation Science Game Powered by AI Agents")

# 2. Session state defaults
defaults = {
    "question": None,
    "opt_a": "",
    "opt_b": "",
    "correct_option": None,  # "Option A" or "Option B"
    "active_topic": "",
    "q_counter": 0,
    "show_simulation": False,
    "sim_html": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:html|json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


topic_input = st.text_input(
    "Type ANY Science Topic you want to explore (e.g., Volcanoes, Solar System, Black Holes, Magnets):",
    placeholder="e.g., Space Travel, How Plants Breathe, Atoms...",
)

# 3. Generate Question (Structured JSON)
if st.button("🚀 Ask a New Question"):
    clean_topic = topic_input.strip()
    if not clean_topic:
        st.warning("Please type a topic first to let the AI Agent build your lab!")
    else:
        st.session_state.question = None
        st.session_state.opt_a = ""
        st.session_state.opt_b = ""
        st.session_state.correct_option = None
        st.session_state.sim_html = None
        st.session_state.show_simulation = False
        st.session_state.active_topic = clean_topic
        st.session_state.q_counter += 1

        prompt = f"""
        Create a fresh, engaging conceptual science question for a 10-year-old (Grade 4-6) about: '{clean_topic}'.
        Rules:
        - Do not repeat cliché textbook questions.
        - If the topic is advanced (quantum, relativity, calculus), translate it into everyday physical intuition.
        - Provide exactly 2 options (Option A and Option B) and specify which one is correct.
        """
        try:
            with st.spinner("🧠 AI Agent is brainstorming a fresh question..."):
                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction="You are an expert K-12 science educator.",
                        response_mime_type="application/json",
                        response_schema={
                            "type": "OBJECT",
                            "properties": {
                                "question": {"type": "STRING"},
                                "option_a": {"type": "STRING"},
                                "option_b": {"type": "STRING"},
                                "correct_option": {
                                    "type": "STRING",
                                    "enum": ["Option A", "Option B"],
                                },
                            },
                            "required": ["question", "option_a", "option_b", "correct_option"],
                        },
                    ),
                )
                data = json.loads(strip_code_fences(response.text))
                st.session_state.question = data["question"]
                st.session_state.opt_a = data["option_a"]
                st.session_state.opt_b = data["option_b"]
                st.session_state.correct_option = data["correct_option"]
        except APIError as e:
            if getattr(e, "code", None) == 429:
                st.error("🛑 Gemini API quota/rate limit reached. Please wait a minute and try again.")
            else:
                st.error(f"Gemini API error: {e}")
        except Exception as e:
            st.error(f"Could not parse question: {e}")

# 4. Answer Check + Cached 3D Simulation
if st.session_state.question:
    st.caption(f"Topic locked: **{st.session_state.active_topic}**")
    st.subheader(st.session_state.question)

    user_choice = st.radio(
        "Think carefully and select an option:",
        [st.session_state.opt_a, st.session_state.opt_b],
        key=f"radio_q_{st.session_state.q_counter}",
    )

    if st.button("✔️ Check Answer & Watch 3D Animation"):
        st.session_state.show_simulation = True
        st.session_state.sim_html = None  # Force fresh render for this button click

    if st.session_state.show_simulation:
        expected_text = (
            st.session_state.opt_a
            if st.session_state.correct_option == "Option A"
            else st.session_state.opt_b
        )
        if user_choice == expected_text:
            st.success("🎉 Brilliant! That is the correct answer.")
        else:
            st.error("❌ Oops! Incorrect answer. Explore the 3D simulation below to see the intuition.")

        if st.session_state.sim_html is None:
            animation_prompt = f"""
            Return ONLY raw HTML (no markdown fences) for a self-contained Three.js 3D science visualization.
            Topic: '{st.session_state.active_topic}'
            Student Choice: '{user_choice}'

            Requirements:
            - Use ES module importmap pointing 'three' and 'three/addons/' to https://esm.sh/three@0.169.0
            - Dark background (0x1a1a2e), AmbientLight, DirectionalLight, OrbitControls, camera.position.set(0, 4, 9)
            - Bright cartoon-style meshes that animate smoothly
            - No headers/paragraphs outside the canvas; only 2 bottom buttons ("Toggle Spin", "Reset")
            """
            try:
                with st.spinner("🎬 AI Agent is rendering your 3D simulation..."):
                    sim_resp = client.models.generate_content(
                        model=MODEL_NAME,
                        contents=animation_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction="Output ONLY valid raw HTML. Never use ```markdown fences.",
                            temperature=0.4,
                        ),
                    )
                    st.session_state.sim_html = strip_code_fences(sim_resp.text)
            except APIError as e:
                if getattr(e, "code", None) == 429:
                    st.warning("⚠️ Rate limit reached while rendering 3D. Try again in a moment.")
                else:
                    st.error(f"3D generation API error: {e}")
            except Exception as e:
                st.error(f"Visualization error: {e}")

        if st.session_state.sim_html:
            components.html(st.session_state.sim_html, height=500)
                
