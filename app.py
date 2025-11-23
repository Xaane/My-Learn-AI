import streamlit as st
import pandas as pd
from pypdf import PdfReader
from docx import Document
from google import genai
from google.genai import types

# ==========================================
# 1. INITIALISATION & FONCTIONS UTILITAIRES
# ==========================================

# Définition de la clé API (Utilisation de st.secrets recommandée en production)
# Remplacer par st.secrets["GEMINI_API_KEY"] si vous utilisez un fichier secrets.toml
GOOGLE_API_KEY = st.secrets["GEMINI_API_KEY"]

# Stockage de la réponse IA pour la réinitialisation
if 'ai_response' not in st.session_state:
    st.session_state.ai_response = None

def extract_text_from_file(uploaded_file):
    """Extrait le texte brut du fichier."""
    text = ""
    try:
        if uploaded_file.type == "application/pdf":
            reader = PdfReader(uploaded_file)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        elif uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
            doc = Document(uploaded_file)
            for para in doc.paragraphs:
                text += para.text + "\n"
        elif uploaded_file.type in ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "text/csv"]:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            text = df.to_string(index=False)
        elif uploaded_file.type == "text/plain":
            text = uploaded_file.read().decode("utf-8")
    except Exception as e:
        st.error(f"Erreur de lecture du fichier : {e}")
        return None
    return text

# ==========================================
# 2. CONFIGURATION & INTERFACE UTILISATEUR
# ==========================================

st.set_page_config(page_title="Prof IA Pro", page_icon="🎓", layout="wide")

st.title("🎓 Prof IA Pro")

# ==========================================
# 3. LAYOUT ET LOGIQUE
# ==========================================

# Conteneur principal pour les entrées (col1)
input_container = st.container()
# Conteneur pour la sortie et le bouton de réinitialisation (col2)
output_container = st.container()

with input_container:
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("1. Contenu à analyser")
        # Widget pour uploader les fichiers
        uploaded_file = st.file_uploader(
            "Fichier (PDF, Word, Excel/CSV)", 
            type=["pdf", "docx", "txt", "xlsx", "csv"],
            label_visibility="collapsed"
        )
        
        # Section consignes dans un expander pour une meilleure UX
        with st.expander("2. Consignes spécifiques (Optionnel)"):
            user_notes = st.text_area(
                "Ajoutez une consigne :",
                placeholder="Ex: Insiste surtout sur le chapitre 2...",
                height=100,
                label_visibility="collapsed"
            )
        
        process_btn = st.button("🪄 Lancer l'analyse", type="primary", use_container_width=True)

    with col2:
        # Affichage du résultat dans cette colonne
        st.subheader("3. 💡 Résultat")
        
        if st.session_state.ai_response:
            st.markdown(st.session_state.ai_response)
            
            # --- Bouton de réinitialisation après l'affichage du résultat ---
            if st.button("🔄 Analyser un autre cours", use_container_width=True):
                st.session_state.ai_response = None
                st.rerun()
                
        elif process_btn:
            # --- Logique d'appel API au clic ---
            
            # Initialisation Client API
            try:
                client = genai.Client(api_key=GOOGLE_API_KEY)
            except Exception as e:
                st.error(f"Erreur Client: {e}")
                
            full_content = ""
            
            # A. Consolidation du contenu
            if uploaded_file:
                with st.status("Lecture du fichier en cours..."):
                    file_text = extract_text_from_file(uploaded_file)
                    if file_text:
                        full_content += f"--- CONTENU DU FICHIER ({uploaded_file.name}) ---\n{file_text}\n\n"
                        st.success("Fichier lu avec succès !")
                    
            if user_notes:
                full_content += f"--- NOTES DE L'ÉTUDIANT ---\n{user_notes}"
                
            # B. Appel à l'IA
            if not full_content:
                st.warning("Veuillez uploader un fichier ou écrire du texte.")
            else:
                with st.spinner('Le prof analyse votre cours...'):
                    try:
                        response = client.models.generate_content(
                            # Correction du modèle vers 1.5 Pro
                            model="gemini-2.5-pro", 
                            contents=full_content,
                            config=types.GenerateContentConfig(
                                system_instruction="""
                                    Tu es un professeur expert en pédagogie et vulgarisation.
                                    Ton rôle est de structurer et clarifier les cours fournis.
                                    
                                    Règles strictes :
                                    1. FORMAT : Utilise du Markdown propre.
                                    2. CLARTÉ : Fais des analogies concrètes.
                                    3. MATHS : Utilise LaTeX ($...$) pour les formules.
                                    4. QUIZ : Termine toujours par 5 questions pour tester la compréhension.
                                    5. Simplifie les concepts et explications, comme à un enfant de 12 ans.
                                    6. Utilie des analogies, des comparaisons, des liens externes et autres outils pédagogiques pendant les explications pour enrichir l'explication.
                                """,
                                temperature=0.5 # Plus de précision avec le modèle PRO
                            )
                        )
                        st.session_state.ai_response = response.text
                        st.rerun() # Rafraîchit pour afficher le résultat dans le bloc du haut
                        
                    except Exception as e:
                        st.error(f"Erreur API : {e}")

        else:
            # Message d'accueil initial
            st.info("Le résultat de l'analyse s'affichera ici après avoir cliqué sur 'Lancer l'analyse'.")