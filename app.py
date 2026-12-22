import json
import streamlit as st
import google.generativeai as genai
import streamlit.components.v1 as components
from google.api_core.exceptions import ResourceExhausted


def normalize_model_name(raw_name: str, default: str = "gemini-3.5-flash-lite") -> str:
    name = (raw_name or "").strip().strip('"').strip("'")
    if name.startswith("models/"):
        name = name.split("/", 1)[1]
    return name or default


# Securely grab the API Key
if "GEMINI_API_KEY" in st.secrets:
    GEMINI_API_KEY = str(st.secrets["GEMINI_API_KEY"]).strip()
else:
    st.error("Missing Gemini API Key. Please add it to your Streamlit Secrets Management dashboard.")
    st.stop()

genai.configure(api_key=GEMINI_API_KEY)

st.set_page_config(page_title="Agentic AI 3D Kids Lab", layout="centered")
st.title("🤔 Curio3D AI")
st.write("An Interactive 3D Simulation Science Game Powered by AI Agents")

default_model = normalize_model_name(
    st.secrets.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
)

with st.sidebar:
    st.subheader("Model Settings")
    model_input = st.text_input("Gemini Model ID", value=default_model)
    MODEL_NAME = normalize_model_name(model_input, default_model)
    st.caption(f"Active model: `{MODEL_NAME}`")

# Session state defaults
defaults = {
    "question": None,
    "opt_a": "",
    "opt_b": "",
    "correct_answer": None,
    "q_counter": 0,
    "show_simulation": False,
    "html_code": None,
    "sim_topic": None,
    "sim_choice": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def strip_code_fences(text: str, lang: str = "") -> str:
    cleaned = (text or "").strip()
    prefix = f"```{lang}"
    if cleaned.startswith(prefix):
        cleaned = cleaned[len(prefix):]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    return cleaned.strip()


def parse_question_json(raw_text: str) -> dict:
    cleaned = strip_code_fences(raw_text, "json")
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start:end + 1]
    data = json.loads(cleaned)
    correct = str(data.get("correct", "")).strip().upper()
    return {
        "question": str(data["question"]).strip(),
        "option_a": str(data["option_a"]).strip(),
        "option_b": str(data["option_b"]).strip(),
        "correct": "Option B" if "B" in correct and "A" not in correct else "Option A",
    }


topic = st.text_input(
    "Type ANY Science Topic you want to explore (e.g., Volcanoes, Solar System, Black Holes, Magnets):",
    placeholder="e.g., Space Travel, How Plants Breathe, Atoms...",
)

col1, col2 = st.columns([3, 1])
with col1:
    ask_clicked = st.button("🚀 Ask a New Question", use_container_width=True)
with col2:
    if st.button("🔄 Reset", use_container_width=True):
        for k, v in defaults.items():
            st.session_state[k] = v
        st.rerun()

if ask_clicked:
    if not topic.strip():
        st.warning("Please type a topic first to let the AI Agent build your lab!")
    else:
        st.session_state.question = None
        st.session_state.opt_a = ""
        st.session_state.opt_b = ""
        st.session_state.correct_answer = None
        st.session_state.show_simulation = False
        st.session_state.html_code = None
        st.session_state.sim_topic = None
        st.session_state.sim_choice = None
        st.session_state.q_counter += 1

        model = genai.GenerativeModel(
            MODEL_NAME,
            system_instruction="You are a K-12 science educator. Return ONLY valid JSON.",
        )

        prompt = f"""
Create a fresh, engaging Grade 4-6 science question about '{topic.strip()}'.
If '{topic.strip()}' is advanced (like Quantum Mechanics, Relativity, Calculus), down-scale it to a visual everyday concept.
Do not repeat textbook clichés.

Return ONLY this JSON structure:
{{
  "question": "string",
  "option_a": "string",
  "option_b": "string",
  "correct": "A"
}}
"""
        try:
            with st.spinner("🧠 AI Agent is dynamically brainstorming a fresh question..."):
                response = model.generate_content(prompt)
                parsed = parse_question_json(response.text)
                st.session_state.question = parsed["question"]
                st.session_state.opt_a = parsed["option_a"]
                st.session_state.opt_b = parsed["option_b"]
                st.session_state.correct_answer = parsed["correct"]
        except ResourceExhausted:
            st.error("🛑 Gemini API Free Quota Exhausted. Please wait 1-2 minutes and try again!")
        except Exception as e:
            st.error(f"Question Sync Error: {e}")

if st.session_state.question:
    st.subheader(st.session_state.question)
    user_choice = st.radio(
        "Think carefully and select an option:",
        [st.session_state.opt_a, st.session_state.opt_b],
        key=f"radio_q_{st.session_state.q_counter}",
    )

    if st.button("✔️ Check Answer & Watch 3D Animation"):
        st.session_state.show_simulation = True

    if st.session_state.show_simulation:
        is_correct = (
            (st.session_state.correct_answer == "Option A" and user_choice == st.session_state.opt_a)
            or (st.session_state.correct_answer == "Option B" and user_choice == st.session_state.opt_b)
        )

        if is_correct:
            st.success("🎉 Brilliant! That is the correct answer.")
        else:
            st.error("❌ Oops! Incorrect answer. Explore the 3D physics simulation below to learn why!")

        # Cache 3D simulation per (q_counter, topic, user_choice) so reruns don't re-hit API
        cache_key = (st.session_state.q_counter, topic.strip(), user_choice)
        current_key = (st.session_state.q_counter, st.session_state.sim_topic, st.session_state.sim_choice)

        if st.session_state.html_code is None or current_key != cache_key:
            model = genai.GenerativeModel(
                MODEL_NAME,
                system_instruction="You are a raw HTML/JS generator. Never use markdown fences.",
            )
            animation_prompt = f"""
Generate a single complete HTML document with an interactive Three.js 3D science simulation.
Topic: '{topic.strip()}'
Student Choice: '{user_choice}'

STRICT RULES:
1. Use this exact importmap and ES module imports:
<script type="importmap">
{{
  "imports": {{
    "three": "[https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js](https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js)",
    "three/addons/": "[https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/](https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/)"
  }}
}}
</script>
2. Wrap initialization in try/catch and render any error in a visible #err div.
3. Dark background (0x1a1a2e), AmbientLight(0xffffff, 0.8), DirectionalLight(0xffffff, 1.0) at (5, 10, 7), OrbitControls with damping.
4. No external text headers/paragraphs outside the canvas. Add bottom-positioned buttons (e.g., Animate, Reset) that mutate animation state cleanly.
5. Return ONLY raw HTML.
"""
            try:
                with st.spinner("🎬 AI Agent is rendering your 3D simulation..."):
                    resp = model.generate_content(animation_prompt)
                    html_code = strip_code_fences(resp.text, "html")
                    st.session_state.html_code = html_code
                    st.session_state.sim_topic = topic.strip()
                    st.session_state.sim_choice = user_choice
            except ResourceExhausted:
                st.warning("⚠️ API Rate Limit reached while rendering 3D. Please wait a minute and try again.")
            except Exception as e:
                st.error(f"Visualization Error: {e}")

        if st.session_state.html_code:
            components.html(st.session_state.html_code, height=520, scrolling=False)
