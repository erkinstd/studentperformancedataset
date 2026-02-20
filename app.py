import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Teslimat Performans Pivotu", layout="wide")
st.title("⏱️ Teslimat Süresi Analizi ve Pivot Ekranı")

st.sidebar.header("📁 Veri Yükleme")
uploaded_file = st.sidebar.file_uploader(
    "Lütfen Lojistik Verinizi (Excel) Yükleyin", type=["xlsx"]
)

if uploaded_file is not None:
    df = pd.read_excel(uploaded_file)
    df.columns = df.columns.str.strip()

    col_cikis = "Order Date"
    col_teslim = "Customer Delivery Date"

    df[col_cikis] = pd.to_datetime(
        df[col_cikis], format="mixed", dayfirst=True, errors="coerce"
    )
    df[col_teslim] = pd.to_datetime(
        df[col_teslim], format="mixed", dayfirst=True, errors="coerce"
    )

    df = df.dropna(subset=[col_cikis, col_teslim]).copy()

    df["Ay No"] = df[col_cikis].dt.month

    gunler = {
        0: "Pazartesi",
        1: "Salı",
        2: "Çarşamba",
        3: "Perşembe",
        4: "Cuma",
        5: "Cumartesi",
        6: "Pazar",
    }
    df["Çıkış Günü"] = df[col_cikis].dt.dayofweek.map(gunler)
    df["Teslim Günü"] = df[col_teslim].dt.dayofweek.map(gunler)

    df["Teslim Süresi"] = (
        df[col_teslim].dt.normalize() - df[col_cikis].dt.normalize()
    ).dt.days

    def sure_hesapla(row):
        cikis_idx = row[col_cikis].dayofweek
        teslim_idx = row[col_teslim].dayofweek
        sure = row["Teslim Süresi"]

        if sure < 0:
            return "Hatalı Tarih", 0

        araya_pazar_girmis = False
        if sure > 0:
            for d in range(1, int(sure) + 1):
                if (cikis_idx + d) % 7 == 6:
                    araya_pazar_girmis = True
                    break

        duzeltilmis_sure = sure - 1 if araya_pazar_girmis else sure

        if araya_pazar_girmis:
            aciklama = "Araya Hafta Sonu Girmiş"
        elif cikis_idx < 5 and teslim_idx == 5:
            aciklama = "Hafta İçi Çıkış, Cumartesi Teslim"
        elif cikis_idx < 5 and teslim_idx < 5:
            aciklama = "Hafta İçi Çıkış, Hafta İçi Teslim"
        else:
            aciklama = "Diğer"

        return aciklama, duzeltilmis_sure

    df[["Açıklaması", "Düzeltilmiş Teslim Süresi"]] = df.apply(
        sure_hesapla, axis=1, result_type="expand"
    )

    bolge_haritasi = {
        "Marmara": [
            "İSTANBUL",
            "BURSA",
            "KOCAELİ",
            "SAKARYA",
            "TEKİRDAĞ",
            "EDİRNE",
            "BALIKESİR",
            "ÇANAKKALE",
            "YALOVA",
            "KIRKLARELİ",
            "BİLECİK",
        ],
        "Ege": [
            "İZMİR",
            "MANİSA",
            "AYDIN",
            "DENİZLİ",
            "MUĞLA",
            "AFYONKARAHİSAR",
            "KÜTAHYA",
            "UŞAK",
        ],
        "İç Anadolu": [
            "ANKARA",
            "KONYA",
            "KAYSERİ",
            "ESKİŞEHİR",
            "SİVAS",
            "KIRIKKALE",
            "AKSARAY",
            "KARAMAN",
            "KIRŞEHİR",
            "NİĞDE",
            "NEVŞEHİR",
            "YOZGAT",
            "ÇANKIRI",
        ],
        "Akdeniz": [
            "ADANA",
            "ANTALYA",
            "MERSİN",
            "HATAY",
            "KAHRAMANMARAŞ",
            "OSMANİYE",
            "ISPARTA",
            "BURDUR",
        ],
        "Karadeniz": [
            "SAMSUN",
            "TRABZON",
            "ORDU",
            "TOKAT",
            "ZONGULDAK",
            "ÇORUM",
            "GİRESUN",
            "RİZE",
            "AMASYA",
            "ARTVİN",
            "KASTAMONU",
            "SİNOP",
            "BARTIN",
            "KARABÜK",
            "BOLU",
            "DÜZCE",
            "BAYBURT",
            "GÜMÜŞHANE",
        ],
        "Doğu Anadolu": [
            "ERZURUM",
            "MALATYA",
            "VAN",
            "ELAZIĞ",
            "AĞRI",
            "MUŞ",
            "BİTLİS",
            "KARS",
            "BİNGÖL",
            "HAKKARİ",
            "IĞDIR",
            "ERZİNCAN",
            "ARDAHAN",
            "TUNCELİ",
        ],
        "Güneydoğu Anadolu": [
            "GAZİANTEP",
            "ŞANLIURFA",
            "DİYARBAKIR",
            "MARDİN",
            "BATMAN",
            "ADIYAMAN",
            "SİİRT",
            "ŞIRNAK",
            "KİLİS",
        ],
    }

    def bolge_bul(sehir):
        sehir = str(sehir).upper().strip()
        for bolge, sehirler in bolge_haritasi.items():
            if sehir in sehirler:
                return bolge
        return "Bilinmeyen Bölge"

    df["Coğrafi Bölge"] = df["Unloading City"].apply(bolge_bul)

    st.sidebar.header("📌 Filtreler")

    bolgeler = st.sidebar.multiselect(
        "Coğrafi Bölge",
        options=df["Coğrafi Bölge"].unique(),
        default=df["Coğrafi Bölge"].unique(),
    )
    sehirler = st.sidebar.multiselect(
        "Unloading City",
        options=df[df["Coğrafi Bölge"].isin(bolgeler)]["Unloading City"].unique(),
    )

    if not sehirler:
        gecerli_sehirler = df[df["Coğrafi Bölge"].isin(bolgeler)][
            "Unloading City"
        ].unique()
    else:
        gecerli_sehirler = sehirler

    firmalar = st.sidebar.multiselect(
        "Buyer Company (Müşteri)",
        options=df[df["Unloading City"].isin(gecerli_sehirler)][
            "Buyer Company"
        ].unique(),
    )

    mask = df["Coğrafi Bölge"].isin(bolgeler)
    if sehirler:
        mask &= df["Unloading City"].isin(sehirler)
    if firmalar:
        mask &= df["Buyer Company"].isin(firmalar)

    df_filtered = df[mask]

    st.markdown("### 📈 Genel Performans Özeti")

    if not df_filtered.empty:
        col1, col2 = st.columns(2)

        genel_ort_normal = df_filtered["Teslim Süresi"].mean()
        genel_ort_duzeltilmis = df_filtered["Düzeltilmiş Teslim Süresi"].mean()

        col1.metric(
            label="Genel Ortalama Teslim Süresi", value=f"{genel_ort_normal:.2f} Gün"
        )
        col2.metric(
            label="Düzeltilmiş Genel Ortalama", value=f"{genel_ort_duzeltilmis:.2f} Gün"
        )
    else:
        st.warning("Hesaplama yapılacak veri bulunamadı.")

    st.markdown("---")

    st.markdown("### 📋 Satır Bazlı Teslimat Süreleri (Sipariş Detayı)")

    gosterilecek_sutunlar = [
        "Ay No",
        "Dispatch Number",
        "Buyer Company",
        "Coğrafi Bölge",
        "Unloading City",
        col_cikis,
        "Çıkış Günü",
        col_teslim,
        "Teslim Günü",
        "Teslim Süresi",
        "Açıklaması",
        "Düzeltilmiş Teslim Süresi",
    ]
    st.dataframe(df_filtered[gosterilecek_sutunlar], use_container_width=True)

    st.markdown("---")

    st.markdown("### 📊 Pivot Tablo: Kategorilere Göre Ortalama Teslim Süreleri")

    if not df_filtered.empty:
        pivot_df = pd.pivot_table(
            df_filtered,
            values=[
                "Teslim Süresi",
                "Düzeltilmiş Teslim Süresi",
            ],
            index=["Coğrafi Bölge", "Unloading City", "Buyer Company"],
            columns=["Açıklaması"],
            aggfunc="mean",
        ).round(3)

        pivot_df = pivot_df.rename(
            columns={
                "Teslim Süresi": "Normal Ortalama",
                "Düzeltilmiş Teslim Süresi": "Düzeltilmiş Ortalama",
            }
        )

        pivot_df = pivot_df.fillna("-")

        st.dataframe(pivot_df, use_container_width=True)
    else:
        st.warning("Seçtiğiniz filtrelere uygun veri bulunamadı.")

else:
    st.info("👈 Lütfen sol menüden Excel dosyasını yükleyin.")
