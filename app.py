import streamlit as st
import requests
import os
import time
import json

# FeivAI - Streamlit chat app
# Seguridad: la API key debe estar en Streamlit Secrets (st.secrets) o en la variable de entorno GROC_API_KEY.

st.set_page_config(page_title="FeivAI Chat", layout="wide")
st.title("FeivAI Chat")
st.write("Chat con tu modelo usando GROQ — la clave permanece en el servidor.")

# Leer clave (Streamlit Cloud: st.secrets; local: env var)
API_KEY = None
try:
    API_KEY = st.secrets.get("GROC_API_KEY")
except Exception:
    API_KEY = None
if not API_KEY:
    API_KEY = os.getenv("GROC_API_KEY")

GROQ_URL = None
try:
    GROQ_URL = st.secrets.get("GROQ_URL")
except Exception:
    GROQ_URL = None
if not GROQ_URL:
    GROQ_URL = os.getenv("GROQ_URL") or "https://api.groq.example/v1/query"

if not API_KEY:
    st.warning("No se encontró la clave API. Configúrala en Streamlit Secrets (GROC_API_KEY) o en la variable de entorno GROC_API_KEY.")
    st.stop()

# Historial y control de spam/cooldown simple
if "history" not in st.session_state:
    st.session_state.history = []  # lista de dicts: {role: 'user'|'bot', text: str, ts: number}
if "last_call" not in st.session_state:
    st.session_state.last_call = 0
if "calls_count" not in st.session_state:
    st.session_state.calls_count = 0

COOLDOWN_SECONDS = 2
MAX_CALLS_PER_SESSION = 200

# UI lateral con info y controles
with st.sidebar:
    st.header("Controles")
    if st.button("Limpiar chat"):
        st.session_state.history = []
        st.session_state.calls_count = 0
        st.session_state.last_call = 0
        st.experimental_rerun()
    if st.button("Descargar historial"):
        if st.session_state.history:
            st.download_button("Descargar JSON", data=json.dumps(st.session_state.history, ensure_ascii=False, indent=2), file_name="feivai_history.json", mime="application/json")
        else:
            st.info("No hay historial para descargar.")
    st.markdown("---")
    st.markdown(f"**Límite por sesión:** {MAX_CALLS_PER_SESSION} llamadas")
    st.markdown(f"**Cooldown por envío:** {COOLDOWN_SECONDS}s")
    st.markdown("**Seguridad:** la clave está en el servidor; no se expone al navegador.")

# Entrada de usuario
with st.form("chat_form", clear_on_submit=True):
    user_input = st.text_area("Escribe tu mensaje:", height=140, placeholder="Hola, pregunta lo que quieras...")
    submitted = st.form_submit_button("Enviar")


def call_groq(message):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    body = {"input": message}
    resp = requests.post(GROQ_URL, json=body, headers=headers, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    # Ajusta según la respuesta real de la API GROQ
    reply = data.get("output") or (data.get("choices") and data["choices"][0].get("text")) or json.dumps(data, ensure_ascii=False)
    return reply

if submitted:
    now = time.time()
    if st.session_state.calls_count >= MAX_CALLS_PER_SESSION:
        st.error("Has alcanzado el número máximo de llamadas para esta sesión. Refresca la página para iniciar otra sesión.")
    elif now - st.session_state.last_call < COOLDOWN_SECONDS:
        st.warning(f"Espera {int(COOLDOWN_SECONDS - (now - st.session_state.last_call))}s antes de enviar otra petición.")
    elif not user_input or not user_input.strip():
        st.warning("Escribe un mensaje.")
    else:
        st.session_state.last_call = now
        st.session_state.calls_count += 1
        st.session_state.history.append({"role": "user", "text": user_input, "ts": now})
        try:
            with st.spinner("Consultando al modelo..."):
                reply = call_groq(user_input)
            st.session_state.history.append({"role": "bot", "text": reply, "ts": time.time()})
        except requests.exceptions.HTTPError as e:
            err_text = ''
            try:
                err_text = e.response.text
            except Exception:
                err_text = str(e)
            st.error(f"Error en la API externa: {e} - {err_text}")
        except Exception as e:
            st.error(f"Error al llamar a la API: {e}")

# Mostrar historial con estilo de chat (usa st.chat_message si está disponible)
chat_container = st.container()
with chat_container:
    for m in st.session_state.history:
        role = m.get("role")
        text = m.get("text")
        if hasattr(st, "chat_message"):
            with st.chat_message("user" if role == "user" else "assistant"):
                st.markdown(text)
        else:
            if role == "user":
                st.markdown(f"**Tú:** {text}")
            else:
                st.markdown(f"**Bot:** {text}")

# Footer con info rápida
st.markdown("---")
st.caption("FeivAI — Mantén tu GROC_API_KEY en Streamlit Secrets. Si la clave fue expuesta, rótaa y no la subas al repo.")
