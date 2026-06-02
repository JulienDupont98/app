import streamlit as st
import json
import os
from datetime import datetime, date
from PIL import Image
from collections import Counter
import pandas as pd
from io import BytesIO
import base64
import plotly.express as px
from fpdf import FPDF
import tempfile

# ==================== PAGE CONFIG ====================
st.set_page_config(
    page_title="Colorant Detector Pro",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================== CUSTOM CSS (Mobile Friendly) ====================
st.markdown("""
<style>
    .main-header { font-size: 2.3rem; font-weight: 700; color: #00D4FF; }
    .sub-header { font-size: 1rem; color: #94A3B8; }
    .metric-value { font-size: 2.2rem; font-weight: 700; color: #00D4FF; }
    .status-badge { padding: 0.2rem 0.6rem; border-radius: 12px; font-size: 0.7rem; font-weight: 600; }
    .high-risk { background-color: #EF4444; color: white; }
    .compliant { background-color: #10B981; color: white; }
    
    /* Mobile Responsive */
    @media (max-width: 768px) {
        .main-header { font-size: 1.8rem; }
        .stButton>button { font-size: 0.85rem; padding: 0.4rem 0.6rem; }
        .stSelectbox, .stTextInput { font-size: 0.9rem; }
    }
</style>
""", unsafe_allow_html=True)

# ==================== DATA ====================
DATA_FILE = "colorants_data.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"products": [], "version": "3.2"}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def image_to_base64(img):
    buffered = BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

def base64_to_image(b64_str):
    return Image.open(BytesIO(base64.b64decode(b64_str)))

# ==================== COLOR DETECTION ====================
def detect_dominant_color(image):
    img = image.convert("RGB").resize((150, 150))
    pixels = list(img.getdata())
    most_common = Counter(pixels).most_common(5)
    for color, count in most_common:
        r, g, b = color
        if not (r > 240 and g > 240 and b > 240 or r < 30 and g < 30 and b < 30):
            return rgb_to_color_name(r, g, b).capitalize()
    return "Mixed"

def rgb_to_color_name(r, g, b):
    if r > 220 and g < 90 and b < 90: return "red"
    elif r < 90 and g > 200 and b < 90: return "green"
    elif r < 90 and g < 90 and b > 200: return "blue"
    elif r > 220 and g > 200 and b < 100: return "yellow"
    elif r > 230 and g > 120 and b < 60: return "orange"
    elif r > 160 and g < 90 and b > 160: return "purple"
    elif r > 200 and g > 80 and b > 140: return "pink"
    elif r > 140 and g > 90 and b < 60: return "brown"
    elif r < 70 and g < 70 and b < 70: return "black"
    elif r > 220 and g > 220 and b > 220: return "white"
    elif abs(r - g) < 30 and abs(g - b) < 30: return "gray"
    else: return "mixed"

# ==================== SESSION STATE ====================
if "data" not in st.session_state:
    st.session_state.data = load_data()
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "current_page" not in st.session_state:
    st.session_state.current_page = "Dashboard"
if "selected_product" not in st.session_state:
    st.session_state.selected_product = None
if "temp_photos" not in st.session_state:
    st.session_state.temp_photos = []
if "selected_products" not in st.session_state:
    st.session_state.selected_products = []

# ==================== LOGIN ====================
def login_page():
    st.markdown("<h1 class='main-header'>🔬 Colorant Detector Pro</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Professional Web Edition • v3.2</p>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("### Hyrje në Sistem")
        username = st.text_input("Përdoruesi", value="mokne")
        password = st.text_input("Fjalëkalimi", type="password", value="1234")
        
        if st.button("HYR NË SISTEM", use_container_width=True, type="primary"):
            if username == "mokne" and password == "1234":
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Përdorues ose fjalëkalim i gabuar!")

# ==================== SIDEBAR ====================
def sidebar():
    with st.sidebar:
        st.markdown("### 🔬 Colorant Detector Pro")
        st.caption("Web Edition • v3.2")
        st.divider()
        
        pages = {
            "📊 Dashboard": "Dashboard",
            "➕ Regjistro Produkt": "Register",
            "📋 Lista e Produkteve": "List",
            "🔍 Kërko & Filtro": "Search",
            "⚙️ Cilësimet": "Settings"
        }
        
        for label, page in pages.items():
            if st.button(label, use_container_width=True, 
                        type="primary" if st.session_state.current_page == page else "secondary"):
                st.session_state.current_page = page
                st.rerun()
        
        st.divider()
        if st.button("📤 Export Excel", use_container_width=True):
            export_to_excel()
        if st.button("📄 Export PDF me Foto", use_container_width=True):
            export_to_pdf()
        
        st.divider()
        st.caption("**Mokne** | Quality Control")
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.rerun()

# ==================== DASHBOARD WITH MORE CHARTS ====================
def dashboard_page():
    st.markdown("<h1 class='main-header'>Paneli Kryesor</h1>", unsafe_allow_html=True)
    st.markdown("<p class='sub-header'>Mirë se erdhe, Mokne 👋</p>", unsafe_allow_html=True)
    
    products = st.session_state.data["products"]
    
    # KPI
    col1, col2, col3, col4 = st.columns(4)
    total = len(products)
    recent = len([p for p in products if (datetime.now() - datetime.fromisoformat(p.get("date", "2020-01-01"))).days <= 7])
    high_risk = len([p for p in products if p.get("undeclared_suspicion") == "Po"])
    unique_cities = len(set(p.get("city", "") for p in products if p.get("city")))
    
    col1.metric("Gjithsej Produkte", total)
    col2.metric("Këtë Javë", recent)
    col3.metric("Rrezik i Lartë", high_risk, delta_color="inverse")
    col4.metric("Qytete Unike", unique_cities)
    
    st.divider()
    
    if products:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Shpërndarja e Rrezikut")
            risk_data = pd.DataFrame({
                "Status": ["I Përshtatshëm", "Rrezik i Lartë"],
                "Numri": [total - high_risk, high_risk]
            })
            fig = px.pie(risk_data, values="Numri", names="Status", 
                        color_discrete_sequence=["#10B981", "#EF4444"])
            st.plotly_chart(fig, use_container_width=True, key="risk_pie")
        
        with col2:
            st.subheader("Produktet sipas Matricës")
            matrix_counts = pd.DataFrame(products)["matrix"].value_counts().reset_index()
            matrix_counts.columns = ["Matrica", "Numri"]
            fig2 = px.bar(matrix_counts, x="Matrica", y="Numri", color="Numri",
                         color_continuous_scale="Viridis")
            st.plotly_chart(fig2, use_container_width=True, key="matrix_bar")
    
    # Quick Actions
    st.subheader("Veprime të Shpejta")
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("➕ Regjistro Produkt të Ri", use_container_width=True, type="primary"):
            st.session_state.current_page = "Register"
            st.rerun()
    with col2:
        if st.button("📋 Shiko Të Gjitha Produktet", use_container_width=True):
            st.session_state.current_page = "List"
            st.rerun()
    with col3:
        if st.button("🔍 Kërko Avancuar", use_container_width=True):
            st.session_state.current_page = "Search"
            st.rerun()
    
    # Recent Activity
    st.subheader("Aktiviteti i Fundit")
    recent_products = sorted(products, key=lambda x: x.get("date", ""), reverse=True)[:5]
    
    for p in recent_products:
        cols = st.columns([4, 3, 2, 2])
        with cols[0]:
            st.write(f"**{p.get('sample_code')}** — {p.get('commercial_name')}")
        with cols[1]:
            st.caption(f"{p.get('city')} • {p.get('date')[:10]}")
        with cols[2]:
            if p.get("undeclared_suspicion") == "Po":
                st.markdown('<span class="status-badge high-risk">⚠ HIGH RISK</span>', unsafe_allow_html=True)
            else:
                st.markdown('<span class="status-badge compliant">✓ COMPLIANT</span>', unsafe_allow_html=True)
        with cols[3]:
            if st.button("Shiko", key=f"view_{p['id']}", use_container_width=True):
                st.session_state.selected_product = p
                st.session_state.current_page = "View"
                st.rerun()

# ==================== REGISTRATION ====================
def register_page(existing_product=None):
    st.markdown("<h1 class='main-header'>Regjistro Produkt të Ri</h1>", unsafe_allow_html=True)
    
    if existing_product and "photos" in existing_product:
        st.session_state.temp_photos = existing_product.get("photos", [])
    
    with st.form("product_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Informacioni i Mostrës")
            sample_code = st.text_input("Kodi i mostrës *", value=existing_product.get("sample_code", "") if existing_product else "")
            sample_date = st.text_input("Data e marrjes (YYYY-MM-DD) *", value=existing_product.get("sample_date", "") if existing_product else "")
            city = st.selectbox("Qyteti *", ["Prishtinë", "Prizren", "Pejë", "Mitrovicë", "Gjilan", "Ferizaj"])
            sampling_point = st.selectbox("Pika e marrjes", ["Dyqan", "Market", "Supermarket", "Ferma", "Treg", "Tjetër"])
        
        with col2:
            st.subheader("Informacioni i Produktit")
            matrix = st.selectbox("Matrica", ["Ushqim", "Pije", "Kosmetikë", "Farmaci", "Tjetër"])
            commercial_name = st.text_input("Emri komercial *", value=existing_product.get("commercial_name", "") if existing_product else "")
            brand = st.text_input("Brendi", value=existing_product.get("brand", "") if existing_product else "")
            country = st.selectbox("Shteti i origjinës", ["Kosovë", "Shqipëri", "Maqedoni e Veriut", "Serbi", "Turqi"])
        
        st.subheader("Analiza e Ngjyruesve")
        col_a, col_b = st.columns([3, 2])
        
        with col_a:
            dominant_color = st.text_input("Ngjyra dominuese *", value=existing_product.get("dominant_color", "") if existing_product else "")
        with col_b:
            uploaded_files = st.file_uploader("Ngarko Foto", type=["jpg", "png", "jpeg"], accept_multiple_files=True)
            if uploaded_files and st.form_submit_button("Zbulo Ngjyrën"):
                try:
                    img = Image.open(uploaded_files[0])
                    detected = detect_dominant_color(img)
                    dominant_color = detected
                    b64 = image_to_base64(img)
                    if b64 not in st.session_state.temp_photos:
                        st.session_state.temp_photos.append(b64)
                    st.success(f"Ngjyra e zbuluar: {detected}")
                except Exception as e:
                    st.error(str(e))
        
        col1, col2 = st.columns(2)
        with col1:
            declared = st.selectbox("Deklaruar ngjyrues?", ["Po", "Jo"], 
                                   index=0 if existing_product and existing_product.get("declared_colorants") == "Po" else 1)
            suspicion = st.selectbox("Dyshimi për padeklaruar?", ["Po", "Jo"],
                                    index=0 if existing_product and existing_product.get("undeclared_suspicion") == "Po" else 1)
        with col2:
            declared_codes = st.text_input("Kodet e deklaruara", value=existing_product.get("declared_codes", "") if existing_product else "")
            suspicion_reason = st.text_input("Arsye dyshimi", value=existing_product.get("suspicion_reason", "") if existing_product else "")
        
        st.subheader("Media & Shënime")
        remarks = st.text_area("Vërejtje", value=existing_product.get("remarks", "") if existing_product else "", height=80)
        
        # Photo Management
        st.subheader("Foto të Produktit")
        if st.session_state.temp_photos:
            cols = st.columns(min(5, len(st.session_state.temp_photos)))
            for i, b64 in enumerate(st.session_state.temp_photos):
                with cols[i % 5]:
                    img = base64_to_image(b64)
                    st.image(img, width=90)
                    if st.button("❌", key=f"del_{i}"):
                        st.session_state.temp_photos.pop(i)
                        st.rerun()
        
        new_photos = st.file_uploader("Shto Foto të Reja", type=["jpg", "png", "jpeg"], accept_multiple_files=True, key="new_photos")
        if new_photos:
            for f in new_photos:
                img = Image.open(f)
                b64 = image_to_base64(img)
                if b64 not in st.session_state.temp_photos:
                    st.session_state.temp_photos.append(b64)
        
        submitted = st.form_submit_button("💾 RUaj PRODUKTIN" if not existing_product else "💾 PËRDITËSO", 
                                         use_container_width=True, type="primary")
        
        if submitted:
            if not sample_code or not sample_date or not commercial_name or not dominant_color:
                st.error("Plotëso fushat e detyrueshme (*)")
            else:
                new_product = {
                    "id": existing_product.get("id") if existing_product else datetime.now().strftime("%Y%m%d%H%M%S"),
                    "sample_code": sample_code,
                    "sample_date": sample_date,
                    "city": city,
                    "sampling_point": sampling_point,
                    "matrix": matrix,
                    "commercial_name": commercial_name,
                    "brand": brand,
                    "country": country,
                    "dominant_color": dominant_color,
                    "declared_colorants": declared,
                    "declared_codes": declared_codes,
                    "undeclared_suspicion": suspicion,
                    "suspicion_reason": suspicion_reason,
                    "remarks": remarks,
                    "photos": st.session_state.temp_photos,
                    "date": existing_product.get("date") if existing_product else datetime.now().isoformat()
                }
                
                if existing_product:
                    for i, p in enumerate(st.session_state.data["products"]):
                        if p["id"] == existing_product["id"]:
                            st.session_state.data["products"][i] = new_product
                            break
                else:
                    st.session_state.data["products"].append(new_product)
                
                save_data(st.session_state.data)
                st.session_state.temp_photos = []
                st.success("Produkti u ruajt me sukses!")
                st.session_state.current_page = "List"
                st.rerun()

# ==================== PRODUCT LIST WITH BULK ACTIONS ====================
def list_page():
    st.markdown("<h1 class='main-header'>Lista e Produkteve</h1>", unsafe_allow_html=True)
    
    products = st.session_state.data["products"]
    if not products:
        st.info("Asnjë produkt i regjistruar.")
        return
    
    # Bulk Actions
    st.subheader("Bulk Actions")
    col1, col2 = st.columns([3, 1])
    with col1:
        selected_ids = st.multiselect("Zgjidh produkte", [p["id"] for p in products], 
                                     format_func=lambda x: next((p["sample_code"] for p in products if p["id"] == x), x))
    with col2:
        if st.button("🗑 Fshi të Zgjedhurat", use_container_width=True):
            st.session_state.data["products"] = [p for p in products if p["id"] not in selected_ids]
            save_data(st.session_state.data)
            st.rerun()
        if st.button("📤 Export të Zgjedhurat", use_container_width=True):
            selected_products = [p for p in products if p["id"] in selected_ids]
            if selected_products:
                df = pd.DataFrame(selected_products)
                buffer = BytesIO()
                df.to_excel(buffer, index=False, engine='openpyxl')
                buffer.seek(0)
                st.download_button("Shkarko Excel", buffer, "selected_products.xlsx")
    
    st.divider()
    
    search = st.text_input("🔍 Kërko...", "")
    filtered = [p for p in products if search.lower() in str(p).lower()] if search else products
    
    for p in filtered:
        with st.container():
            cols = st.columns([0.8, 3.5, 2, 2, 2])
            
            with cols[0]:
                if p.get("photos"):
                    try:
                        img = base64_to_image(p["photos"][0])
                        st.image(img, width=55)
                    except:
                        st.write("📷")
                else:
                    st.write("📷")
            
            with cols[1]:
                st.write(f"**{p.get('sample_code')}** — {p.get('commercial_name')}")
                st.caption(f"{p.get('brand', '')} • {p.get('city')}")
            
            with cols[2]:
                st.write(f"🎨 {p.get('dominant_color', '-')}")
            
            with cols[3]:
                if p.get("undeclared_suspicion") == "Po":
                    st.markdown('<span class="status-badge high-risk">⚠ HIGH RISK</span>', unsafe_allow_html=True)
                else:
                    st.markdown('<span class="status-badge compliant">✓ COMPLIANT</span>', unsafe_allow_html=True)
            
            with cols[4]:
                c1, c2, c3 = st.columns(3)
                with c1:
                    if st.button("👁", key=f"v_{p['id']}", use_container_width=True):
                        st.session_state.selected_product = p
                        st.session_state.current_page = "View"
                        st.rerun()
                with c2:
                    if st.button("✏", key=f"e_{p['id']}", use_container_width=True):
                        st.session_state.selected_product = p
                        st.session_state.current_page = "Register"
                        st.rerun()
                with c3:
                    if st.button("🗑", key=f"d_{p['id']}", use_container_width=True):
                        st.session_state.data["products"] = [x for x in st.session_state.data["products"] if x["id"] != p["id"]]
                        save_data(st.session_state.data)
                        st.rerun()

# ==================== ADVANCED SEARCH ====================
def search_page():
    st.markdown("<h1 class='main-header'>Kërko & Filtro</h1>", unsafe_allow_html=True)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1: keyword = st.text_input("Fjalë kyçe")
    with col2: city = st.selectbox("Qyteti", ["Të gjitha"] + ["Prishtinë", "Prizren", "Pejë", "Mitrovicë", "Gjilan"])
    with col3: matrix = st.selectbox("Matrica", ["Të gjitha", "Ushqim", "Pije", "Kosmetikë", "Farmaci"])
    with col4: risk = st.selectbox("Rreziku", ["Të gjitha", "Po", "Jo"])
    
    date_col1, date_col2 = st.columns(2)
    with date_col1: start_date = st.date_input("Nga data", value=date(2020, 1, 1))
    with date_col2: end_date = st.date_input("Deri më", value=date.today())
    
    products = st.session_state.data["products"]
    results = products
    
    if keyword:
        results = [p for p in results if keyword.lower() in str(p).lower()]
    if city != "Të gjitha":
        results = [p for p in results if p.get("city") == city]
    if matrix != "Të gjitha":
        results = [p for p in results if p.get("matrix") == matrix]
    if risk != "Të gjitha":
        results = [p for p in results if p.get("undeclared_suspicion") == risk]
    
    results = [p for p in results if start_date <= datetime.fromisoformat(p.get("date", "2020-01-01")).date() <= end_date]
    
    st.write(f"**{len(results)}** rezultate")
    
    for p in results:
        with st.expander(f"{p.get('sample_code')} — {p.get('commercial_name')}"):
            st.json(p)

# ==================== VIEW PAGE ====================
def view_page():
    p = st.session_state.selected_product
    if not p:
        st.warning("Asnjë produkt i zgjedhur.")
        return
    
    st.markdown(f"<h1 class='main-header'>Detajet e Produktit</h1>", unsafe_allow_html=True)
    st.subheader(f"{p.get('sample_code')} — {p.get('commercial_name')}")
    
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Informacioni i Mostrës**")
        st.write(f"- Kodi: {p.get('sample_code')}")
        st.write(f"- Data: {p.get('sample_date')}")
        st.write(f"- Qyteti: {p.get('city')}")
    with col2:
        st.write("**Analiza e Ngjyruesve**")
        st.write(f"- Ngjyra: **{p.get('dominant_color')}**")
        st.write(f"- Deklaruar: {p.get('declared_colorants')}")
        st.write(f"- Dyshim: {p.get('undeclared_suspicion')}")
    
    if p.get("photos"):
        st.subheader("📸 Foto të Produktit")
        cols = st.columns(min(6, len(p["photos"])))
        for i, b64 in enumerate(p["photos"]):
            with cols[i % 6]:
                try:
                    img = base64_to_image(b64)
                    st.image(img, width=110)
                except:
                    pass
    
    st.write("**Vërejtje:**", p.get("remarks", "—"))
    
    if st.button("← Kthehu te Lista"):
        st.session_state.current_page = "List"
        st.rerun()

# ==================== SETTINGS ====================
def settings_page():
    st.markdown("<h1 class='main-header'>Cilësimet</h1>", unsafe_allow_html=True)
    st.write(f"**Version:** 3.2 Web Edition")
    st.write(f"**Total Produkte:** {len(st.session_state.data['products'])}")
    
    if st.button("💾 Krijo Backup"):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = f"backup_{timestamp}.json"
        with open(backup_file, "w", encoding="utf-8") as f:
            json.dump(st.session_state.data, f, indent=2, ensure_ascii=False)
        st.success(f"Backup u krijua: {backup_file}")

# ==================== EXPORT ====================
def export_to_excel():
    products = st.session_state.data["products"]
    if not products:
        st.warning("Asnjë produkt.")
        return
    df = pd.DataFrame(products)
    buffer = BytesIO()
    df.to_excel(buffer, index=False, engine='openpyxl')
    buffer.seek(0)
    st.download_button("📥 Shkarko Excel", buffer, "colorant_analysis.xlsx")

def export_to_pdf():
    products = st.session_state.data["products"]
    if not products:
        st.warning("Asnjë produkt.")
        return
    
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 18)
    pdf.set_text_color(0, 212, 255)
    pdf.cell(0, 12, "Colorant Detector Pro - Raport Profesional", ln=True, align="C")
    pdf.set_font("Arial", "", 10)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 8, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Total: {len(products)}", ln=True, align="C")
    pdf.ln(10)
    
    for p in products:
        pdf.set_font("Arial", "B", 11)
        pdf.set_text_color(0, 212, 255)
        pdf.cell(0, 8, f"{p.get('sample_code', '')} - {p.get('commercial_name', '')}", ln=True)
        
        pdf.set_font("Arial", "", 9)
        pdf.set_text_color(248, 250, 252)
        pdf.cell(0, 6, f"City: {p.get('city', '')} | Brand: {p.get('brand', '')} | Color: {p.get('dominant_color', '')}", ln=True)
        pdf.cell(0, 6, f"Suspicion: {p.get('undeclared_suspicion', '')} | Date: {p.get('date', '')[:10]}", ln=True)
        
        if p.get("photos"):
            try:
                img_data = base64.b64decode(p["photos"][0])
                temp_img = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
                temp_img.write(img_data)
                temp_img.close()
                pdf.image(temp_img.name, x=150, y=pdf.get_y() - 18, w=32)
                os.unlink(temp_img.name)
            except:
                pass
        
        pdf.ln(12)
    
    pdf_output = pdf.output(dest='S').encode('latin-1')
    st.download_button("📥 Shkarko PDF me Foto", pdf_output, "colorant_report.pdf", "application/pdf")

# ==================== MAIN ====================
def main():
    if not st.session_state.logged_in:
        login_page()
    else:
        sidebar()
        page = st.session_state.current_page
        
        if page == "Dashboard":
            dashboard_page()
        elif page == "Register":
            register_page(st.session_state.selected_product)
        elif page == "List":
            list_page()
        elif page == "Search":
            search_page()
        elif page == "Settings":
            settings_page()
        elif page == "View":
            view_page()

if __name__ == "__main__":
    main()