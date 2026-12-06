import streamlit as st

def arayuz_stilini_uygula():
    """Uygulamanın ortak görsel temasını uygular."""

    st.markdown(
        """
        <style>
        :root {
            --kart: rgba(15, 30, 49, 0.84);
            --kenar: rgba(125, 211, 252, 0.17);
            --ikincil: #9fb3c8;
            --mavi: #38bdf8;
            --turkuaz: #2dd4bf;
            --yesil: #34d399;
            --sari: #fbbf24;
            --kirmizi: #fb7185;
        }

        .stApp {
            background:
                radial-gradient(
                    circle at 85% 5%,
                    rgba(14, 165, 233, 0.11),
                    transparent 28rem
                ),
                radial-gradient(
                    circle at 8% 95%,
                    rgba(45, 212, 191, 0.08),
                    transparent 30rem
                ),
                linear-gradient(
                    145deg,
                    #07111f 0%,
                    #091827 50%,
                    #07111f 100%
                );
        }

        .block-container {
            max-width: 1450px;
            padding-top: 2.2rem;
            padding-bottom: 4rem;
        }

        [data-testid="stHeader"] {
            background: transparent;
        }

        [data-testid="stSidebar"] {
            background:
                linear-gradient(
                    180deg,
                    #081524 0%,
                    #0b1b2d 100%
                );
            border-right:
                1px solid rgba(125, 211, 252, 0.12);
        }

        .sidebar-marka {
            margin-bottom: 1.3rem;
            padding: 1rem;
            border:
                1px solid rgba(56, 189, 248, 0.20);
            border-radius: 16px;
            background: rgba(15, 30, 49, 0.75);
        }

        .sidebar-marka strong {
            color: #f8fbff;
            font-size: 1rem;
        }

        .sidebar-marka span {
            display: block;
            margin-top: 0.3rem;
            color: var(--ikincil);
            font-size: 0.78rem;
            line-height: 1.4;
        }

        .sidebar-ozet {
            margin-top: 1.25rem;
            padding: 0.85rem 0.9rem;
            border: 1px solid rgba(125, 211, 252, 0.13);
            border-radius: 12px;
            background: rgba(15, 30, 49, 0.48);
        }

        .sidebar-ozet-baslik {
            margin-bottom: 0.55rem;
            color: #d9efff;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }

        .sidebar-ozet-satir {
            display: flex;
            justify-content: space-between;
            gap: 0.75rem;
            padding: 0.22rem 0;
            color: var(--ikincil);
            font-size: 0.76rem;
        }

        .sidebar-ozet-satir strong {
            color: #eef8ff;
            font-size: 0.76rem;
        }

        div[role="radiogroup"] label {
            padding: 0.58rem 0.7rem;
            margin-bottom: 0.18rem;
            border-radius: 10px;
            transition: all 0.18s ease;
        }

        div[role="radiogroup"] label:hover {
            background:
                rgba(56, 189, 248, 0.08);
        }

        div[role="radiogroup"]
        label:has(input:checked) {
            background:
                linear-gradient(
                    90deg,
                    rgba(56, 189, 248, 0.18),
                    rgba(45, 212, 191, 0.08)
                );
            border:
                1px solid rgba(56, 189, 248, 0.24);
        }

        h1 {
            color: #f8fbff !important;
            letter-spacing: -0.035em;
            font-size:
                clamp(2rem, 4vw, 3.25rem) !important;
            margin-bottom: 0.4rem !important;
        }

        h2 {
            color: #eaf6ff !important;
            letter-spacing: -0.02em;
            padding-top: 0.7rem;
        }

        h3 {
            color: #d9efff !important;
        }

        .hero {
            position: relative;
            overflow: hidden;
            margin-bottom: 1.8rem;
            padding: 1.2rem 1.35rem;
            border:
                1px solid rgba(56, 189, 248, 0.18);
            border-radius: 18px;
            background:
                linear-gradient(
                    120deg,
                    rgba(14, 165, 233, 0.12),
                    rgba(45, 212, 191, 0.06)
                );
            box-shadow:
                0 20px 50px rgba(0, 0, 0, 0.16);
        }

        .hero-etiket {
            display: inline-block;
            padding: 0.28rem 0.65rem;
            border:
                1px solid rgba(45, 212, 191, 0.35);
            border-radius: 999px;
            color: #8ef3df;
            background:
                rgba(45, 212, 191, 0.08);
            font-size: 0.75rem;
            font-weight: 700;
            letter-spacing: 0.06em;
            text-transform: uppercase;
        }

        .hero p {
            max-width: 850px;
            margin: 0.75rem 0 0;
            color: var(--ikincil);
            font-size: 1rem;
            line-height: 1.6;
        }

        [data-testid="stMetric"] {
            min-height: 122px;
            padding: 1rem 1.1rem;
            border: 1px solid var(--kenar);
            border-radius: 16px;
            background:
                linear-gradient(
                    145deg,
                    rgba(17, 36, 58, 0.95),
                    rgba(10, 25, 42, 0.92)
                );
            box-shadow:
                0 12px 34px rgba(0, 0, 0, 0.18);
            transition:
                transform 0.18s ease,
                border-color 0.18s ease;
        }

        [data-testid="stMetric"]:hover {
            transform: translateY(-2px);
            border-color:
                rgba(56, 189, 248, 0.40);
        }

        [data-testid="stMetricLabel"] {
            color: var(--ikincil);
            font-size: 0.82rem;
        }

        [data-testid="stMetricValue"] {
            color: #f5fbff;
            font-weight: 750;
            letter-spacing: -0.03em;
        }

        [data-testid="stDataFrame"] {
            overflow: hidden;
            border: 1px solid var(--kenar);
            border-radius: 15px;
            background: rgba(8, 22, 37, 0.65);
            box-shadow:
                0 12px 30px rgba(0, 0, 0, 0.14);
        }

        [data-testid="stVegaLiteChart"],
        [data-testid="stArrowVegaLiteChart"] {
            padding: 0.75rem;
            border: 1px solid var(--kenar);
            border-radius: 15px;
            background: rgba(10, 25, 42, 0.70);
        }

        [data-baseweb="select"] > div {
            border-color:
                rgba(125, 211, 252, 0.22) !important;
            border-radius: 11px !important;
            background:
                rgba(13, 29, 48, 0.92) !important;
        }

        [data-testid="stAlert"] {
            border-radius: 14px;
            border-width: 1px;
        }

        .karar-grid {
            display: grid;
            grid-template-columns:
                repeat(3, minmax(0, 1fr));
            gap: 0.85rem;
            margin: 0.7rem 0 1rem;
        }

        .karar-karti {
            padding: 1rem;
            border-radius: 15px;
            background: var(--kart);
            border: 1px solid var(--kenar);
        }

        .karar-karti strong {
            display: block;
            margin-bottom: 0.35rem;
            font-size: 1rem;
        }

        .karar-karti span {
            color: var(--ikincil);
            font-size: 0.86rem;
            line-height: 1.45;
        }

        .karar-al {
            border-top: 3px solid var(--yesil);
        }

        .karar-al strong {
            color: var(--yesil);
        }

        .karar-notr {
            border-top: 3px solid var(--sari);
        }

        .karar-notr strong {
            color: var(--sari);
        }

        .karar-alma {
            border-top: 3px solid var(--kirmizi);
        }

        .karar-alma strong {
            color: var(--kirmizi);
        }

        .durum-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.9rem;
            margin: 0.7rem 0 1.2rem;
        }

        .durum-karti {
            min-height: 112px;
            padding: 1rem 1.1rem;
            border: 1px solid var(--kenar);
            border-radius: 14px;
            background: linear-gradient(145deg, rgba(17, 36, 58, 0.95), rgba(10, 25, 42, 0.92));
        }

        .durum-karti span {
            display: block;
            margin-bottom: 0.45rem;
            color: var(--ikincil);
            font-size: 0.82rem;
        }

        .durum-karti strong {
            color: #f5fbff;
            font-size: 1.65rem;
        }

        .durum-yesil { border-top: 3px solid var(--yesil); }
        .durum-sari { border-top: 3px solid var(--sari); }
        .durum-kirmizi { border-top: 3px solid var(--kirmizi); }

        button[aria-label="Show data"],
        button[aria-label="Show chart"] {
            display: none !important;
        }

        .sayfa-altligi {
            margin-top: 3rem;
            padding-top: 1rem;
            border-top:
                1px solid rgba(125, 211, 252, 0.12);
            color: #6f879d;
            text-align: center;
            font-size: 0.76rem;
        }

        #MainMenu,
        footer,
        [data-testid="stDeployButton"] {
            display: none;
        }

        @media (max-width: 760px) {
            .block-container {
                padding-top: 1.2rem;
            }

            .karar-grid {
                grid-template-columns: 1fr;
            }

            .durum-grid {
                grid-template-columns: 1fr;
            }

            [data-testid="stMetric"] {
                min-height: 105px;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

def hero_aciklamasi():
    """Ana başlığın altındaki proje açıklamasını gösterir."""

    st.html(
        """
        <div class="hero">
            <span class="hero-etiket">AKADEMİK KARAR DESTEK SİSTEMİ</span>
            <p>
                Beş dakikalık S&amp;P 500 verileriyle üretilen teknik
                sinyalleri; kural tabanlı filtreler, altı makine öğrenmesi
                modeli ve performans ağırlıklı ensemble yaklaşımıyla
                değerlendirir.
            </p>
        </div>
        """
    )


def karar_kartlarini_goster():
    """AL, NÖTR ve ALMA kararlarını kartlarla gösterir."""

    st.html(
        """
        <div class="karar-grid">
            <div class="karar-karti karar-al">
                <strong>AL</strong>
                <span>Modellerin görece güçlü bulduğu sinyal</span>
            </div>
            <div class="karar-karti karar-notr">
                <strong>NÖTR</strong>
                <span>Modellerin yeterince ayrıştıramadığı sinyal</span>
            </div>
            <div class="karar-karti karar-alma">
                <strong>ALMA</strong>
                <span>Modellerin görece zayıf bulduğu sinyal</span>
            </div>
        </div>
        """
    )


def sidebar_markasi():
    """Kenar çubuğundaki proje kimliğini gösterir."""

    with st.sidebar:
        st.html(
            """
            <div class="sidebar-marka">
                <strong>📈 S&amp;P 500 Sinyal Laboratuvarı</strong>
                <span>Model karşılaştırma ve geçmiş sinyal inceleme paneli</span>
            </div>
            """
        )


def sidebar_proje_ozeti():
    """Navigasyonun altında kısa proje kapsamını gösterir."""

    with st.sidebar:
        st.html(
            """
            <div class="sidebar-ozet">
                <div class="sidebar-ozet-baslik">Proje kapsamı</div>
                <div class="sidebar-ozet-satir"><span>Güvenilir sinyal</span><strong>105.457</strong></div>
                <div class="sidebar-ozet-satir"><span>Makine öğrenmesi modeli</span><strong>6</strong></div>
                <div class="sidebar-ozet-satir"><span>Değerlendirme dönemi</span><strong>3</strong></div>
                <div class="sidebar-ozet-satir"><span>Veri aralığı</span><strong>2023–2024</strong></div>
            </div>
            """
        )


def sayfa_altligi():
    """Sayfanın altındaki yatırım uyarısını gösterir."""

    st.html(
        """
        <div class="sayfa-altligi">Yatırım tavsiyesi değildir</div>
        """
    )
