"""
Streamlit Demo — Clinical Pre-Analysis Pipeline
Interactive interface for the hybrid NLP pipeline.
Input: raw clinical note → Output: Phenopacket (ISO 4454:2022)
"""

import streamlit as st
import json
import time
import os
import sys

# ── Ensure project root is on path ──────────────────────────────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


# ── Page config ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Clinical Pre-Analysis Pipeline",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

    .main-header {
        background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 50%, #0f766e 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .main-header h1 { margin: 0; font-size: 1.8rem; font-weight: 700; }
    .main-header p  { margin: 0.4rem 0 0 0; opacity: 0.85; font-size: 0.95rem; }

    .metric-card {
        background: linear-gradient(135deg, #f8fafc, #f1f5f9);
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
    }
    .metric-card h3 { margin: 0; font-size: 1.8rem; color: #0f766e; }
    .metric-card p  { margin: 0.3rem 0 0 0; font-size: 0.8rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; }

    .entity-tag {
        display: inline-block;
        padding: 0.25rem 0.7rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 500;
        margin: 0.15rem;
    }
    .entity-problem  { background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; }
    .entity-treatment { background: #eff6ff; color: #1e40af; border: 1px solid #bfdbfe; }
    .entity-test      { background: #f0fdf4; color: #166534; border: 1px solid #bbf7d0; }

    .hpo-row {
        background: #f8fafc;
        border-left: 4px solid #0f766e;
        padding: 0.6rem 1rem;
        margin: 0.4rem 0;
        border-radius: 0 8px 8px 0;
        font-size: 0.85rem;
    }
    .hpo-id   { font-family: monospace; font-weight: 600; color: #0f766e; }
    .hpo-label { color: #1e293b; }
    .hpo-evidence { color: #94a3b8; font-size: 0.75rem; }

    div[data-testid="stExpander"] { border: 1px solid #e2e8f0; border-radius: 12px; }

    .negated-tag {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        background: #fef3c7;
        color: #92400e;
        border: 1px solid #fde68a;
    }

    .stTextArea textarea {
        font-family: 'Courier New', monospace !important;
        font-size: 0.85rem !important;
    }
</style>
""", unsafe_allow_html=True)


# ── Header ──────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>🧬 Module de Pré-Analyse Clinique Hybride</h1>
    <p>Pipeline NLP : Désidentification → Extraction NER → Validation NegEx → Normalisation HPO → Phenopacket ISO 4454:2022</p>
</div>
""", unsafe_allow_html=True)


# ── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    similarity_threshold = st.slider(
        "Seuil SapBERT (cosine similarity)",
        min_value=0.50, max_value=0.95, value=0.70, step=0.05,
        help="Seuil minimum de similarité pour accepter un mapping SapBERT vers HPO."
    )
    note_id = st.text_input("ID de la note", value="DEMO_001")

    st.markdown("---")
    st.markdown("### 📋 Exemples rapides")

    if st.button("🦴 Ehlers-Danlos", use_container_width=True):
        st.session_state["sample_note"] = (
            "Patient is a 28-year-old female presenting with chronic joint pain and "
            "recurrent bilateral shoulder dislocations since age 16. She reports skin "
            "that bruises easily and tears with minor trauma. Family history is notable "
            "for her mother having similar joint hypermobility. Physical exam reveals "
            "joint hypermobility with a Beighton score of 7/9, velvety skin with "
            "hyperextensibility, and bilateral knee subluxation. No cardiac murmurs. "
            "Labs show normal inflammatory markers. Assessment: suspected Ehlers-Danlos "
            "syndrome, hypermobility type."
        )

    if st.button("🫁 Gaucher Disease", use_container_width=True):
        st.session_state["sample_note"] = (
            "A 4-year-old male presents with progressive abdominal distension noted "
            "over the past 6 months. Physical exam reveals massive hepatosplenomegaly. "
            "CBC shows pancytopenia with hemoglobin 8.2 g/dL, WBC 3.1, platelets 45K. "
            "Bone marrow biopsy reveals characteristic Gaucher cells. No neurological "
            "deficits. Beta-glucocerebrosidase activity markedly reduced at 0.5 nmol/hr/mg. "
            "Assessment: Gaucher disease type I. Plan: initiate enzyme replacement therapy "
            "with imiglucerase."
        )

    if st.button("🧪 Marfan Syndrome", use_container_width=True):
        st.session_state["sample_note"] = (
            "17-year-old male referred for evaluation of tall stature and pectus "
            "excavatum. Height 195 cm (>99th percentile). Arm span to height ratio 1.06. "
            "Ophthalmology exam reveals bilateral lens subluxation. Echocardiogram shows "
            "aortic root dilation at 4.2 cm with mild mitral valve prolapse. No aortic "
            "dissection. Scoliosis noted on exam. Family history: father had aortic "
            "surgery at age 35. Genetic testing ordered for FBN1 mutation. Assessment: "
            "Marfan syndrome per revised Ghent criteria."
        )

    st.markdown("---")
    st.markdown(
        "<div style='text-align:center; color:#94a3b8; font-size:0.75rem;'>"
        "PFE 2025/2026 — ESI SBA<br>"
        "Ouddane & Ourred"
        "</div>",
        unsafe_allow_html=True
    )


# ── Load pipeline (cached) ─────────────────────────────────────────────────
@st.cache_resource(show_spinner=False)
def load_pipeline(threshold):
    """Load the full pipeline once and cache it."""
    from main_pipeline import FullPipeline
    return FullPipeline(similarity_threshold=threshold)


# ── Main area ───────────────────────────────────────────────────────────────
default_text = st.session_state.get("sample_note", "")

clinical_text = st.text_area(
    "📝 Collez une note clinique ici",
    value=default_text,
    height=220,
    placeholder="Patient is a 45-year-old male presenting with progressive fatigue, joint pain, and...",
)

col_run, col_clear = st.columns([1, 4])
with col_run:
    run_btn = st.button("🚀 Analyser", type="primary", use_container_width=True)
with col_clear:
    if st.button("🗑️ Effacer"):
        st.session_state["sample_note"] = ""
        st.rerun()


# ── Run pipeline ────────────────────────────────────────────────────────────
if run_btn and clinical_text.strip():

    # Load models
    with st.spinner("🔄 Chargement des modèles (première exécution ≈ 30s)..."):
        pipeline = load_pipeline(similarity_threshold)

    # Process
    progress = st.progress(0, text="Étape 1/4 — Désidentification PHI...")
    t0 = time.time()

    result = pipeline.process(
        clinical_text=clinical_text.strip(),
        note_id=note_id,
    )

    elapsed = time.time() - t0
    progress.progress(100, text=f"✅ Terminé en {elapsed:.1f}s")

    step1 = result["step1"]
    step2 = result["step2"]
    phenopacket = result["phenopacket"]

    # ── Metrics row ─────────────────────────────────────────────────────
    st.markdown("---")
    m1, m2, m3, m4 = st.columns(4)

    n_entities = sum(len(v) for v in step1["entities"].values())
    n_normalized = step2.get("stats", {}).get("matched", 0)
    n_features = len(phenopacket.get("phenotypicFeatures", []))
    n_negated = sum(
        1 for f in phenopacket.get("phenotypicFeatures", [])
        if f.get("excluded", False)
    )

    with m1:
        st.markdown(f'<div class="metric-card"><h3>{n_entities}</h3><p>Entités extraites</p></div>', unsafe_allow_html=True)
    with m2:
        st.markdown(f'<div class="metric-card"><h3>{n_normalized}</h3><p>Normalisées HPO</p></div>', unsafe_allow_html=True)
    with m3:
        st.markdown(f'<div class="metric-card"><h3>{n_features}</h3><p>Features Phenopacket</p></div>', unsafe_allow_html=True)
    with m4:
        st.markdown(f'<div class="metric-card"><h3>{elapsed:.1f}s</h3><p>Temps de traitement</p></div>', unsafe_allow_html=True)

    # ── Tabs for results ────────────────────────────────────────────────
    st.markdown("---")
    tab1, tab2, tab3, tab4 = st.tabs([
        "🔒 Texte Désidentifié",
        "🏷️ Entités NER",
        "🧬 Phenopacket ISO 4454",
        "📊 JSON Complet",
    ])

    # Tab 1: De-identified text
    with tab1:
        st.markdown("#### Texte après masquage PHI")
        clean_text = step1.get("clean_text", clinical_text)
        st.code(clean_text, language=None)

        phi_map = step1.get("phi_map", {})
        if phi_map:
            st.markdown("#### PHI détectés et masqués")
            for original, replacement in phi_map.items():
                st.markdown(f"- `{original}` → **{replacement}**")
        else:
            st.info("Aucune information de santé protégée (PHI) détectée.")

    # Tab 2: NER entities
    with tab2:
        entities = step1.get("entities", {})

        for category in ["problem", "treatment", "test"]:
            ents = entities.get(category, [])
            if ents:
                css_class = f"entity-{category}"
                label_map = {"problem": "🔴 Problems", "treatment": "💊 Treatments", "test": "🧪 Tests"}
                st.markdown(f"#### {label_map[category]} ({len(ents)})")
                html_tags = ""
                for e in ents:
                    text = e if isinstance(e, str) else e.get("text", str(e))
                    score = ""
                    if isinstance(e, dict) and "score" in e:
                        score = f" ({e['score']:.3f})"
                    html_tags += f'<span class="entity-tag {css_class}">{text}{score}</span> '
                st.markdown(html_tags, unsafe_allow_html=True)
                st.markdown("")

    # Tab 3: Phenopacket
    with tab3:
        st.markdown("#### Phenotypic Features (ISO 4454:2022)")
        features = phenopacket.get("phenotypicFeatures", [])

        for f in features:
            hpo_id = f.get("type", {}).get("id", "?")
            hpo_label = f.get("type", {}).get("label", "?")
            excluded = f.get("excluded", False)

            # Extract evidence description
            evidence_desc = ""
            ev_list = f.get("evidence", [])
            if ev_list:
                evidence_desc = ev_list[0].get("reference", {}).get("description", "")

            negated_html = ""
            if excluded:
                negated_html = ' <span class="negated-tag">NEGATED</span>'

            st.markdown(
                f'<div class="hpo-row">'
                f'<span class="hpo-id">{hpo_id}</span> — '
                f'<span class="hpo-label">{hpo_label}</span>'
                f'{negated_html}<br>'
                f'<span class="hpo-evidence">{evidence_desc}</span>'
                f'</div>',
                unsafe_allow_html=True
            )

    # Tab 4: Full JSON
    with tab4:
        col_pp, col_full = st.columns(2)
        with col_pp:
            st.markdown("#### Phenopacket JSON")
            st.json(phenopacket)
        with col_full:
            st.markdown("#### Step 2 — Normalization details")
            st.json(step2)

    # ── Download buttons ────────────────────────────────────────────────
    st.markdown("---")
    dl1, dl2, _ = st.columns([1, 1, 3])
    with dl1:
        st.download_button(
            "⬇️ Télécharger Phenopacket",
            data=json.dumps(phenopacket, indent=2, ensure_ascii=False),
            file_name=f"{note_id}_phenopacket.json",
            mime="application/json",
            use_container_width=True,
        )
    with dl2:
        full_output = {
            "note_id": note_id,
            "step1": {
                "clean_text": step1.get("clean_text", ""),
                "phi_map": step1.get("phi_map", {}),
                "entities": step1.get("entities", {}),
            },
            "step2": step2,
            "phenopacket": phenopacket,
        }
        st.download_button(
            "⬇️ Télécharger Sortie Complète",
            data=json.dumps(full_output, indent=2, ensure_ascii=False),
            file_name=f"{note_id}_full_output.json",
            mime="application/json",
            use_container_width=True,
        )

elif run_btn:
    st.warning("⚠️ Veuillez coller une note clinique avant de lancer l'analyse.")
