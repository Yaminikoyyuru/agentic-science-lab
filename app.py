import streamlit as st
import google.generativeai as genai
import streamlit.components.v1 as components
from google.api_core.exceptions import ResourceExhausted  # Imported to handle rate limits

# Securely grab the API Key
if "GEMINI_API_KEY" in st.secrets:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
else:
    st.error("Missing Gemini API Key. Please add it to your Streamlit Secrets Management dashboard.")
    st.stop()

# Configuration for the latest Frontier Models
genai.configure(api_key=GEMINI_API_KEY)

st.set_page_config(page_title="Agentic AI 3D Kids Lab", layout="centered")
st.title("🤔 Curio3D AI ")
st.write("An Interactive 3D Simulation Science Game Powered by AI Agents")

# Initialize robust session states
if 'question' not in st.session_state:
    st.session_state.question = None
    st.session_state.opt_a = ""
    st.session_state.opt_b = ""
    st.session_state.correct_answer = None
if 'q_counter' not in st.session_state:
    st.session_state.q_counter = 0
if 'show_simulation' not in st.session_state:
    st.session_state.show_simulation = False

# Premium Feature: Clean Slate. No dropdowns. Just open-ended typing!
topic = st.text_input(
    "Type ANY Science Topic you want to explore (e.g., Volcanoes, Solar System, Black Holes, Magnets):", 
    placeholder="e.g., Space Travel, How Plants Breathe, Atoms..."
)

if st.button("🚀 Ask a New Question"):
    if not topic.strip():
        st.warning("Please type a topic first to let the AI Agent build your lab!")
    else:
        st.session_state.question = None
        st.session_state.opt_a = ""
        st.session_state.opt_b = ""
        st.session_state.correct_answer = None
        st.session_state.show_simulation = False
        st.session_state.q_counter += 1  
        
        # Enforcing clean text output for questions
        model = genai.GenerativeModel(
            'gemini-3.6-flash',
            system_instruction="You are an expert K-12 science educator. Always output response exactly in the requested format."
        )
        
        prompt = f"""
        You are an advanced Agentic K-12 Science Educator AI. Create a highly engaging, conceptual science question suitable for a 10-year-old child (Grade 4-6 level) about the topic: '{topic}'.
        
        STRICT RULES FOR DYNAMIC GENERATION:
1. NO REPETITION & RANDOMISATION: Every time you are called, you must formulate a completely fresh, unique question. Do not repeat standard textbook questions. Look for a creative angle.
2. MANDATORY K-12 DOWN-SCALING: If the user types an advanced, complex college-level topic (like Quantum Mechanics, Advanced Calculus, Relativity, String Theory), you MUST automatically scale it down. Translate it into an everyday physical concept that a 10-year-old can easily understand and visualize (e.g., convert Quantum Mechanics into a basic question about how light/photons bounce or how basic atoms look).
3. FORMAT: Provide the question, exactly 2 options (one right, one wrong), and specify which option letter is correct.
        
        Format your response EXACTLY like this:
        Question: [Your unique question in English]
        Option A: [Option A text in English]
        Option B: [Option B text in English]
        Correct: [Option A or Option B]
        """
        try:
            with st.spinner("🧠 AI Agent is dynamically brainstorming a fresh question..."):
                response = model.generate_content(prompt)
                lines = response.text.split('\n')
                for line in lines:
                    if line.startswith("Question:"): st.session_state.question = line.replace("Question:", "").strip()
                    if line.startswith("Option A:"): st.session_state.opt_a = line.replace("Option A:", "").strip()
                    if line.startswith("Option B:"): st.session_state.opt_b = line.replace("Option B:", "").strip()
                    if line.startswith("Correct:"): st.session_state.correct_answer = line.replace("Correct:", "").strip()
        except ResourceExhausted:
            st.error("🛑 Gemini API Free Quota Exhausted. Please wait 1-2 minutes and try again!")
        except Exception as e:
            st.error(f"Sync Error. Details: {e}")

if st.session_state.question:
    st.subheader(st.session_state.question)
    user_choice = st.radio("Think carefully and select an option:", 
                           [st.session_state.opt_a, st.session_state.opt_b], 
                           key=f"radio_q_{st.session_state.q_counter}")
    
    if st.button("✔️ Check Answer & Watch 3D Animation") or st.session_state.show_simulation:
        st.session_state.show_simulation = True
        is_correct = "correct" if (("Option A" in st.session_state.correct_answer and user_choice == st.session_state.opt_a) or ("Option B" in st.session_state.correct_answer and user_choice == st.session_state.opt_b)) else "incorrect"
        
        if is_correct == "correct":
            st.success("🎉 Brilliant! That is the correct answer.")
        else:
            st.error("❌ Oops! Incorrect answer. But explore the 3D physics simulation below to learn why!")
            
        # Enforcing raw code output via system_instruction to guarantee no markdown backticks
        model = genai.GenerativeModel(
            'gemini-3.6-flash',
            system_instruction="You are a raw code generator. Never wrap your responses in markdown code blocks like ```html. Output only the pure HTML/JavaScript code text."
        )
        
        with st.spinner("🎬 AI Agent is autonomously rendering your clean 3D simulation... Please wait!"):
            animation_prompt = f"""
            Generate a single, complete HTML page that imports Three.js (via https://cloudflare.com) and OrbitControls (via https://jsdelivr.net) to render a fully functional, visible, and interactive 3D physics simulation.
            Topic: '{topic}', Student Choice: '{user_choice}'.
            
            STRICT TECHNICAL & VISUAL REQUIREMENTS (To prevent blank screens):
1. GUARANTEED VISIBILITY: Set a clear, dark background color for the renderer (e.g., `renderer.setClearColor(0x1a1a2e, 1);`) so objects are sharply visible.
2. LIGHTING & COLOR: Add BOTH a strong `AmbientLight(0xffffff, 0.8)` and a `DirectionalLight(0xffffff, 1.0)` positioned at (5, 10, 7) so all 3D meshes are perfectly lit and colorful.
3. CAMERA POSITIONING: Position the camera close enough to see the action perfectly (e.g., `camera.position.set(0, 5, 10);`) and ensure `camera.lookAt(0,0,0)` or `controls.update()` is called properly.
4. K-12 SIMPLICITY: Use bright, vibrant, cartoonish colors for materials (MeshStandardMaterial or MeshPhongMaterial). For complex topics, just bounce, scale or rotate shiny spheres/cubes.
5. NO TEXT OVERLAYS: Do NOT write any HTML headers, paragraphs, or explanations outside the canvas. Only the raw 3D canvas and absolute-positioned functional buttons are allowed at the bottom.
6. INTERACTION: Setup clear HTML control buttons (e.g., "Animate", "Reset") absolute positioned at the bottom, and add explicit JS event listeners to mutate object parameters (position, speed, or rotation) instantly.
            
            Return ONLY valid, raw HTML/JavaScript code. No markdown, no triple backticks. Just raw HTML code.
            """
            try:
                html_code = model.generate_content(animation_prompt).text
                
                # Robust string cleaning to strip any accidental markdown blocks safely (Bug Fixed)
                html_code = html_code.strip()
                if html_code.startswith("```html"):
                    html_code = html_code.replace("```html", "", 1)
                elif html_code.startswith("```"):
                    html_code = html_code.replace("```", "", 1)
                    
                if html_code.endswith("```"):
                    html_code = html_code.rsplit("```", 1)[0]
                    
                html_code = html_code.strip()
                    
                # Rendering the cleaned HTML component with a fixed safe height
                components.html(html_code, height=500)
            except ResourceExhausted:
                st.warning("⚠️ API Rate Limit reached while rendering 3D. Please wait a minute and click 'Check Answer' again.")
            except Exception as e:
                st.error(f"Visualization Error: {e}") import streamlit as st
import google.generativeai as genai
import streamlit.components.v1 as components
from google.api_core.exceptions import ResourceExhausted  # Imported to handle rate limits

# Securely grab the API Key
if "GEMINI_API_KEY" in st.secrets:
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
else:
    st.error("Missing Gemini API Key. Please add it to your Streamlit Secrets Management dashboard.")
    st.stop()

# Configuration for the latest Frontier Models
genai.configure(api_key=GEMINI_API_KEY)

st.set_page_config(page_title="Agentic AI 3D Kids Lab", layout="centered")
st.title("🤔 Curio3D AI ")
st.write("An Interactive 3D Simulation Science Game Powered by AI Agents")

# Initialize robust session states
if 'question' not in st.session_state:
    st.session_state.question = None
    st.session_state.opt_a = ""
    st.session_state.opt_b = ""
    st.session_state.correct_answer = None
if 'q_counter' not in st.session_state:
    st.session_state.q_counter = 0
if 'show_simulation' not in st.session_state:
    st.session_state.show_simulation = False

# Premium Feature: Clean Slate. No dropdowns. Just open-ended typing!
topic = st.text_input(
    "Type ANY Science Topic you want to explore (e.g., Volcanoes, Solar System, Black Holes, Magnets):", 
    placeholder="e.g., Space Travel, How Plants Breathe, Atoms..."
)

if st.button("🚀 Ask a New Question"):
    if not topic.strip():
        st.warning("Please type a topic first to let the AI Agent build your lab!")
    else:
        st.session_state.question = None
        st.session_state.opt_a = ""
        st.session_state.opt_b = ""
        st.session_state.correct_answer = None
        st.session_state.show_simulation = False
        st.session_state.q_counter += 1  
        
        # Enforcing clean text output for questions
        model = genai.GenerativeModel(
            'gemini-3.6-flash',
            system_instruction="You are an expert K-12 science educator. Always output response exactly in the requested format."
        )
        
        prompt = f"""
        You are an advanced Agentic K-12 Science Educator AI. Create a highly engaging, conceptual science question suitable for a 10-year-old child (Grade 4-6 level) about the topic: '{topic}'.
        
        STRICT RULES FOR DYNAMIC GENERATION:
1. NO REPETITION & RANDOMISATION: Every time you are called, you must formulate a completely fresh, unique question. Do not repeat standard textbook questions. Look for a creative angle.
2. MANDATORY K-12 DOWN-SCALING: If the user types an advanced, complex college-level topic (like Quantum Mechanics, Advanced Calculus, Relativity, String Theory), you MUST automatically scale it down. Translate it into an everyday physical concept that a 10-year-old can easily understand and visualize (e.g., convert Quantum Mechanics into a basic question about how light/photons bounce or how basic atoms look).
3. FORMAT: Provide the question, exactly 2 options (one right, one wrong), and specify which option letter is correct.
        
        Format your response EXACTLY like this:
        Question: [Your unique question in English]
        Option A: [Option A text in English]
        Option B: [Option B text in English]
        Correct: [Option A or Option B]
        """
        try:
            with st.spinner("🧠 AI Agent is dynamically brainstorming a fresh question..."):
                response = model.generate_content(prompt)
                lines = response.text.split('\n')
                for line in lines:
                    if line.startswith("Question:"): st.session_state.question = line.replace("Question:", "").strip()
                    if line.startswith("Option A:"): st.session_state.opt_a = line.replace("Option A:", "").strip()
                    if line.startswith("Option B:"): st.session_state.opt_b = line.replace("Option B:", "").strip()
                    if line.startswith("Correct:"): st.session_state.correct_answer = line.replace("Correct:", "").strip()
        except ResourceExhausted:
            st.error("🛑 Gemini API Free Quota Exhausted. Please wait 1-2 minutes and try again!")
        except Exception as e:
            st.error(f"Sync Error. Details: {e}")

if st.session_state.question:
    st.subheader(st.session_state.question)
    user_choice = st.radio("Think carefully and select an option:", 
                           [st.session_state.opt_a, st.session_state.opt_b], 
                           key=f"radio_q_{st.session_state.q_counter}")
    
    if st.button("✔️ Check Answer & Watch 3D Animation") or st.session_state.show_simulation:
        st.session_state.show_simulation = True
        is_correct = "correct" if (("Option A" in st.session_state.correct_answer and user_choice == st.session_state.opt_a) or ("Option B" in st.session_state.correct_answer and user_choice == st.session_state.opt_b)) else "incorrect"
        
        if is_correct == "correct":
            st.success("🎉 Brilliant! That is the correct answer.")
        else:
            st.error("❌ Oops! Incorrect answer. But explore the 3D physics simulation below to learn why!")
            
        # Enforcing raw code output via system_instruction to guarantee no markdown backticks
        model = genai.GenerativeModel(
            'gemini-3.6-flash',
            system_instruction="You are a raw code generator. Never wrap your responses in markdown code blocks like ```html. Output only the pure HTML/JavaScript code text."
        )
        
        with st.spinner("🎬 AI Agent is autonomously rendering your clean 3D simulation... Please wait!"):
            animation_prompt = f"""
            Generate a single, complete HTML page that imports Three.js (via https://cloudflare.com) and OrbitControls (via https://jsdelivr.net) to render a fully functional, visible, and interactive 3D physics simulation.
            Topic: '{topic}', Student Choice: '{user_choice}'.
            
            STRICT TECHNICAL & VISUAL REQUIREMENTS (To prevent blank screens):
1. GUARANTEED VISIBILITY: Set a clear, dark background color for the renderer (e.g., `renderer.setClearColor(0x1a1a2e, 1);`) so objects are sharply visible.
2. LIGHTING & COLOR: Add BOTH a strong `AmbientLight(0xffffff, 0.8)` and a `DirectionalLight(0xffffff, 1.0)` positioned at (5, 10, 7) so all 3D meshes are perfectly lit and colorful.
3. CAMERA POSITIONING: Position the camera close enough to see the action perfectly (e.g., `camera.position.set(0, 5, 10);`) and ensure `camera.lookAt(0,0,0)` or `controls.update()` is called properly.
4. K-12 SIMPLICITY: Use bright, vibrant, cartoonish colors for materials (MeshStandardMaterial or MeshPhongMaterial). For complex topics, just bounce, scale or rotate shiny spheres/cubes.
5. NO TEXT OVERLAYS: Do NOT write any HTML headers, paragraphs, or explanations outside the canvas. Only the raw 3D canvas and absolute-positioned functional buttons are allowed at the bottom.
6. INTERACTION: Setup clear HTML control buttons (e.g., "Animate", "Reset") absolute positioned at the bottom, and add explicit JS event listeners to mutate object parameters (position, speed, or rotation) instantly.
            
            Return ONLY valid, raw HTML/JavaScript code. No markdown, no triple backticks. Just raw HTML code.
            """
            try:
                html_code = model.generate_content(animation_prompt).text
                
                # Robust string cleaning to strip any accidental markdown blocks safely (Bug Fixed)
                html_code = html_code.strip()
                if html_code.startswith("```html"):
                    html_code = html_code.replace("```html", "", 1)
                elif html_code.startswith("```"):
                    html_code = html_code.replace("```", "", 1)
                    
                if html_code.endswith("```"):
                    html_code = html_code.rsplit("```", 1)[0]
                    
                html_code = html_code.strip()
                    
                # Rendering the cleaned HTML component with a fixed safe height
                components.html(html_code, height=500)
            except ResourceExhausted:
                st.warning("⚠️ API Rate Limit reached while rendering 3D. Please wait a minute and click 'Check Answer' again.")
            except Exception as e:
                st.error(f"Visualization Error: {e}") how is my code
