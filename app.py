import altair as alt
import pandas as pd
import streamlit as st

from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from src.veritabani import veritabani_baglantisi_olustur
from src.arayuz_stili import (
    arayuz_stilini_uygula,
    hero_aciklamasi,
    karar_kartlarini_goster,
    sayfa_altligi,
    sidebar_markasi,
    sidebar_proje_ozeti,
)


st.set_page_config(
    page_title="S&P 500 Sinyal Filtreleme",
    page_icon="📈",
    layout="wide",
)

arayuz_stilini_uygula()


MODEL_ADLARI = {
    "LOGISTIC_REGRESSION": "Logistic Regression",
    "DECISION_TREE": "Decision Tree",
    "RANDOM_FOREST": "Random Forest",
    "KNN": "K-Nearest Neighbors",
    "NAIVE_BAYES": "Gaussian Naive Bayes",
    "YAPAY_SINIR_AGI": "Yapay Sinir Ağı",
}

DONEM_ADLARI = {
    "DOGRULAMA": "Birinci Doğrulama",
    "IKINCIL_DOGRULAMA": "İkinci Doğrulama",
    "NIHAI_TEST": "Nihai Test",
}

KARSILASTIRMA_KODU = "TUM_DONEMLER"


def sayfa_donemi_sec(anahtar):
    """Analiz sayfasında tek dönem veya karşılaştırma seçtirir."""

    secenekler = [*DONEM_ADLARI, KARSILASTIRMA_KODU]
    return st.selectbox(
        "Değerlendirme görünümü",
        options=secenekler,
        format_func=lambda kod: (
            "Üç Dönemi Karşılaştır"
            if kod == KARSILASTIRMA_KODU
            else DONEM_ADLARI[kod]
        ),
        key=f"{anahtar}_donem_secimi",
    )

YONTEM_ADLARI = {
    "FILTRESIZ": "Filtresiz",
    "KURAL_TABANLI": "Kural Tabanlı",
    "RANDOM_FOREST": "Random Forest",
    "AGIRLIKLI_ENSEMBLE": "Ağırlıklı Ensemble",
}

KARAR_ADLARI = {
    "AL": "AL – Görece Güçlü",
    "NOTR": "NÖTR – Belirsiz",
    "ALMA": "ALMA – Görece Zayıf",
}

KARAR_KISA_ADLARI = {
    "AL": "AL",
    "NOTR": "NÖTR",
    "ALMA": "ALMA",
}

AY_ADLARI = {
    1: "Ocak",
    2: "Şubat",
    3: "Mart",
    4: "Nisan",
    5: "Mayıs",
    6: "Haziran",
    7: "Temmuz",
    8: "Ağustos",
    9: "Eylül",
    10: "Ekim",
    11: "Kasım",
    12: "Aralık",
}

HAFTA_GUNLERI = {
    0: "Pazartesi",
    1: "Salı",
    2: "Çarşamba",
    3: "Perşembe",
    4: "Cuma",
    5: "Cumartesi",
    6: "Pazar",
}


@st.cache_data(ttl=300)
def sorgu_dataframe(sorgu, parametreler=None):
    """SQL sorgusunu çalıştırıp DataFrame döndürür."""

    baglanti = veritabani_baglantisi_olustur()
    imlec = baglanti.cursor()

    try:
        imlec.execute(
            sorgu,
            parametreler or (),
        )

        sutunlar = [
            aciklama[0]
            for aciklama in imlec.description
        ]

        return pd.DataFrame(
            imlec.fetchall(),
            columns=sutunlar,
        )

    finally:
        imlec.close()
        baglanti.close()


@st.cache_data(ttl=300)
def genel_sayilari_getir():
    """Projenin temel veri sayılarını getirir."""

    sorgu = """
        SELECT
            (
                SELECT COUNT(*)
                FROM menkul_kiymetler
            ) AS menkul_kiymet_sayisi,

            (
                SELECT COUNT(*)
                FROM ham_fiyat_verileri
            ) AS ham_veri_sayisi,

            (
                SELECT COUNT(*)
                FROM analiz_fiyat_verileri
            ) AS analiz_verisi_sayisi,

            (
                SELECT COUNT(*)
                FROM islem_sinyalleri
            ) AS toplam_sinyal_sayisi,

            (
                SELECT COUNT(*)
                FROM islem_sinyalleri
                WHERE doldurulmus_veri_var_mi = FALSE
            ) AS guvenilir_sinyal_sayisi,

            (
                SELECT COUNT(*)
                FROM ensemble_kararlari
            ) AS ensemble_sinyal_sayisi;
    """

    return sorgu_dataframe(sorgu).iloc[0]


@st.cache_data(ttl=300)
def yontem_sonuclarini_getir(donem):
    """Dört yöntemin performans sonuçlarını getirir."""

    sorgu = """
        SELECT *
        FROM genisletilmis_performans_sonuclari
        WHERE deney_donemi = %s;
    """

    return sorgu_dataframe(
        sorgu,
        (donem,),
    )


@st.cache_data(ttl=300)
def model_verisini_getir(donem):
    """Model tahminlerini ve gerçekleşen sonuçları getirir."""

    sorgu = """
        SELECT
            msk.model_kodu,
            msk.basari_olasiligi,
            msk.model_karari,
            iss.basarili_mi,
            iss.net_getiri

        FROM model_sinyal_kararlari msk

        INNER JOIN islem_sinyalleri iss
            ON iss.sinyal_id = msk.sinyal_id

        WHERE msk.deney_donemi = %s;
    """

    return sorgu_dataframe(
        sorgu,
        (donem,),
    )


def model_performanslarini_hesapla(veri):
    """Her modelin ikili filtreleme performansını hesaplar."""

    sonuclar = []

    for model_kodu, model_verisi in veri.groupby(
        "model_kodu"
    ):
        gercek = (
            model_verisi["basarili_mi"]
            .astype(bool)
            .astype(int)
        )

        # AL ve NÖTR kullanılır, ALMA engellenir.
        tahmin = (
            model_verisi["model_karari"]
            != "ALMA"
        ).astype(int)

        olasilik = (
            model_verisi["basari_olasiligi"]
            .astype(float)
        )

        roc_auc = roc_auc_score(
            gercek,
            olasilik,
        )

        izin_verilen = model_verisi[
            model_verisi["model_karari"]
            != "ALMA"
        ]

        sonuclar.append(
            {
                "Model": MODEL_ADLARI[model_kodu],
                "Model Kodu": model_kodu,
                "Accuracy (%)": (
                    accuracy_score(
                        gercek,
                        tahmin,
                    )
                    * 100
                ),
                "Precision (%)": (
                    precision_score(
                        gercek,
                        tahmin,
                        zero_division=0,
                    )
                    * 100
                ),
                "Recall (%)": (
                    recall_score(
                        gercek,
                        tahmin,
                        zero_division=0,
                    )
                    * 100
                ),
                "F1 (%)": (
                    f1_score(
                        gercek,
                        tahmin,
                        zero_division=0,
                    )
                    * 100
                ),
                "F1 Macro (%)": (
                    f1_score(
                        gercek,
                        tahmin,
                        average="macro",
                        zero_division=0,
                    )
                    * 100
                ),
                "ROC-AUC (%)": roc_auc * 100,
                "Engelleme (%)": (
                    (
                        model_verisi[
                            "model_karari"
                        ]
                        == "ALMA"
                    ).mean()
                    * 100
                ),
                "İzin Verilen Başarı (%)": (
                    izin_verilen[
                        "basarili_mi"
                    ]
                    .astype(float)
                    .mean()
                    * 100
                ),
            }
        )

    sonuc = pd.DataFrame(sonuclar)

    sayisal_sutunlar = sonuc.select_dtypes(
        include="number"
    ).columns

    sonuc[sayisal_sutunlar] = (
        sonuc[sayisal_sutunlar]
        .round(2)
    )

    return sonuc.sort_values(
        "F1 Macro (%)",
        ascending=False,
    )


@st.cache_data(ttl=300)
def model_karar_ozetini_getir(donem):
    """Model bazında AL, NÖTR ve ALMA sonuçlarını getirir."""

    sorgu = """
        SELECT
            msk.model_kodu,
            msk.model_karari,
            COUNT(*) AS sinyal_sayisi,

            ROUND(
                AVG(
                    iss.basarili_mi::INTEGER
                ) * 100,
                2
            ) AS basari_orani_yuzde,

            ROUND(
                AVG(iss.net_getiri) * 100,
                4
            ) AS ortalama_net_getiri_yuzde

        FROM model_sinyal_kararlari msk

        INNER JOIN islem_sinyalleri iss
            ON iss.sinyal_id =
               msk.sinyal_id

        WHERE msk.deney_donemi = %s

        GROUP BY
            msk.model_kodu,
            msk.model_karari

        ORDER BY
            msk.model_kodu,

            CASE msk.model_karari
                WHEN 'AL' THEN 1
                WHEN 'NOTR' THEN 2
                WHEN 'ALMA' THEN 3
            END;
    """

    return sorgu_dataframe(
        sorgu,
        (donem,),
    )


@st.cache_data(ttl=300)
def ensemble_ozetini_getir():
    """Ensemble kararlarının gerçekleşen sonuçlarını getirir."""

    sorgu = """
        SELECT
            ek.deney_donemi,
            ek.ensemble_karari,
            COUNT(*) AS sinyal_sayisi,

            ROUND(
                AVG(
                    iss.basarili_mi::INTEGER
                ) * 100,
                2
            ) AS basari_orani_yuzde,

            ROUND(
                AVG(iss.net_getiri) * 100,
                4
            ) AS ortalama_net_getiri_yuzde

        FROM ensemble_kararlari ek

        INNER JOIN islem_sinyalleri iss
            ON iss.sinyal_id =
               ek.sinyal_id

        GROUP BY
            ek.deney_donemi,
            ek.ensemble_karari;
    """

    return sorgu_dataframe(sorgu)


@st.cache_data(ttl=300)
def model_agirliklarini_getir(donem):
    """Seçilen dönemde kullanılan model ağırlıklarını getirir."""

    sorgu = """
        SELECT
            model_kodu,
            roc_auc,
            rastgele_ustu_puan,
            model_agirligi,
            agirlik_kaynagi

        FROM model_agirliklari

        WHERE uygulama_donemi = %s

        ORDER BY model_agirligi DESC;
    """

    return sorgu_dataframe(
        sorgu,
        (donem,),
    )


@st.cache_data(ttl=300)
def sembolleri_getir():
    """Geçmiş karar kayıtlarındaki sembolleri getirir."""

    sorgu = """
        SELECT DISTINCT sembol
        FROM gecmis_sinyal_incelemesi
        ORDER BY sembol;
    """

    return sorgu_dataframe(
        sorgu
    )["sembol"].tolist()


@st.cache_data(ttl=300)
def tarihleri_getir(sembol):
    """Seçilen sembolün sinyal tarihlerini getirir."""

    sorgu = """
        SELECT DISTINCT
            sinyal_zamani_new_york::DATE
                AS tarih

        FROM gecmis_sinyal_incelemesi

        WHERE sembol = %s

        ORDER BY tarih;
    """

    return sorgu_dataframe(
        sorgu,
        (sembol,),
    )["tarih"].tolist()


@st.cache_data(ttl=300)
def gunun_sinyallerini_getir(sembol, tarih):
    """Seçilen gündeki sinyalleri getirir."""

    sorgu = """
        SELECT
            sinyal_id,
            sinyal_zamani_new_york

        FROM gecmis_sinyal_incelemesi

        WHERE sembol = %s
          AND sinyal_zamani_new_york::DATE = %s

        ORDER BY sinyal_zamani_new_york;
    """

    return sorgu_dataframe(
        sorgu,
        (
            sembol,
            tarih,
        ),
    )


@st.cache_data(ttl=300)
def tek_sinyali_getir(sinyal_id):
    """Bir sinyalin bütün karar ve sonuçlarını getirir."""

    sorgu = """
        SELECT
            gsi.*,
            fs.kural_izin_verdi_mi

        FROM gecmis_sinyal_incelemesi gsi

        LEFT JOIN filtre_sonuclari fs
            ON fs.sinyal_id =
               gsi.sinyal_id

        WHERE gsi.sinyal_id = %s;
    """

    return sorgu_dataframe(
        sorgu,
        (int(sinyal_id),),
    ).iloc[0]


def rastgele_sinyal_id_getir(sonuc_filtresi):
    """Önbellek kullanmadan rastgele bir geçmiş sinyal seçer."""

    kosul = ""

    if sonuc_filtresi == "Başarılı":
        kosul = "WHERE basarili_mi = TRUE"
    elif sonuc_filtresi == "Başarısız":
        kosul = "WHERE basarili_mi = FALSE"

    sorgu = f"""
        SELECT sinyal_id
        FROM gecmis_sinyal_incelemesi
        {kosul}
        ORDER BY RANDOM()
        LIMIT 1;
    """

    baglanti = veritabani_baglantisi_olustur()
    imlec = baglanti.cursor()

    try:
        imlec.execute(sorgu)
        return int(imlec.fetchone()[0])
    finally:
        imlec.close()
        baglanti.close()


@st.cache_data(ttl=300)
def gecmis_sinyal_ozetini_getir():
    """Geçmiş inceleme havuzunun genel başarı dağılımını getirir."""

    sorgu = """
        SELECT
            COUNT(*) AS toplam_sinyal,
            SUM(basarili_mi::INTEGER) AS basarili_sinyal,
            ROUND(AVG(basarili_mi::INTEGER) * 100, 2)
                AS basari_orani
        FROM gecmis_sinyal_incelemesi;
    """

    return sorgu_dataframe(sorgu).iloc[0]


def yuzde_cubuk_grafigi(
    veri,
    kategori,
    deger,
    renkler,
    alt_sinir=0,
    ust_sinir=None,
    siralama=None,
):
    """Her kategoriyi farklı renkte gösteren yatay grafik üretir."""

    grafik_verisi = veri[[kategori, deger]].copy()
    grafik_verisi[deger] = (
        grafik_verisi[deger].astype(float).round(2)
    )

    if siralama is None:
        siralama = grafik_verisi.sort_values(
            deger,
            ascending=False,
        )[kategori].tolist()

    gorunen_alt_sinir = alt_sinir - max(
        (ust_sinir - alt_sinir) * 0.035,
        0.25,
    )

    x_olcegi = alt.Scale(
        domain=[gorunen_alt_sinir, ust_sinir],
        zero=alt_sinir == 0,
    )

    cubuk = (
        alt.Chart(grafik_verisi)
        .mark_bar(
            cornerRadius=5,
            size=24,
        )
        .encode(
            x=alt.X(
                f"{deger}:Q",
                title=None,
                scale=x_olcegi,
                axis=None,
            ),
            x2=alt.X2(datum=alt_sinir),
            y=alt.Y(
                f"{kategori}:N",
                title=None,
                sort=siralama,
                axis=alt.Axis(
                    labelFontSize=12,
                    labelLimit=180,
                ),
            ),
            color=alt.Color(
                f"{kategori}:N",
                scale=alt.Scale(
                    domain=siralama,
                    range=renkler,
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip(f"{kategori}:N"),
                alt.Tooltip(
                    f"{deger}:Q",
                    format=".2f",
                ),
            ],
        )
    )

    etiket = (
        alt.Chart(grafik_verisi)
        .mark_text(
            align="left",
            baseline="middle",
            dx=6,
            color="#eaf6ff",
            fontWeight="bold",
        )
        .encode(
            x=alt.X(f"{deger}:Q"),
            y=alt.Y(
                f"{kategori}:N",
                sort=siralama,
            ),
            text=alt.Text(
                f"{deger}:Q",
                format=".2f",
            ),
        )
    )

    return (
        (cubuk + etiket)
        .properties(height=max(190, len(grafik_verisi) * 48))
        .configure_view(strokeOpacity=0)
        .configure_axis(
            labelColor="#d9efff",
            gridColor="#23374b",
            domainColor="#334b61",
            tickColor="#334b61",
        )
    )


def renk_aciklamasi(adlar, renkler):
    """Grafikte kullanılan renklerin anlamını gösterir."""

    ogeler = "".join(
        (
            '<span style="display:inline-flex;align-items:center;'
            'gap:0.35rem;margin-right:1.1rem;margin-bottom:0.35rem;">'
            f'<span style="width:11px;height:11px;border-radius:3px;'
            f'background:{renk};display:inline-block;"></span>{ad}'
            "</span>"
        )
        for ad, renk in zip(adlar, renkler)
    )

    st.html(
        '<div style="color:#c7d8e8;font-size:0.86rem;'
        f'margin:0.15rem 0 0.8rem;">{ogeler}</div>'
    )


def genel_bakis_sayfasi():
    """Genel proje özetini gösterir."""

    hero_aciklamasi()

    st.header("Proje Genel Bakışı")

    st.write(
        "Bu çalışma, S&P 500 hisselerinde teknik analizle "
        "üretilen alım sinyallerini piyasa ve hisse "
        "koşullarına göre sınıflandıran bir karar destek "
        "sistemidir."
    )

    sayilar = genel_sayilari_getir()

    birinci_satir = st.columns(3)
    ikinci_satir = st.columns(3)

    birinci_satir[0].metric(
        "Menkul Kıymet",
        f"{int(sayilar['menkul_kiymet_sayisi']):,}",
    )

    birinci_satir[1].metric(
        "Ham Fiyat Kaydı",
        f"{int(sayilar['ham_veri_sayisi']):,}",
    )

    birinci_satir[2].metric(
        "Temiz Analiz Kaydı",
        f"{int(sayilar['analiz_verisi_sayisi']):,}",
    )

    ikinci_satir[0].metric(
        "Üretilen Sinyal",
        f"{int(sayilar['toplam_sinyal_sayisi']):,}",
    )

    ikinci_satir[1].metric(
        "Güvenilir Sinyal",
        f"{int(sayilar['guvenilir_sinyal_sayisi']):,}",
    )

    ikinci_satir[2].metric(
        "Ensemble Değerlendirmesi",
        f"{int(sayilar['ensemble_sinyal_sayisi']):,}",
    )

    st.subheader("Kararların anlamı")

    karar_kartlarini_goster()

    st.warning(
        "Kararlar kesin getiri tahmini veya yatırım tavsiyesi "
        "değildir. Geçmiş verilere dayalı göreli sinyal "
        "kalitesini gösterir."
    )


def yontem_detay_sayfasi(donem):
    """Dört temel yöntemi karşılaştırır."""

    st.write(
        "Bu sayfa filtresiz sinyallerin, kural tabanlı filtrenin, "
        "Random Forest filtresinin ve ağırlıklı ensemble yönteminin "
        "işlem sonuçlarına etkisini karşılaştırır."
    )

    veri = yontem_sonuclarini_getir(
        donem
    ).copy()

    veri["Yöntem"] = veri[
        "yontem"
    ].map(YONTEM_ADLARI)

    tablo = veri[
        [
            "Yöntem",
            "toplam_sinyal_sayisi",
            "kullanilan_sinyal_sayisi",
            "engelleme_orani_yuzde",
            "basari_orani_yuzde",
            "ortalama_net_getiri_yuzde",
            "medyan_net_getiri_yuzde",
            "getiri_standart_sapmasi_yuzde",
            "en_kotu_yuzde_5_ortalama_getiri",
        ]
    ].rename(
        columns={
            "toplam_sinyal_sayisi": "Toplam Sinyal",
            "kullanilan_sinyal_sayisi": "Kullanılan Sinyal",
            "engelleme_orani_yuzde": "Engelleme (%)",
            "basari_orani_yuzde": "Başarı (%)",
            "ortalama_net_getiri_yuzde": (
                "Ortalama Net Getiri (%)"
            ),
            "medyan_net_getiri_yuzde": (
                "Medyan Net Getiri (%)"
            ),
            "getiri_standart_sapmasi_yuzde": (
                "Standart Sapma (%)"
            ),
            "en_kotu_yuzde_5_ortalama_getiri": (
                "En Kötü %5 Ortalaması (%)"
            ),
        }
    )

    tablo = tablo.sort_values(
        "Başarı (%)",
        ascending=False,
    )

    sayisal_sutunlar = [
        "Engelleme (%)",
        "Başarı (%)",
        "Ortalama Net Getiri (%)",
        "Medyan Net Getiri (%)",
        "Standart Sapma (%)",
        "En Kötü %5 Ortalaması (%)",
    ]
    for sutun in sayisal_sutunlar:
        tablo[sutun] = pd.to_numeric(tablo[sutun], errors="coerce")

    st.subheader("Sonuç tablosu")
    st.dataframe(
        tablo,
        hide_index=True,
        width="stretch",
        column_config={
            "Başarı (%)": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Engelleme (%)": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Ortalama Net Getiri (%)": (
                st.column_config.NumberColumn(format="%.4f%%")
            ),
        },
    )

    sol, sag = st.columns(2)
    yontem_sirasi = [
        "Filtresiz",
        "Kural Tabanlı",
        "Random Forest",
        "Ağırlıklı Ensemble",
    ]
    yontem_renkleri = [
        "#94a3b8",
        "#fbbf24",
        "#38bdf8",
        "#2dd4bf",
    ]

    renk_aciklamasi(yontem_sirasi, yontem_renkleri)

    with sol:
        st.subheader("Başarı oranı")
        st.altair_chart(
            yuzde_cubuk_grafigi(
                tablo,
                "Yöntem",
                "Başarı (%)",
                yontem_renkleri,
                alt_sinir=30,
                ust_sinir=43,
                siralama=yontem_sirasi,
            ),
            width="stretch",
        )

    with sag:
        st.subheader("Engelleme oranı")
        st.altair_chart(
            yuzde_cubuk_grafigi(
                tablo,
                "Yöntem",
                "Engelleme (%)",
                yontem_renkleri,
                alt_sinir=0,
                ust_sinir=27,
                siralama=yontem_sirasi,
            ),
            width="stretch",
        )

    st.caption(
        "Başarı oranı grafiğinin ekseni, yöntemler arasındaki "
        "küçük farkların görülebilmesi için sıfırdan "
        "başlatılmamıştır; mutlak başarı farkları sınırlıdır."
    )

    st.subheader("Filtresize göre ortalama getiri değişimi")
    st.caption(
        "Pozitif değer filtresize göre iyileşmeyi, negatif değer "
        "kötüleşmeyi gösterir. Birim yüzde puandır."
    )

    getiri_verisi = tablo[
        ["Yöntem", "Ortalama Net Getiri (%)"]
    ].copy()
    getiri_verisi["Ortalama Net Getiri (%)"] = (
        getiri_verisi["Ortalama Net Getiri (%)"].astype(float)
    )

    filtresiz_getiri = getiri_verisi.loc[
        getiri_verisi["Yöntem"] == "Filtresiz",
        "Ortalama Net Getiri (%)",
    ].iloc[0]

    getiri_verisi["Değişim (puan)"] = (
        getiri_verisi["Ortalama Net Getiri (%)"]
        - filtresiz_getiri
    )
    getiri_verisi["Etiket"] = getiri_verisi[
        "Değişim (puan)"
    ].map(lambda deger: f"{deger:+.4f}")

    en_buyuk_fark = max(
        getiri_verisi["Değişim (puan)"].abs().max(),
        0.001,
    )
    grafik_siniri = en_buyuk_fark * 1.35

    getiri_noktalari = (
        alt.Chart(getiri_verisi)
        .mark_point(filled=True, size=180, stroke="#eaf6ff", strokeWidth=1)
        .encode(
            x=alt.X(
                "Değişim (puan):Q",
                title="Filtresize göre değişim (yüzde puan)",
                scale=alt.Scale(
                    domain=[-grafik_siniri, grafik_siniri]
                ),
            ),
            y=alt.Y("Yöntem:N", title=None, sort=yontem_sirasi),
            color=alt.Color(
                "Yöntem:N",
                scale=alt.Scale(
                    domain=yontem_sirasi,
                    range=yontem_renkleri,
                ),
                legend=None,
            ),
            tooltip=[
                "Yöntem:N",
                alt.Tooltip(
                    "Ortalama Net Getiri (%):Q",
                    format=".4f",
                ),
                alt.Tooltip("Değişim (puan):Q", format="+.4f"),
            ],
        )
        .properties(height=230)
    )

    sifir_cizgisi = (
        alt.Chart(pd.DataFrame({"x": [0]}))
        .mark_rule(color="#cbd5e1", strokeDash=[4, 4])
        .encode(x="x:Q")
    )

    pozitif_etiket = (
        alt.Chart(getiri_verisi)
        .transform_filter(alt.datum["Değişim (puan)"] >= 0)
        .mark_text(
            align="left",
            dx=7,
            color="#eaf6ff",
            fontWeight="bold",
        )
        .encode(
            x="Değişim (puan):Q",
            y=alt.Y("Yöntem:N", sort=yontem_sirasi),
            text="Etiket:N",
        )
    )

    negatif_etiket = (
        alt.Chart(getiri_verisi)
        .transform_filter(alt.datum["Değişim (puan)"] < 0)
        .mark_text(
            align="right",
            dx=-7,
            color="#eaf6ff",
            fontWeight="bold",
        )
        .encode(
            x="Değişim (puan):Q",
            y=alt.Y("Yöntem:N", sort=yontem_sirasi),
            text="Etiket:N",
        )
    )

    st.altair_chart(
        (
            sifir_cizgisi
            + getiri_noktalari
            + pozitif_etiket
            + negatif_etiket
        ).configure_view(strokeOpacity=0),
        width="stretch",
    )

    if donem == "NIHAI_TEST":
        st.info(
            "Nihai testte en yüksek gözlenen başarı oranı "
            "ağırlıklı ensemble yöntemine aittir (%40,12). "
            "Bununla birlikte ortalama net getiri negatif "
            "kalmış ve filtresiz yönteme göre yalnızca 0,0008 "
            "yüzde puan daha düşük gerçekleşmiştir. Bu nedenle "
            "sonuç güçlü bir ekonomik üstünlük olarak "
            "yorumlanmamalıdır."
        )


def model_detay_sayfasi(donem):
    """Altı modelin ayrıntılı performansını gösterir."""

    st.write(
        "Bu sayfa altı makine öğrenmesi modelinin başarılı ve "
        "başarısız sinyalleri ayırt etme gücünü karşılaştırır. "
        "Buradaki amaç işlem yöntemlerini değil, modellerin "
        "sınıflandırma başarısını incelemektir."
    )

    veri = model_verisini_getir(donem)
    performans = model_performanslarini_hesapla(
        veri
    )

    gosterilecek = performans.drop(
        columns=["Model Kodu"]
    )

    st.dataframe(
        gosterilecek,
        hide_index=True,
        width="stretch",
        column_config={
            sutun: st.column_config.NumberColumn(format="%.2f%%")
            for sutun in gosterilecek.columns
            if sutun != "Model"
        },
    )

    st.caption(
        "Precision izin verilen sinyallerin başarı oranını, "
        "recall başarılı sinyallerin ne kadarının korunduğunu, "
        "F1 bu iki ölçünün dengesini ve ROC-AUC modelin başarılı "
        "sinyalleri sıralama gücünü gösterir."
    )

    model_sirasi = performans.sort_values(
        "ROC-AUC (%)",
        ascending=False,
    )["Model"].tolist()
    model_renkleri = [
        "#38bdf8",
        "#2dd4bf",
        "#a78bfa",
        "#fbbf24",
        "#fb7185",
        "#60a5fa",
    ]

    st.subheader("F1 Macro ve ROC-AUC karşılaştırması")
    renk_aciklamasi(model_sirasi, model_renkleri)

    st.markdown("**ROC-AUC (%) — sinyalleri sıralama gücü**")
    st.altair_chart(
        yuzde_cubuk_grafigi(
            performans,
            "Model",
            "ROC-AUC (%)",
            model_renkleri,
            alt_sinir=49,
            ust_sinir=56,
            siralama=model_sirasi,
        ),
        width="stretch",
    )

    st.markdown("**F1 Macro (%) — iki sınıftaki dengeli başarı**")
    st.altair_chart(
        yuzde_cubuk_grafigi(
            performans,
            "Model",
            "F1 Macro (%)",
            model_renkleri,
            alt_sinir=30,
            ust_sinir=50,
            siralama=model_sirasi,
        ),
        width="stretch",
    )

    st.caption(
        "ROC-AUC için %50 rastgele tahmin seviyesidir. "
        "%50'nin üzerindeki değer modelin sınırlı da olsa "
        "ayırt etme bilgisi taşıdığını gösterir."
    )

    st.subheader("Bütün modellerin karar sonuçları")

    matris_satirlari = []

    for model_kodu, model_verisi in veri.groupby("model_kodu"):
        gercek = model_verisi["basarili_mi"].astype(bool).astype(int)
        tahmin = (model_verisi["model_karari"] != "ALMA").astype(int)
        tn, fp, fn, tp = confusion_matrix(
            gercek,
            tahmin,
            labels=[0, 1],
        ).ravel()

        matris_satirlari.append(
            {
                "Model": MODEL_ADLARI[model_kodu],
                "Başarısız Sinyal Engellendi": tn,
                "Başarısız Sinyale İzin Verildi": fp,
                "Başarılı Sinyal Engellendi": fn,
                "Başarılı Sinyale İzin Verildi": tp,
            }
        )

    st.dataframe(
        pd.DataFrame(matris_satirlari),
        hide_index=True,
        width="stretch",
    )

    st.caption(
        "İlk ve son sütun doğru kararlardır. Ortadaki iki sütun "
        "model hatalarını gösterir: başarısız bir işleme izin "
        "verilmesi veya başarılı bir işlemin engellenmesi."
    )

    st.subheader("Üçlü karar performansı")

    karar_ozeti = model_karar_ozetini_getir(
        donem
    )

    karar_ozeti["Model"] = karar_ozeti[
        "model_kodu"
    ].map(MODEL_ADLARI)

    karar_ozeti["Karar"] = karar_ozeti[
        "model_karari"
    ].map(KARAR_ADLARI)

    ayrintili_karar_tablosu = karar_ozeti[
        [
            "Model",
            "Karar",
            "sinyal_sayisi",
            "basari_orani_yuzde",
            "ortalama_net_getiri_yuzde",
        ]
    ].rename(
        columns={
            "sinyal_sayisi": "Sinyal Sayısı",
            "basari_orani_yuzde": "Başarı (%)",
            "ortalama_net_getiri_yuzde": (
                "Ortalama Net Getiri (%)"
            ),
        }
    )

    basari_ozeti = karar_ozeti.pivot(
        index="Model",
        columns="model_karari",
        values="basari_orani_yuzde",
    ).reset_index()

    basari_ozeti = basari_ozeti.rename(
        columns={
            "AL": "AL Başarı (%)",
            "NOTR": "NÖTR Başarı (%)",
            "ALMA": "ALMA Başarı (%)",
        }
    )

    basari_ozeti["AL–ALMA Farkı (puan)"] = (
        basari_ozeti["AL Başarı (%)"].astype(float)
        - basari_ozeti["ALMA Başarı (%)"].astype(float)
    ).round(2)

    basari_ozeti = basari_ozeti.sort_values(
        "AL–ALMA Farkı (puan)",
        ascending=False,
    )

    st.write(
        "Bu tablo modelin AL dediği sinyaller ile ALMA dediği "
        "sinyalleri ne kadar ayırabildiğini gösterir. Pozitif ve "
        "yüksek fark daha iyi ayrışma anlamına gelir."
    )

    st.dataframe(
        basari_ozeti,
        hide_index=True,
        width="stretch",
        column_config={
            sutun: st.column_config.NumberColumn(format="%.2f%%")
            for sutun in basari_ozeti.columns
            if sutun != "Model"
        },
    )

    with st.expander("Sinyal sayıları ve getiri ayrıntılarını göster"):
        st.dataframe(
            ayrintili_karar_tablosu,
            hide_index=True,
            width="stretch",
        )


def ensemble_detay_sayfasi(donem):
    """Ağırlıklı ensemble yapısını gösterir."""

    st.subheader("Model ağırlıkları")

    agirliklar = model_agirliklarini_getir(
        donem
    ).copy()

    agirliklar["Model"] = agirliklar[
        "model_kodu"
    ].map(MODEL_ADLARI)

    agirliklar["ROC-AUC (%)"] = (
        agirliklar["roc_auc"]
        .astype(float)
        * 100
    ).round(2)

    agirliklar["Ağırlık (%)"] = (
        agirliklar["model_agirligi"]
        .astype(float)
        * 100
    ).round(2)

    agirlik_tablosu = agirliklar[
        [
            "Model",
            "ROC-AUC (%)",
            "Ağırlık (%)",
            "agirlik_kaynagi",
        ]
    ].rename(
        columns={
            "agirlik_kaynagi": "Ağırlık Kaynağı",
        }
    )

    st.dataframe(
        agirlik_tablosu,
        hide_index=True,
        width="stretch",
    )

    st.altair_chart(
        yuzde_cubuk_grafigi(
            agirlik_tablosu,
            "Model",
            "Ağırlık (%)",
            [
                "#38bdf8",
                "#2dd4bf",
                "#a78bfa",
                "#fbbf24",
                "#fb7185",
                "#60a5fa",
            ],
            alt_sinir=0,
            ust_sinir=35,
        ),
        width="stretch",
    )

    st.subheader("Ensemble karar sonuçları")

    ensemble = ensemble_ozetini_getir()
    ensemble = ensemble[
        ensemble["deney_donemi"] == donem
    ].copy()

    ensemble["Karar"] = ensemble[
        "ensemble_karari"
    ].map(KARAR_ADLARI)

    ensemble_tablosu = ensemble[
        [
            "Karar",
            "sinyal_sayisi",
            "basari_orani_yuzde",
            "ortalama_net_getiri_yuzde",
        ]
    ].rename(
        columns={
            "sinyal_sayisi": "Sinyal Sayısı",
            "basari_orani_yuzde": "Başarı (%)",
            "ortalama_net_getiri_yuzde": (
                "Ortalama Net Getiri (%)"
            ),
        }
    )

    st.dataframe(
        ensemble_tablosu,
        hide_index=True,
        width="stretch",
    )

    karar_sirasi = [
        "AL – Görece Güçlü",
        "NÖTR – Belirsiz",
        "ALMA – Görece Zayıf",
    ]
    karar_renkleri = ["#34d399", "#fbbf24", "#fb7185"]
    renk_aciklamasi(karar_sirasi, karar_renkleri)

    karar_kolonlari = st.columns(3)

    for kolon, karar, renk in zip(
        karar_kolonlari,
        karar_sirasi,
        karar_renkleri,
    ):
        satir = ensemble_tablosu[
            ensemble_tablosu["Karar"] == karar
        ].iloc[0]

        with kolon:
            st.html(
                f"""
                <div style="padding:1rem 1.1rem;border-radius:15px;
                            border:1px solid {renk}55;
                            border-top:4px solid {renk};
                            background:rgba(15,30,49,0.84);">
                    <div style="color:{renk};font-weight:750;
                                margin-bottom:0.55rem;">{karar}</div>
                    <div style="color:#f5fbff;font-size:1.75rem;
                                font-weight:800;line-height:1;">
                        %{float(satir['Başarı (%)']):.2f}
                    </div>
                    <div style="color:#9fb3c8;font-size:0.82rem;
                                margin-top:0.55rem;">
                        {int(satir['Sinyal Sayısı']):,} sinyal ·
                        Getiri %{float(satir['Ortalama Net Getiri (%)']):.4f}
                    </div>
                </div>
                """
            )

    st.info(
        "Ağırlıklar yalnızca ilgili değerlendirme döneminden "
        "önce elde edilen doğrulama performanslarından "
        "hesaplanmıştır. Nihai test sonuçları ağırlık "
        "belirlemek için kullanılmamıştır."
    )


def gecmis_sinyal_sayfasi():
    """Geçmiş bir sinyalin karar ve sonucunu gösterir."""

    st.header("Geçmiş Sinyal İncelemesi")

    st.write(
        "Bir sembol ve tarih seçerek modellerin sinyal anındaki "
        "kararlarını ve daha sonra gerçekleşen sonucu "
        "inceleyebilirsiniz."
    )

    st.info(
        "Bu ekranda yalnızca eğitim dönemi sonrasında model "
        "tarafından dönem dışı değerlendirilen sinyaller "
        "gösterilmektedir. İlk eğitim dönemi olan Ocak–Ağustos "
        "2023 inceleme kapsamına dahil değildir. Bu nedenle "
        "seçilebilir tarihler Eylül 2023–Mart 2024 arasındadır."
    )

    ozet = gecmis_sinyal_ozetini_getir()
    ozet_kolonlari = st.columns(3)
    ozet_kolonlari[0].metric(
        "İncelenebilir Sinyal",
        f"{int(ozet['toplam_sinyal']):,}",
    )
    ozet_kolonlari[1].metric(
        "Başarılı Sinyal",
        f"{int(ozet['basarili_sinyal']):,}",
    )
    ozet_kolonlari[2].metric(
        "Genel Başarı Oranı",
        f"%{float(ozet['basari_orani']):.2f}",
    )

    inceleme_yontemi = st.radio(
        "Örnek seçimi",
        options=["Sembol ve tarih seç", "Rastgele örnek göster"],
        horizontal=True,
    )

    if inceleme_yontemi == "Sembol ve tarih seç":
        sembol = st.selectbox(
            "Sembol",
            options=sembolleri_getir(),
        )

        uygun_tarihler = tarihleri_getir(sembol)
        uygun_aylar = sorted(
            {(tarih.year, tarih.month) for tarih in uygun_tarihler}
        )

        ay_kolonu, gun_kolonu = st.columns([1, 2])

        with ay_kolonu:
            secilen_ay = st.selectbox(
                "Sinyal ayı – New York",
                options=uygun_aylar,
                index=len(uygun_aylar) - 1,
                format_func=lambda deger: (
                    f"{AY_ADLARI[deger[1]]} {deger[0]}"
                ),
                key=f"sinyal_ayi_{sembol}",
            )

        ayin_tarihleri = [
            tarih
            for tarih in uygun_tarihler
            if (tarih.year, tarih.month) == secilen_ay
        ]

        with gun_kolonu:
            tarih = st.selectbox(
                "Sinyal günü",
                options=ayin_tarihleri,
                index=len(ayin_tarihleri) - 1,
                format_func=lambda deger: (
                    f"{deger.day} {AY_ADLARI[deger.month]} "
                    f"{deger.year} · {HAFTA_GUNLERI[deger.weekday()]}"
                ),
                key=(
                    f"sinyal_gunu_{sembol}_"
                    f"{secilen_ay[0]}_{secilen_ay[1]}"
                ),
            )

        sinyaller = gunun_sinyallerini_getir(sembol, tarih)

        st.caption(
            f"Bu sembol ve tarihte {len(sinyaller)} geçerli "
            "SMA20–SMA50 kesişim sinyali bulunuyor. Aynı gün "
            "içindeki çakışan işlemler kullanılmadığı için sinyal "
            "sayısının bir veya iki olması normaldir."
        )

        secenekler = {
            (
                f"{satir.sinyal_zamani_new_york:%H:%M}"
                f" | Sinyal No: {satir.sinyal_id}"
            ): satir.sinyal_id
            for satir in sinyaller.itertuples()
        }

        secilen = st.selectbox(
            "Sinyal saati",
            options=list(secenekler),
        )
        sinyal_id = secenekler[secilen]

    else:
        sonuc_filtresi = st.selectbox(
            "Gerçekleşen sonuç filtresi",
            options=["Tümü", "Başarılı", "Başarısız"],
        )

        filtre_anahtari = f"rastgele_{sonuc_filtresi}"

        if filtre_anahtari not in st.session_state:
            st.session_state[filtre_anahtari] = (
                rastgele_sinyal_id_getir(sonuc_filtresi)
            )

        if st.button("Yeni rastgele sinyal getir"):
            st.session_state[filtre_anahtari] = (
                rastgele_sinyal_id_getir(sonuc_filtresi)
            )

        sinyal_id = st.session_state[filtre_anahtari]

    sinyal = tek_sinyali_getir(sinyal_id)

    if inceleme_yontemi == "Rastgele örnek göster":
        sinyal_zamani = sinyal["sinyal_zamani_new_york"]
        st.info(
            f"Gösterilen rastgele örnek: {sinyal['sembol']} | "
            f"{sinyal_zamani:%d.%m.%Y %H:%M} New York | "
            f"Sinyal No: {int(sinyal['sinyal_id'])}"
        )

    st.caption(
        "Başarılı sonuç, %0,10 işlem maliyeti çıkarıldıktan "
        "sonra net getirinin pozitif olmasıdır. Bu nedenle "
        "inceleme havuzundaki sinyallerin yaklaşık %60'ının "
        "başarısız olması beklenen veri dağılımıyla uyumludur."
    )

    kural_karari = (
        "İZİN VER"
        if sinyal["kural_izin_verdi_mi"]
        else "ENGELLE"
    )

    ensemble_karari = sinyal["ensemble_karari"]
    ensemble_karari_gosterim = KARAR_KISA_ADLARI.get(
        ensemble_karari,
        ensemble_karari,
    )
    gerceklesen_sonuc = (
        "Başarılı" if sinyal["basarili_mi"] else "Başarısız"
    )
    kural_renk = "yesil" if kural_karari == "İZİN VER" else "kirmizi"
    ensemble_renk = {
        "AL": "yesil",
        "NOTR": "sari",
        "ALMA": "kirmizi",
    }.get(ensemble_karari, "sari")
    sonuc_renk = "yesil" if sinyal["basarili_mi"] else "kirmizi"

    st.html(
        f"""
        <div class="durum-grid">
            <div class="durum-karti durum-{kural_renk}">
                <span>Kural Tabanlı Karar</span>
                <strong>{kural_karari}</strong>
            </div>
            <div class="durum-karti durum-{ensemble_renk}">
                <span>Ensemble Kararı</span>
                <strong>{ensemble_karari_gosterim}</strong>
            </div>
            <div class="durum-karti durum-{sonuc_renk}">
                <span>Gerçekleşen Sonuç</span>
                <strong>{gerceklesen_sonuc}</strong>
            </div>
        </div>
        """
    )

    oylar = st.columns(3)

    oylar[0].metric(
        "AL Ağırlığı",
        f"%{float(sinyal['al_oy_agirligi']) * 100:.2f}",
    )

    oylar[1].metric(
        "NÖTR Ağırlığı",
        f"%{float(sinyal['notr_oy_agirligi']) * 100:.2f}",
    )

    oylar[2].metric(
        "ALMA Ağırlığı",
        f"%{float(sinyal['alma_oy_agirligi']) * 100:.2f}",
    )

    model_satirlari = [
        (
            "Logistic Regression",
            "logistic_regression_karari",
            "logistic_regression_olasiligi",
        ),
        (
            "Decision Tree",
            "decision_tree_karari",
            "decision_tree_olasiligi",
        ),
        (
            "Random Forest",
            "random_forest_karari",
            "random_forest_olasiligi",
        ),
        (
            "K-Nearest Neighbors",
            "knn_karari",
            "knn_olasiligi",
        ),
        (
            "Gaussian Naive Bayes",
            "naive_bayes_karari",
            "naive_bayes_olasiligi",
        ),
        (
            "Yapay Sinir Ağı",
            "yapay_sinir_agi_karari",
            "yapay_sinir_agi_olasiligi",
        ),
    ]

    model_tablosu = pd.DataFrame(
        [
            {
                "Model": model_adi,
                "Karar": KARAR_KISA_ADLARI.get(
                    sinyal[karar_sutunu],
                    sinyal[karar_sutunu],
                ),
                "Başarı Olasılığı (%)": round(
                    float(
                        sinyal[olasilik_sutunu]
                    )
                    * 100,
                    2,
                ),
            }
            for (
                model_adi,
                karar_sutunu,
                olasilik_sutunu,
            ) in model_satirlari
        ]
    )

    st.subheader("Model kararları")

    st.dataframe(
        model_tablosu,
        hide_index=True,
        width="stretch",
    )

    st.subheader("Sonradan gerçekleşen işlem")

    sonuc = st.columns(3)

    sonuc[0].metric(
        "Giriş Fiyatı",
        f"{float(sinyal['giris_fiyati']):.4f}",
    )

    sonuc[1].metric(
        "Çıkış Fiyatı",
        f"{float(sinyal['cikis_fiyati']):.4f}",
    )

    sonuc[2].metric(
        "Net Getiri",
        f"%{float(sinyal['net_getiri']) * 100:.4f}",
    )

    veri_donemi_adi = DONEM_ADLARI.get(
        sinyal["veri_donemi"],
        sinyal["veri_donemi"],
    )

    st.markdown(f"**Veri dönemi:** {veri_donemi_adi}")

    st.caption(
        f"Sinyal zamanı: "
        f"{sinyal['sinyal_zamani_new_york']} | "
        f"Giriş: {sinyal['giris_zamani']} | "
        f"Çıkış: {sinyal['cikis_zamani']}"
    )


st.title(
    "S&P 500 Sinyal Filtreleme ve Karar Destek Sistemi"
)

def donem_karsilastirma_notu():
    st.info(
        "Değerlendirme notu: Birinci ve ikinci doğrulama "
        "dönemleri model geliştirme ve seçim sürecinde "
        "kullanılmıştır. Nihai test; model, eşikler ve ensemble "
        "ağırlıkları belirlendikten sonra yalnızca bağımsız "
        "performans değerlendirmesi için kullanılmıştır. Nihai "
        "test sonuçlarına göre sistemde ayarlama yapılmamıştır."
    )
    st.caption(
        "Çizgiler aynı yöntemin veya modelin üç dönemdeki "
        "değişimini gösterir. Noktaların üzerine gelerek kesin "
        "değerleri görebilirsin."
    )


def karsilastirma_cizgi_grafigi(
    veri, kategori, deger, kategori_sirasi, renkler
):
    """Bir ölçütün üç dönem boyunca değişimini gösterir."""

    grafik_verisi = veri[[kategori, "Dönem", deger]].copy()
    grafik_verisi[deger] = grafik_verisi[deger].astype(float)
    donem_sirasi = list(DONEM_ADLARI.values())

    taban = alt.Chart(grafik_verisi).encode(
        x=alt.X(
            "Dönem:N",
            title=None,
            sort=donem_sirasi,
            axis=alt.Axis(labelAngle=0, labelFontSize=12),
        ),
        y=alt.Y(
            f"{deger}:Q",
            title=deger,
            scale=alt.Scale(zero=False, nice=True),
        ),
        color=alt.Color(
            f"{kategori}:N",
            sort=kategori_sirasi,
            scale=alt.Scale(domain=kategori_sirasi, range=renkler),
            legend=alt.Legend(title=kategori, orient="bottom"),
        ),
        detail=f"{kategori}:N",
        tooltip=[
            alt.Tooltip(f"{kategori}:N"),
            alt.Tooltip("Dönem:N"),
            alt.Tooltip(f"{deger}:Q", format=".4f"),
        ],
    )

    return (
        (
            taban.mark_line(strokeWidth=3)
            + taban.mark_point(filled=True, size=120, stroke="#eaf6ff")
        )
        .properties(height=420)
        .configure_view(strokeOpacity=0)
    )


def yontem_donem_karsilastirmasi():
    parcalar = []
    for kod, ad in DONEM_ADLARI.items():
        parca = yontem_sonuclarini_getir(kod).copy()
        parca["Dönem"] = ad
        parca["Yöntem"] = parca["yontem"].map(YONTEM_ADLARI)
        parcalar.append(parca)

    veri = pd.concat(parcalar, ignore_index=True)
    ozet = veri[[
        "Dönem", "Yöntem", "basari_orani_yuzde",
        "engelleme_orani_yuzde", "ortalama_net_getiri_yuzde"
    ]].rename(columns={
        "basari_orani_yuzde": "Başarı (%)",
        "engelleme_orani_yuzde": "Engelleme (%)",
        "ortalama_net_getiri_yuzde": "Ortalama Net Getiri (%)",
    })
    for sutun in ["Başarı (%)", "Engelleme (%)", "Ortalama Net Getiri (%)"]:
        ozet[sutun] = ozet[sutun].astype(float)

    st.subheader("Üç dönemin ortak karşılaştırması")
    donem_karsilastirma_notu()
    yontem_sirasi = list(YONTEM_ADLARI.values())
    olcut = st.radio(
        "Karşılaştırılacak ölçüt",
        ["Başarı (%)", "Engelleme (%)", "Ortalama Net Getiri (%)"],
        horizontal=True,
        key="yontem_karsilastirma_olcutu",
    )
    st.altair_chart(
        karsilastirma_cizgi_grafigi(
            ozet, "Yöntem", olcut,
            yontem_sirasi,
            ["#94a3b8", "#fbbf24", "#38bdf8", "#2dd4bf"],
        ),
        width="stretch",
    )
    nihai = ozet[ozet["Dönem"] == "Nihai Test"].sort_values(
        olcut, ascending=False
    ).iloc[0]
    st.info(
        f"Kısa bulgu: Nihai testte {olcut.lower()} açısından "
        f"en yüksek değer {nihai['Yöntem']} yönteminde "
        f"%{float(nihai[olcut]):.4f} olarak gözlenmiştir."
    )
    st.caption(
        "Dikey eksen küçük dönemsel farkları görünür kılmak için "
        "sıfırdan başlamaz; çizgiler mutlak farkın büyüklüğüyle "
        "birlikte değerlendirilmelidir."
    )
    with st.expander("Kesin değerleri tablo olarak göster"):
        st.dataframe(ozet, hide_index=True, width="stretch")
    st.caption(
        "Aynı yöntemin farklı dönemlerde benzer sonuç vermesi, "
        "sonucun zamana karşı daha tutarlı olduğunu gösterir."
    )


def model_donem_karsilastirmasi():
    parcalar = []
    for kod, ad in DONEM_ADLARI.items():
        performans = model_performanslarini_hesapla(
            model_verisini_getir(kod)
        ).copy()
        performans["Dönem"] = ad
        parcalar.append(performans)

    veri = pd.concat(parcalar, ignore_index=True)
    ozet = veri[["Dönem", "Model", "ROC-AUC (%)", "F1 Macro (%)"]]
    st.subheader("Modellerin dönemler arası tutarlılığı")
    donem_karsilastirma_notu()
    model_sirasi = list(MODEL_ADLARI.values())
    olcut = st.radio(
        "Karşılaştırılacak ölçüt",
        ["ROC-AUC (%)", "F1 Macro (%)"],
        horizontal=True,
        key="model_karsilastirma_olcutu",
    )
    st.altair_chart(
        karsilastirma_cizgi_grafigi(
            ozet,
            "Model",
            olcut,
            model_sirasi,
            ["#38bdf8", "#2dd4bf", "#a78bfa", "#fbbf24", "#fb7185", "#60a5fa"],
        ),
        width="stretch",
    )
    dogrulama = ozet[ozet["Dönem"] != "Nihai Test"]
    ortalamalar = dogrulama.groupby("Model")[olcut].mean()
    en_tutarli_model = ortalamalar.idxmax()
    nihai_deger = ozet[
        (ozet["Dönem"] == "Nihai Test")
        & (ozet["Model"] == en_tutarli_model)
    ][olcut].iloc[0]
    st.info(
        f"Kısa bulgu: İki doğrulama döneminin ortalamasında "
        f"{olcut} değeri en yüksek model {en_tutarli_model}'dir. "
        f"Bu modelin nihai test değeri %{float(nihai_deger):.2f}'dir."
    )
    st.caption(
        "Dikey eksen modeller arasındaki sınırlı farkları görünür "
        "kılmak için sıfırdan başlamaz."
    )
    with st.expander("Kesin değerleri tablo olarak göster"):
        st.dataframe(ozet, hide_index=True, width="stretch")


def ensemble_donem_karsilastirmasi():
    veri = ensemble_ozetini_getir().copy()
    veri["Dönem"] = veri["deney_donemi"].map(DONEM_ADLARI)
    veri["Karar"] = veri["ensemble_karari"].map(KARAR_ADLARI)
    ozet = veri[[
        "Dönem", "Karar", "sinyal_sayisi",
        "basari_orani_yuzde", "ortalama_net_getiri_yuzde"
    ]].rename(columns={
        "sinyal_sayisi": "Sinyal Sayısı",
        "basari_orani_yuzde": "Başarı (%)",
        "ortalama_net_getiri_yuzde": "Ortalama Net Getiri (%)",
    })
    ozet["Başarı (%)"] = ozet["Başarı (%)"].astype(float)
    ozet["Ortalama Net Getiri (%)"] = ozet[
        "Ortalama Net Getiri (%)"
    ].astype(float)

    st.subheader("Ensemble kararlarının dönemler arası karşılaştırması")
    donem_karsilastirma_notu()
    karar_sirasi = [KARAR_ADLARI[kod] for kod in ["AL", "NOTR", "ALMA"]]
    olcut = st.radio(
        "Karşılaştırılacak ölçüt",
        ["Başarı (%)", "Ortalama Net Getiri (%)"],
        horizontal=True,
        key="ensemble_karsilastirma_olcutu",
    )
    st.altair_chart(
        karsilastirma_cizgi_grafigi(
            ozet,
            "Karar",
            olcut,
            karar_sirasi,
            ["#34d399", "#fbbf24", "#fb7185"],
        ),
        width="stretch",
    )
    nihai = ozet[ozet["Dönem"] == "Nihai Test"].sort_values(
        olcut, ascending=False
    ).iloc[0]
    st.info(
        f"Kısa bulgu: Nihai testte en yüksek {olcut.lower()} "
        f"{nihai['Karar']} grubunda %{float(nihai[olcut]):.4f} "
        "olarak gözlenmiştir."
    )
    st.caption(
        "Dikey eksen karar grupları arasındaki küçük farkları "
        "göstermek için sıfırdan başlamaz."
    )
    with st.expander("Kesin değerleri tablo olarak göster"):
        st.dataframe(ozet, hide_index=True, width="stretch")


def yontem_karsilastirma_sayfasi():
    st.header("Yöntem Karşılaştırması")
    donem = sayfa_donemi_sec("yontem")
    st.divider()
    if donem == KARSILASTIRMA_KODU:
        yontem_donem_karsilastirmasi()
    else:
        st.subheader(f"{DONEM_ADLARI[donem]} sonuçları")
        yontem_detay_sayfasi(donem)


def model_karsilastirma_sayfasi():
    st.header("Model Performansları")
    donem = sayfa_donemi_sec("model")
    st.divider()
    if donem == KARSILASTIRMA_KODU:
        model_donem_karsilastirmasi()
    else:
        st.subheader(f"{DONEM_ADLARI[donem]} sonuçları")
        model_detay_sayfasi(donem)


def ensemble_sayfasi():
    st.header("Ağırlıklı Ensemble Analizi")
    donem = sayfa_donemi_sec("ensemble")
    st.divider()
    if donem == KARSILASTIRMA_KODU:
        ensemble_donem_karsilastirmasi()
    else:
        st.subheader(f"{DONEM_ADLARI[donem]} sonuçları")
        ensemble_detay_sayfasi(donem)


sidebar_markasi()

SAYFA_KODLARI = {
    "genel": "Genel Bakış",
    "yontem": "Yöntem Karşılaştırması",
    "modeller": "Model Performansları",
    "ensemble": "Ensemble Analizi",
    "gecmis": "Geçmiş Sinyal İncelemesi",
}

url_sayfa_kodu = st.query_params.get("sayfa", "genel")

if url_sayfa_kodu not in SAYFA_KODLARI:
    url_sayfa_kodu = "genel"

sayfa_secenekleri = list(SAYFA_KODLARI.values())
url_sayfasi = SAYFA_KODLARI[url_sayfa_kodu]

sayfa = st.sidebar.radio(
    "Sayfa",
    options=sayfa_secenekleri,
    index=sayfa_secenekleri.index(url_sayfasi),
    key="aktif_sayfa",
)

sidebar_proje_ozeti()

secilen_sayfa_kodu = next(
    kod
    for kod, ad in SAYFA_KODLARI.items()
    if ad == sayfa
)

if st.query_params.get("sayfa") != secilen_sayfa_kodu:
    st.query_params["sayfa"] = secilen_sayfa_kodu

if sayfa == "Genel Bakış":
    genel_bakis_sayfasi()

elif sayfa == "Yöntem Karşılaştırması":
    yontem_karsilastirma_sayfasi()

elif sayfa == "Model Performansları":
    model_karsilastirma_sayfasi()

elif sayfa == "Ensemble Analizi":
    ensemble_sayfasi()

else:
    gecmis_sinyal_sayfasi()

sayfa_altligi()
