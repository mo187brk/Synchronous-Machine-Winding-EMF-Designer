import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import io

# Page Configuration for a high-end dashboard feel
st.set_page_config(
    page_title="Stator Winding & EMF Designer",
    page_icon="⚡",
    layout="wide"
)

# --- Advanced Theme-Adaptive CSS W/ Brand Identity ---
st.markdown("""
<style>
    .brand-title {
        text-align: center;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        font-weight: 800;
        margin-bottom: 2px;
    }
    .brand-subtitle {
        text-align: center;
        font-size: 1.1rem;
        margin-bottom: 15px;
        font-weight: 500;
    }
    .developer-badge {
        text-align: center;
        font-size: 1rem;
        font-weight: bold;
        color: #0284c7; /* Engineering Blue */
        margin-bottom: 15px;
    }
    .metric-card {
        border: 1px solid rgba(148, 163, 184, 0.3);
        padding: 15px;
        border-radius: 10px;
        background-color: rgba(148, 163, 184, 0.05);
    }
    .engineering-insight-box {
        background-color: rgba(2, 132, 199, 0.1);
        border-left: 6px solid #0284c7;
        padding: 20px;
        border-radius: 8px;
        margin-top: 20px;
    }
    .insight-title {
        color: #0284c7;
        font-size: 1.1rem;
        font-weight: bold;
        margin-bottom: 8px;
    }
    .schematic-note {
        font-size: 0.85rem;
        color: #64748b;
        font-style: italic;
        margin-top: 5px;
        text-align: center;
    }
    .legend-chip {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 6px;
        color: white;
        font-size: 0.8rem;
        font-weight: bold;
        margin-right: 6px;
        margin-left: 6px;
    }
    .disclaimer-note {
        font-size: 0.82rem;
        color: #64748b;
        background-color: rgba(148, 163, 184, 0.08);
        border-radius: 6px;
        padding: 10px 14px;
        margin-top: 8px;
    }
</style>
""", unsafe_allow_html=True)

# --- Language Selector (must come first — everything below depends on it) ---
lang_spacer, lang_box = st.columns([6, 1])
with lang_box:
    lang_choice = st.radio("🌐", ["EN", "AR"], horizontal=True, label_visibility="collapsed", key="lang_choice")
lang = "ar" if lang_choice == "AR" else "en"

def L(en_text, ar_text):
    """Return the string matching the currently selected UI language."""
    return ar_text if lang == "ar" else en_text

# Light RTL styling for the custom (non-native) blocks only, so native
# Streamlit widgets (sliders, inputs, columns) keep a stable layout.
if lang == "ar":
    st.markdown("""
    <style>
        .brand-title, .brand-subtitle, .developer-badge,
        .insight-title, .engineering-insight-box p,
        .schematic-note, .disclaimer-note, .metric-card p, .metric-card h2 {
            direction: rtl;
            text-align: right;
            font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
        }
    </style>
    """, unsafe_allow_html=True)

# --- Brand Identity Header ---
st.markdown(f'<h1 class="brand-title">⚡ {L("Synchronous Machine Winding & EMF Designer", "أداة تصميم لفات وجهد الآلة المتزامنة")}</h1>', unsafe_allow_html=True)
st.markdown(f'<p class="brand-subtitle">{L("A Unified Engineering Dashboard for Winding Synthesis, Rotor Analysis & Harmonics Mitigation", "لوحة تحكم هندسية متكاملة لتصميم اللفات، تحليل العضو الدوار، وتقليل التوافقيات")}</p>', unsafe_allow_html=True)
st.markdown(f'<div class="developer-badge">👨‍💻 {L("Developed by", "تطوير")}: Eng. Mohamed AboBaraka</div>', unsafe_allow_html=True)
st.write("---")

# --- Section 1: Input Controls Grid (Replaces Sidebar) ---
st.header(L("📝 1. Stator Core & Winding Design Parameters", "📝 1. معايير تصميم قلب العضو الثابت واللفات"))

col_inp1, col_inp2, col_inp3 = st.columns(3)

with col_inp1:
    slots = st.number_input(L("Number of Slots (S)", "عدد السلوتات (S)"), min_value=6, max_value=144, value=36, step=2)
    poles = st.number_input(L("Number of Poles (P)", "عدد الأقطاب (P)"), min_value=2, max_value=24, value=4, step=2)

with col_inp2:
    freq = st.number_input(L("Rated Frequency (f) [Hz]", "التردد الاسمي (f) [هرتز]"), min_value=10, max_value=400, value=50, step=10)
    flux = st.number_input(L("Flux per Pole (Φ) [Wb]", "الفيض لكل قطب (Φ) [ويبر]"), min_value=0.001, max_value=5.0, value=0.025, format="%.4f")

with col_inp3:
    turns_phase = st.number_input(L("Turns per Phase (Nph)", "عدد اللفات لكل فاز (Nph)"), min_value=1, max_value=5000, value=120)

    # Dynamic Coil Span Calculation & Automatic Real-time Rerendering
    pole_pitch_slots = slots / poles
    max_span = int(np.ceil(pole_pitch_slots))
    default_value = int(np.floor(pole_pitch_slots))
    if default_value < 1:
        default_value = 1

    # 'key' dynamically forces the slider to safely recreate itself when P or S changes
    coil_span = st.slider(
        L("Actual Coil Span [Slots]", "فتحة الملف الفعلية [سلوت]"),
        min_value=1,
        max_value=max_span if max_span > 1 else 2,
        value=default_value,
        key=f"span_slider_{slots}_{poles}"
    )

# Theoretical Pole Pitch Indicator
st.markdown(f"**{L('Theoretical Pole Pitch', 'خطوة القطب النظرية')}:** {pole_pitch_slots:.2f} {L('slots', 'سلوت')}")
st.write("---")

# --- Core Engineering Calculations ---
m = 3  # Three-phase machine
alpha_deg = (poles * 180) / slots
alpha_rad = np.radians(alpha_deg)
q = slots / (poles * m)

gamma_deg = (pole_pitch_slots - coil_span) * alpha_deg
gamma_rad = np.radians(gamma_deg)

def calculate_factors(n):
    denom = q * np.sin(n * alpha_rad / 2)
    if abs(denom) < 1e-5:
        kd = 1.0
    else:
        kd = np.sin(n * q * alpha_rad / 2) / denom

    kp = np.cos(n * gamma_rad / 2)
    kw = kp * kd
    return kp, kd, kw

kp_1, kd_1, kw_1 = calculate_factors(1)
E_ph = 4.44 * freq * flux * turns_phase * kw_1

# --- Section 2: Rotor Type & Dynamic Structural Analysis ---
st.header(L("⚙️ 2. Rotor Selection & Dynamic Structural Analysis", "⚙️ 2. اختيار العضو الدوار والتحليل الإنشائي الديناميكي"))

col_rotor_sel, col_rotor_visual = st.columns([2, 3])

ROTOR_CYLINDRICAL = L("Cylindrical Rotor (Non-Salient)", "عضو دوار أسطواني (غير بارز الأقطاب)")
ROTOR_SALIENT = L("Salient Pole Rotor", "عضو دوار بارز الأقطاب")

with col_rotor_sel:
    rotor_type = st.radio(
        L("Select Rotor Construction Type:", "اختر نوع تركيب العضو الدوار:"),
        [ROTOR_CYLINDRICAL, ROTOR_SALIENT],
        horizontal=True
    )

    st.write("")
    if rotor_type == ROTOR_CYLINDRICAL:
        st.markdown(L(f"""
        ### **Cylindrical (Round) Rotor Features:**
        * **Current Configuration:** {poles} Poles Distributed Winding.
        * **Air Gap:** Uniform air gap around the entire periphery.
        * **Mechanical Strength:** Very high. Ideal for high-speed turbo-alternators (1500 - 3000 RPM).
        * **Reactance:** Uniform d-axis and q-axis reluctance ($X_d \\approx X_q$).
        """, f"""
        ### **خصائص العضو الدوار الأسطواني (الأملس):**
        * **الإعداد الحالي:** لفة موزعة بعدد {poles} قطب.
        * **الفجوة الهوائية:** منتظمة على كامل المحيط.
        * **المتانة الميكانيكية:** عالية جداً. مثالية للمولدات التوربينية عالية السرعة (1500 - 3000 دورة/دقيقة).
        * **الممانعة:** ممانعة موحدة للمحورين d و q ($X_d \\approx X_q$).
        """))
    else:
        st.markdown(L(f"""
        ### **Salient (Projecting) Pole Rotor Features:**
        * **Current Configuration:** {poles} Projected Salient Poles.
        * **Air Gap:** Highly non-uniform (narrowest at pole center, widest between poles).
        * **Mechanical Strength:** Lower structure. Best for low-speed hydro-generators (100 - 1500 RPM).
        * **Reactance:** Reluctance variation applies dual-axis theory ($X_d > X_q$).
        """, f"""
        ### **خصائص العضو الدوار البارز الأقطاب:**
        * **الإعداد الحالي:** {poles} قطب بارز.
        * **الفجوة الهوائية:** غير منتظمة بشدة (أضيق ما تكون عند مركز القطب، وأوسع بين الأقطاب).
        * **المتانة الميكانيكية:** أقل. الأنسب للمولدات المائية بطيئة السرعة (100 - 1500 دورة/دقيقة).
        * **الممانعة:** يطبق نظرية المحورين نتيجة تغير الممانعة المغناطيسية ($X_d > X_q$).
        """))

with col_rotor_visual:
    svg_poles = int(poles)

    # Base layout components
    svg_elements = [
        '<svg viewBox="0 0 200 200" width="100%" height="220" style="background-color: transparent; border-radius: 8px; border: 1px dashed rgba(148,163,184,0.5);">',
        '',
        '<circle cx="100" cy="100" r="85" fill="none" stroke="#475569" stroke-width="4" />',
        '<circle cx="100" cy="100" r="72" fill="none" stroke="rgba(148, 163, 184, 0.4)" stroke-width="1" stroke-dasharray="2,2" />'
    ]

    if rotor_type == ROTOR_CYLINDRICAL:
        # Draw Smooth Round Rotor Core
        svg_elements.append('<circle cx="100" cy="100" r="65" fill="rgba(148, 163, 184, 0.15)" stroke="#1e293b" stroke-width="3" />')
        total_rotor_slots = max(8, svg_poles * 4)
        for i in range(total_rotor_slots):
            angle = (360 / total_rotor_slots) * i
            svg_elements.append(f'<circle cx="100" cy="100" r="56" fill="none" stroke="#ea580c" stroke-width="3" stroke-dasharray="3, 12" transform="rotate({angle}, 100, 100)" />')
        gap_label = L("UNIFORM AIR GAP", "فجوة هوائية منتظمة")
        svg_elements.append(f'<text x="100" y="155" font-family="sans-serif" font-size="9" font-weight="bold" fill="#0284c7" text-anchor="middle">{gap_label}</text>')
    else:
        # Fully polar-coordinate pole geometry: every pole's angular width is a
        # FRACTION of the angular spacing between poles, so it automatically
        # shrinks as pole count grows -> never overlaps, for any pole count 2-24.
        def polar_to_cart(cx, cy, r, angle_deg):
            rad = np.radians(angle_deg)
            x = cx + r * np.sin(rad)
            y = cy - r * np.cos(rad)
            return x, y

        half_sector = 180.0 / svg_poles
        top_half_angle = half_sector * 0.55
        neck_half_angle = half_sector * 0.22

        r_top = 72
        r_shoulder = 60
        r_base = 42
        r_core = 25

        for i in range(svg_poles):
            angle_center = (360.0 / svg_poles) * i

            p1 = polar_to_cart(100, 100, r_top, angle_center - top_half_angle)
            p2 = polar_to_cart(100, 100, r_top, angle_center + top_half_angle)
            p3 = polar_to_cart(100, 100, r_shoulder, angle_center + neck_half_angle)
            p4 = polar_to_cart(100, 100, r_base, angle_center + neck_half_angle)
            p5 = polar_to_cart(100, 100, r_base, angle_center - neck_half_angle)
            p6 = polar_to_cart(100, 100, r_shoulder, angle_center - neck_half_angle)

            path_d = (
                f"M {p1[0]:.2f},{p1[1]:.2f} "
                f"L {p2[0]:.2f},{p2[1]:.2f} "
                f"L {p3[0]:.2f},{p3[1]:.2f} "
                f"L {p4[0]:.2f},{p4[1]:.2f} "
                f"L {p5[0]:.2f},{p5[1]:.2f} "
                f"L {p6[0]:.2f},{p6[1]:.2f} Z"
            )

            line_start = polar_to_cart(100, 100, r_core, angle_center)
            line_end = polar_to_cart(100, 100, r_top, angle_center)

            svg_elements.append(f'<path d="{path_d}" fill="rgba(148, 163, 184, 0.25)" stroke="#1e293b" stroke-width="1" />')
            svg_elements.append(
                f'<line x1="{line_start[0]:.2f}" y1="{line_start[1]:.2f}" '
                f'x2="{line_end[0]:.2f}" y2="{line_end[1]:.2f}" '
                f'stroke="#ea580c" stroke-width="1" stroke-dasharray="3,3" />'
            )

        svg_elements.append(f'<circle cx="100" cy="100" r="{r_core}" fill="rgba(148, 163, 184, 0.4)" stroke="#1e293b" stroke-width="1" />')
        gap_label = L("NON-UNIFORM AIR GAP", "فجوة هوائية غير منتظمة")
        svg_elements.append(f'<text x="100" y="155" font-family="sans-serif" font-size="9" font-weight="bold" fill="#ef4444" text-anchor="middle">{gap_label}</text>')

    svg_elements.append('<circle cx="100" cy="100" r="12" fill="#94a3b8" stroke="#1e293b" stroke-width="1.5" />')
    svg_elements.append('</svg>')

    st.markdown("\n".join(svg_elements), unsafe_allow_html=True)
    st.markdown(f'<div class="schematic-note">* {L("Note: The rotor cross-section above is a conceptual schematic diagram for structural visualization.", "ملحوظة: المقطع العرضي للعضو الدوار أعلاه هو رسم تخطيطي مفاهيمي للتوضيح الإنشائي فقط.")}</div>', unsafe_allow_html=True)

st.write("---")

# --- Section 3: Performance Metrics (KPI Board) ---
st.header(L("📊 3. Fundamental Voltage Waveform Analysis (n = 1)", "📊 3. تحليل موجة الجهد الأساسية (n = 1)"))

m_col1, m_col2, m_col3, m_col4 = st.columns(4)

with m_col1:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("INDUCED PHASE VOLTAGE (E_ph)", "الجهد الحثي لكل فاز (E_ph)")}</p><h2 style="margin:5px 0 0 0;">{E_ph:.2f} V</h2></div>', unsafe_allow_html=True)
with m_col2:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("WINDING FACTOR (Kw)", "عامل اللف (Kw)")}</p><h2 style="margin:5px 0 0 0; color:#0284c7;">{kw_1:.4f}</h2></div>', unsafe_allow_html=True)
with m_col3:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("PITCH FACTOR (Kp)", "عامل القطع (Kp)")}</p><h2 style="margin:5px 0 0 0; color:#2563eb;">{kp_1:.4f}</h2></div>', unsafe_allow_html=True)
with m_col4:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("DISTRIBUTION FACTOR (Kd)", "عامل التوزيع (Kd)")}</p><h2 style="margin:5px 0 0 0; color:#7c3aed;">{kd_1:.4f}</h2></div>', unsafe_allow_html=True)

st.write("")

# --- Section 4: Data Visualization & Table ---
st.header(L("📈 4. Harmonic Synthesis & Spectrum Analysis", "📈 4. تركيب التوافقيات وتحليل الطيف"))

col_table, col_chart = st.columns([2, 3])

harmonics_list = [1, 3, 5, 7, 11, 13]
data_harmonics = []

for h in harmonics_list:
    kp_h, kd_h, kw_h = calculate_factors(h)
    E_relative = abs((kw_h / kw_1) * (1.0 / h) * 100) if kw_1 != 0 else 0
    order_label = L("Fundamental (1st)", "الأساسية (الأولى)") if h == 1 else L(f"{h}th Harmonic", f"التوافقية {h}")
    data_harmonics.append({
        L("Harmonic Order", "رتبة التوافقية"): order_label,
        L("Pitch Factor (Kp)", "عامل القطع (Kp)"): round(kp_h, 4),
        L("Distribution Factor (Kd)", "عامل التوزيع (Kd)"): round(kd_h, 4),
        L("Winding Factor (Kw)", "عامل اللف (Kw)"): round(kw_h, 4),
        L("Voltage Amplitude (%)", "سعة الجهد (%)"): round(E_relative, 2),
        "_h": h  # internal, not shown
    })

df_harmonics = pd.DataFrame(data_harmonics)
df_display = df_harmonics.drop(columns=["_h"])

with col_table:
    st.subheader(L("Harmonics Table", "جدول التوافقيات"))
    st.dataframe(df_display, use_container_width=True, hide_index=True)

    st.subheader(L("📥 Export Configuration", "📥 تصدير الإعدادات"))
    csv_buffer = io.StringIO()
    csv_buffer.write(f"--- {L('STATOR WINDING DESIGN REPORT', 'تقرير تصميم لفة العضو الثابت')} ---\n")
    csv_buffer.write(f"{L('Designer', 'المصمم')}: Eng. Mohamed AboBaraka\n")
    csv_buffer.write(f"{L('Rotor Construction', 'نوع العضو الدوار')}: {rotor_type}\n")
    csv_buffer.write(f"{L('Slots', 'السلوتات')}: {slots}, {L('Poles', 'الأقطاب')}: {poles}, {L('Frequency', 'التردد')}: {freq} Hz\n")
    csv_buffer.write(f"{L('Flux per Pole', 'الفيض لكل قطب')}: {flux} Wb, {L('Turns per Phase', 'اللفات لكل فاز')}: {turns_phase}\n")
    csv_buffer.write(f"{L('Coil Span', 'فتحة الملف')}: {coil_span} {L('slots', 'سلوت')}, {L('Pole Pitch', 'خطوة القطب')}: {pole_pitch_slots:.2f} {L('slots', 'سلوت')}\n")
    csv_buffer.write(f"{L('Generated Phase Voltage (E_ph)', 'الجهد الناتج لكل فاز (E_ph)')}: {E_ph:.2f} V\n\n")
    df_display.to_csv(csv_buffer, index=False)

    csv_text = csv_buffer.getvalue()
    csv_bytes = ("\ufeff" + csv_text).encode("utf-8") if lang == "ar" else csv_text.encode("utf-8")

    st.download_button(
        label=L("Download Design Report (CSV)", "تحميل تقرير التصميم (CSV)"),
        data=csv_bytes,
        file_name="stator_winding_design_report.csv",
        mime="text/csv",
        use_container_width=True
    )

with col_chart:
    st.subheader(L("Waveform Synthesis Visualizer", "أداة تصور تركيب الموجة"))

    theta = np.linspace(0, 2 * np.pi, 1000)

    kp_5, kd_5, kw_5 = calculate_factors(5)
    kp_7, kd_7, kw_7 = calculate_factors(7)

    wave_fundamental = np.sin(theta)
    wave_5th = (kw_5 / kw_1) * (1/5) * np.sin(5 * theta) if kw_1 != 0 else 0
    wave_7th = (kw_7 / kw_1) * (1/7) * np.sin(7 * theta) if kw_1 != 0 else 0
    wave_resultant = wave_fundamental + wave_5th + wave_7th

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=theta, y=wave_fundamental, name=L("Fundamental", "الأساسية"), line=dict(dash='dash', color='#2563eb')))
    if not isinstance(wave_5th, int):
        fig.add_trace(go.Scatter(x=theta, y=wave_5th, name=L("5th Harmonic", "التوافقية 5"), line=dict(dash='dot', color='#f97316')))
    if not isinstance(wave_7th, int):
        fig.add_trace(go.Scatter(x=theta, y=wave_7th, name=L("7th Harmonic", "التوافقية 7"), line=dict(dash='dot', color='#ef4444')))

    fig.add_trace(go.Scatter(x=theta, y=wave_resultant, name=L("Resultant Voltage", "الجهد المحصل"), line=dict(width=3, color='#16a34a')))

    fig.update_layout(
        xaxis_title=L("Electrical Angle [Radians]", "الزاوية الكهربائية [راديان]"),
        yaxis_title=L("Relative Amplitude", "السعة النسبية"),
        hovermode="x unified",
        margin=dict(l=20, r=20, t=10, b=20),
        height=320,
        template="plotly_white"
    )
    st.plotly_chart(fig, use_container_width=True)

st.write("---")

# --- Section 5: Stator Winding Layout Chart (NEW) ---
st.header(L("🧵 5. Stator Winding Layout Chart", "🧵 5. مخطط توزيع لفات العضو الثابت"))
st.markdown(L(
    "Interactive slot-by-slot allocation of the three phases (A, B, C), built from the standard 60° phase-belt "
    "method and your actual chorded coil span (double-layer winding assumption).",
    "توزيع تفاعلي للفازات الثلاثة (A، B، C) على السلوتات، مبني على طريقة الـ 60 درجة كهربائية لكل منطقة فاز، "
    "وفتحة الملف الفعلية (المُقصّرة) اللي اخترتها (بافتراض لفة ثنائية الطبقة)."
))

def flip_polarity(phase_tag):
    letter, sign = phase_tag[0], phase_tag[1]
    return letter + ("-" if sign == "+" else "+")

zone_sequence = ["A+", "C-", "B+", "A-", "C+", "B-"]
top_layer = []
for slot_idx in range(int(slots)):
    ang = (slot_idx * alpha_deg) % 360
    zone = int(ang // 60) % 6
    top_layer.append(zone_sequence[zone])

bottom_layer = []
for slot_idx in range(int(slots)):
    src = (slot_idx - int(coil_span)) % int(slots)
    bottom_layer.append(flip_polarity(top_layer[src]))

phase_colors = {"A": "#2563eb", "B": "#f59e0b", "C": "#16a34a"}
slot_numbers = list(range(1, int(slots) + 1))

top_colors = [phase_colors[p[0]] for p in top_layer]
top_symbols = ["triangle-up" if p[1] == "+" else "triangle-down" for p in top_layer]
bottom_colors = [phase_colors[p[0]] for p in bottom_layer]
bottom_symbols = ["triangle-up" if p[1] == "+" else "triangle-down" for p in bottom_layer]

fig_wind = go.Figure()
fig_wind.add_trace(go.Scatter(
    x=slot_numbers, y=[1] * int(slots), mode="markers+text",
    marker=dict(size=20, color=top_colors, symbol=top_symbols, line=dict(width=1, color="#1e293b")),
    text=top_layer, textposition="middle center", textfont=dict(size=8, color="white"),
    name=L("Top Layer", "الطبقة العلوية"),
    hovertemplate=L("Slot %{x} — Top: %{text}<extra></extra>", "سلوت %{x} — علوي: %{text}<extra></extra>")
))
fig_wind.add_trace(go.Scatter(
    x=slot_numbers, y=[0] * int(slots), mode="markers+text",
    marker=dict(size=20, color=bottom_colors, symbol=bottom_symbols, line=dict(width=1, color="#1e293b")),
    text=bottom_layer, textposition="middle center", textfont=dict(size=8, color="white"),
    name=L("Bottom Layer", "الطبقة السفلية"),
    hovertemplate=L("Slot %{x} — Bottom: %{text}<extra></extra>", "سلوت %{x} — سفلي: %{text}<extra></extra>")
))

fig_wind.update_layout(
    yaxis=dict(tickvals=[0, 1], ticktext=[L("Bottom", "سفلي"), L("Top", "علوي")], range=[-0.6, 1.6]),
    xaxis=dict(title=L("Slot Number", "رقم السلوت"), tickmode="linear", dtick=1 if slots <= 48 else 2),
    height=300,
    margin=dict(l=20, r=20, t=20, b=40),
    template="plotly_white",
    showlegend=False
)
st.plotly_chart(fig_wind, use_container_width=True)

st.markdown(
    f'<div style="text-align:center;">'
    f'<span class="legend-chip" style="background-color:#2563eb;">A</span>'
    f'<span class="legend-chip" style="background-color:#f59e0b;">B</span>'
    f'<span class="legend-chip" style="background-color:#16a34a;">C</span>'
    f'&nbsp;&nbsp;▲ {L("current into slot (+)", "تيار داخل السلوت (+)")} &nbsp;&nbsp; ▼ {L("current out of slot (−)", "تيار خارج السلوت (−)")}'
    f'</div>',
    unsafe_allow_html=True
)
st.markdown(f'<div class="disclaimer-note">{L("Assumption: symmetric double-layer, integral/fractional-slot approximation using the standard 60° phase-belt rule. For a single-layer winding, only the top-layer row applies.", "افتراض: لفة ثنائية الطبقة متماثلة، بتقريب قاعدة الـ 60 درجة الكهربائية القياسية. في حالة اللفة أحادية الطبقة، يُعتمد صف الطبقة العلوية فقط.")}</div>', unsafe_allow_html=True)

st.write("---")

# --- Section 6: Reactance Estimation (Xd & Xq) (NEW) ---
st.header(L("🧲 6. Reactance Estimation (Xd & Xq)", "🧲 6. تقدير الممانعات المحورية (Xd و Xq)"))
st.markdown(L(
    "Approximate magnetizing (armature-reaction) reactance for the direct (d) and quadrature (q) axes, "
    "based on classical air-gap MMF/permeance theory. This is an educational estimate — it ignores saturation, "
    "detailed slotting harmonics, and end-winding effects. Use FEM software for a validated design.",
    "تقدير تقريبي للممانعة المغناطيسية (رد فعل المسرى) للمحورين المباشر (d) والعمودي (q)، بناءً على النظرية "
    "الكلاسيكية للقوة الدافعة المغناطيسية والفجوة الهوائية. هذا تقدير تعليمي — لا يأخذ في الاعتبار التشبع "
    "المغناطيسي أو تفاصيل توافقيات السلوتات أو تأثيرات نهايات اللفة. استخدم برامج FEM لتصميم دقيق ومعتمد."
))

col_r1, col_r2, col_r3 = st.columns(3)

with col_r1:
    bore_diameter_mm = st.number_input(L("Stator Bore Diameter D [mm]", "قطر ثقب العضو الثابت D [مم]"), min_value=10.0, value=200.0, step=10.0)
    stack_length_mm = st.number_input(L("Active Stack Length L [mm]", "الطول الفعال للحزمة L [مم]"), min_value=10.0, value=150.0, step=10.0)

with col_r2:
    g_d_mm = st.number_input(L("Min. Air Gap, d-axis g_d [mm]", "الفجوة الهوائية الدنيا، محور d [مم]"), min_value=0.1, value=1.0, step=0.1, format="%.2f")
    if rotor_type == ROTOR_SALIENT:
        gap_ratio = st.number_input(L("q-axis / d-axis Gap Ratio (g_q / g_d)", "نسبة فجوة المحور q إلى المحور d"), min_value=1.0, max_value=6.0, value=2.5, step=0.1)
        g_q_mm = g_d_mm * gap_ratio
    else:
        g_q_mm = g_d_mm
        st.markdown(f"{L('q-axis gap (uniform gap) = d-axis gap', 'فجوة المحور q (فجوة منتظمة) = فجوة المحور d')}: **{g_q_mm:.2f} mm**")

with col_r3:
    kc = st.number_input(L("Carter's Coefficient (Kc)", "معامل كارتر (Kc)"), min_value=1.0, max_value=2.0, value=1.15, step=0.01)
    Xl_input = st.number_input(L("Leakage Reactance Xl [Ω] (optional, added to totals)", "ممانعة التسرب Xl [أوم] (اختياري، تُضاف للإجمالي)"), min_value=0.0, value=0.0, step=0.1)

mu0 = 4 * np.pi * 1e-7
D_m = bore_diameter_mm / 1000.0
Lstk_m = stack_length_mm / 1000.0
g_d_eff = kc * (g_d_mm / 1000.0)
g_q_eff = kc * (g_q_mm / 1000.0)
p_pairs = poles / 2.0
tau_m = np.pi * D_m / poles

Xad = (4 * m * mu0 * freq * ((turns_phase * kw_1) ** 2) * tau_m * Lstk_m) / (np.pi * p_pairs * g_d_eff) if g_d_eff > 0 else 0.0
Xaq = (4 * m * mu0 * freq * ((turns_phase * kw_1) ** 2) * tau_m * Lstk_m) / (np.pi * p_pairs * g_q_eff) if g_q_eff > 0 else 0.0

Xd_total = Xad + Xl_input
Xq_total = Xaq + Xl_input
saliency_ratio = (Xd_total / Xq_total) if Xq_total != 0 else 0.0

x_col1, x_col2, x_col3, x_col4 = st.columns(4)
with x_col1:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("D-AXIS MAGNETIZING X_ad", "ممانعة تمغنط المحور d (X_ad)")}</p><h2 style="margin:5px 0 0 0; color:#2563eb;">{Xad:.3f} Ω</h2></div>', unsafe_allow_html=True)
with x_col2:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("Q-AXIS MAGNETIZING X_aq", "ممانعة تمغنط المحور q (X_aq)")}</p><h2 style="margin:5px 0 0 0; color:#7c3aed;">{Xaq:.3f} Ω</h2></div>', unsafe_allow_html=True)
with x_col3:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("TOTAL Xd (+ Xl)", "الإجمالي Xd (+ Xl)")}</p><h2 style="margin:5px 0 0 0; color:#0284c7;">{Xd_total:.3f} Ω</h2></div>', unsafe_allow_html=True)
with x_col4:
    st.markdown(f'<div class="metric-card"><p style="margin:0; color:#64748b; font-size:0.85rem; font-weight:bold;">{L("TOTAL Xq (+ Xl)", "الإجمالي Xq (+ Xl)")}</p><h2 style="margin:5px 0 0 0; color:#ea580c;">{Xq_total:.3f} Ω</h2></div>', unsafe_allow_html=True)

st.markdown(f"**{L('Saliency Ratio', 'نسبة البروز')} (Xd / Xq):** {saliency_ratio:.2f}" + (
    f" — {L('cylindrical rotor, uniform gap as expected (~1.0)', 'عضو دوار أسطواني، فجوة منتظمة كما هو متوقع (~1.0)')}" if rotor_type == ROTOR_CYLINDRICAL
    else f" — {L('salient-pole rotor: Xd > Xq due to the wider quadrature-axis gap', 'عضو دوار بارز الأقطاب: Xd أكبر من Xq بسبب اتساع فجوة المحور q')}"
))

st.write("---")

# --- Genuinely Dynamic Engineering Insight Box ---
current_pitch_percentage = (coil_span / pole_pitch_slots) * 100 if pole_pitch_slots != 0 else 0

dominant_harmonic = None
dominant_amplitude = 0.0
for row in data_harmonics:
    h_value = row["_h"]
    if h_value == 1 or h_value % 3 == 0:
        continue
    amp = abs(row[L("Voltage Amplitude (%)", "سعة الجهد (%)")])
    if amp > dominant_amplitude:
        dominant_amplitude = amp
        dominant_harmonic = h_value

if dominant_harmonic and dominant_amplitude > 0.5:
    gamma_opt_deg = 180.0 / dominant_harmonic
    optimal_coil_span = pole_pitch_slots - (gamma_opt_deg / alpha_deg)
    optimal_coil_span_rounded = int(round(optimal_coil_span))
    optimal_coil_span_rounded = max(1, min(optimal_coil_span_rounded, int(np.ceil(pole_pitch_slots))))
    optimal_pitch_percentage = (optimal_coil_span / pole_pitch_slots) * 100 if pole_pitch_slots != 0 else 0

    insight_body = L(f"""
        Your current design uses a coil span of <strong>{coil_span} slots</strong> out of a pole pitch of <strong>{pole_pitch_slots:.2f} slots</strong>,
        which represents a chording pitch of <strong>{current_pitch_percentage:.1f}%</strong>.
        For this specific slot/pole combination, star connections automatically cancel the <strong>3rd harmonic</strong> (and other triplens)
        in the line-to-line voltage. Among the remaining harmonics, the <strong>{dominant_harmonic}th harmonic</strong> is currently the
        most significant, contributing about <strong>{dominant_amplitude:.2f}%</strong> relative amplitude.
        To suppress it, shift the coil span toward <strong>{optimal_coil_span_rounded} slots (~{optimal_pitch_percentage:.1f}% pitch)</strong>.
        This drives the {dominant_harmonic}th harmonic's winding factor toward zero, producing a smoother, more sinusoidal voltage waveform
        (illustrated in green above) — at the cost of a small reduction in fundamental output voltage.
    """, f"""
        يستخدم تصميمك الحالي فتحة ملف مقدارها <strong>{coil_span} سلوت</strong> من إجمالي خطوة قطب قدرها <strong>{pole_pitch_slots:.2f} سلوت</strong>،
        وهو ما يمثل نسبة تقصير قدرها <strong>{current_pitch_percentage:.1f}%</strong>.
        بالنسبة لتوليفة السلوتات/الأقطاب هذه، فإن التوصيل النجمي يُلغي تلقائياً <strong>التوافقية الثالثة</strong> (ومضاعفاتها)
        في الجهد بين الخطوط. ومن بين التوافقيات المتبقية، تُعد <strong>التوافقية {dominant_harmonic}</strong> الأكثر تأثيراً حالياً،
        حيث تساهم بنحو <strong>{dominant_amplitude:.2f}%</strong> من السعة النسبية.
        لتقليل تأثيرها، غيّر فتحة الملف إلى <strong>{optimal_coil_span_rounded} سلوت (~{optimal_pitch_percentage:.1f}% تقصير)</strong>.
        هذا يجعل عامل اللف الخاص بالتوافقية {dominant_harmonic} يقترب من الصفر، مما ينتج موجة جهد أكثر نعومة وأقرب للجيبية
        (موضحة باللون الأخضر أعلاه) — مقابل انخفاض بسيط في الجهد الأساسي الناتج.
    """)
else:
    insight_body = L(f"""
        Your current design uses a coil span of <strong>{coil_span} slots</strong> out of a pole pitch of <strong>{pole_pitch_slots:.2f} slots</strong>,
        which represents a chording pitch of <strong>{current_pitch_percentage:.1f}%</strong>.
        For this configuration, all tracked harmonics (5th, 7th, 11th, 13th) are already at negligible amplitude relative to the fundamental —
        no further chording adjustment is needed for harmonic suppression.
    """, f"""
        يستخدم تصميمك الحالي فتحة ملف مقدارها <strong>{coil_span} سلوت</strong> من إجمالي خطوة قطب قدرها <strong>{pole_pitch_slots:.2f} سلوت</strong>،
        وهو ما يمثل نسبة تقصير قدرها <strong>{current_pitch_percentage:.1f}%</strong>.
        بالنسبة لهذا التصميم، جميع التوافقيات المتتبَّعة (5، 7، 11، 13) أصبحت بالفعل ذات سعة ضئيلة مقارنة بالأساسية —
        لا حاجة لمزيد من تعديل التقصير لتقليل التوافقيات.
    """)

st.markdown(f"""
<div class="engineering-insight-box">
    <div class="insight-title">💡 {L("Dynamic Engineering Insight & Physics Breakdown", "تحليل هندسي ديناميكي وتفصيل فيزيائي")}:</div>
    <p style="margin: 0; line-height: 1.6;">{insight_body}</p>
</div>
""", unsafe_allow_html=True)
