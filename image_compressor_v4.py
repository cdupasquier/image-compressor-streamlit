import streamlit as st
from PIL import Image
import io
import numpy as np
from skimage.metrics import structural_similarity as ssim


# === PWA integration ===
st.markdown("""
<link rel="manifest" href="manifest.json">
<meta name="theme-color" content="#004D8C">
<script>
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.register('service-worker.js');
}
</script>
""", unsafe_allow_html=True)

# ------------------------------
# CONFIGURATION
# ------------------------------
st.set_page_config(page_title="🧩 Compresseur intelligent d’images — v4 Fast Side", layout="wide", page_icon="🖼️")

st.markdown("""
<style>
body {
    background-color: #f7f9fb;
    color: #1e1e1e;
}
h1, h2, h3, h4 { color: #0078D4; }
.metric-box {
    background-color: #eaf3fc;
    padding: 1rem;
    border-radius: 10px;
    text-align: center;
    font-size: 1.1rem;
    margin: 5px;
    border: 1px solid #d0e4fa;
}
</style>
""", unsafe_allow_html=True)

# ------------------------------
# HEADER
# ------------------------------
st.title("🧩 Compresseur intelligent d’images — v4 Pro Fast & Side-by-Side")
st.caption("⚡ Affichage instantané et persistant, comparaison côte à côte.")

# ------------------------------
# SESSION STATE
# ------------------------------
if "compressed_data" not in st.session_state:
    st.session_state.compressed_data = None
    st.session_state.compressed_image = None
    st.session_state.original_image = None
    st.session_state.stats = None
    st.session_state.format_used = None
    st.session_state.original_size = None

# ------------------------------
# UPLOAD
# ------------------------------
uploaded_file = st.file_uploader(
    "📤 Choisissez une image à compresser (PNG, JPG, JPEG, WEBP, AVIF) :",
    type=["png", "jpg", "jpeg", "webp", "avif"]
)

if uploaded_file:
    image = Image.open(uploaded_file).convert("RGB")
    st.session_state.original_image = image
    st.session_state.original_size = len(uploaded_file.getvalue())
    width, height = image.size

    # ------------------------------
    # PARAMÈTRES
    # ------------------------------
    st.subheader("⚙️ Paramètres de compression")
    col1, col2 = st.columns(2)

    with col1:
        resize_mode = st.radio("🔧 Redimensionnement :", ["Aucun", "Pourcentage", "Personnalisé"], index=0)
        if resize_mode == "Pourcentage":
            scale = st.slider("Taille (%)", 10, 100, 100, step=5)
            new_size = (int(width * scale / 100), int(height * scale / 100))
        elif resize_mode == "Personnalisé":
            new_w = st.number_input("Largeur (px)", min_value=100, max_value=8000, value=width)
            new_h = st.number_input("Hauteur (px)", min_value=100, max_value=8000, value=height)
            new_size = (int(new_w), int(new_h))
        else:
            new_size = (width, height)

    with col2:
        quality = st.slider("🎚️ Qualité (JPEG/WEBP)", 10, 100, 85, step=1)
        format_choice = st.selectbox("📦 Format de sortie", ["Auto (recommandé)", "JPEG", "WEBP", "PNG"])
        optimize = st.checkbox("🔧 Optimiser la compression", value=True)
        size_target = st.number_input("🎯 Taille cible (Ko, optionnel)", min_value=0, value=0)
        recompress = st.button("🚀 (Re)compresser")

    # ------------------------------
    # COMPRESSION
    # ------------------------------
    if format_choice == "Auto (recommandé)":
        # Détection automatique du format via Pillow
        detected_format = Image.open(uploaded_file).format.lower()
        if detected_format in ["png", "webp"]:
            format_choice = "WEBP"
        elif "transparency" in image.info:
            format_choice = "PNG"
        else:
            format_choice = "JPEG"

    if recompress or st.session_state.compressed_data is None:
        working_img = image
        if new_size != (width, height):
            working_img = image.resize(new_size)

        if size_target > 0:
            q = int(quality * (st.session_state.original_size / (size_target * 1024)))
            quality = max(10, min(95, q))

        buffer = io.BytesIO()
        working_img.save(buffer, format=format_choice, optimize=optimize, quality=quality)
        compressed_bytes = buffer.getvalue()
        compressed_image = Image.open(io.BytesIO(compressed_bytes))
        compressed_size = len(compressed_bytes)
        gain = 100 - (compressed_size / st.session_state.original_size * 100)

        try:
            original_arr = np.array(st.session_state.original_image)
            compressed_arr = np.array(compressed_image)
            score, _ = ssim(original_arr, compressed_arr, channel_axis=2, full=True)
            ssim_score = score * 100
        except Exception:
            ssim_score = 0

        st.session_state.compressed_data = compressed_bytes
        st.session_state.compressed_image = compressed_image
        st.session_state.stats = {
            "gain": gain,
            "compressed_size": compressed_size,
            "ssim": ssim_score,
            "resolution": new_size
        }
        st.session_state.format_used = format_choice

# ------------------------------
# AFFICHAGE SIDE BY SIDE
# ------------------------------
if st.session_state.original_image is not None:
    st.subheader("🔍 Comparaison avant / après")
    colA, colB = st.columns(2)

    with colA:
        st.image(
            st.session_state.original_image,
            caption=f"Original — {st.session_state.original_size/1024:.1f} Ko",
            use_container_width=True
        )

    with colB:
        if st.session_state.compressed_image is not None:
            stats = st.session_state.stats
            st.image(
                st.session_state.compressed_image,
                caption=f"Compressée — {stats['compressed_size']/1024:.1f} Ko",
                use_container_width=True
            )

# ------------------------------
# STATS ET TÉLÉCHARGEMENT
# ------------------------------
if st.session_state.stats:
    stats = st.session_state.stats
    st.subheader("📊 Statistiques de compression")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Résolution", f"{stats['resolution'][0]}×{stats['resolution'][1]} px")
    c2.metric("Gain", f"{stats['gain']:.1f}%")
    c3.metric("Poids final", f"{stats['compressed_size']/1024:.1f} Ko")
    c4.metric("Qualité visuelle (SSIM)", f"{stats['ssim']:.2f}%")

    st.markdown("### 💾 Télécharger")
    st.download_button(
        label="⬇️ Télécharger l’image compressée",
        data=st.session_state.compressed_data,
        file_name=f"compressed_image.{st.session_state.format_used.lower()}",
        mime=f"image/{st.session_state.format_used.lower()}"
    )
