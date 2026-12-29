"""
Aplikasi Simulasi Sistem Logistik - Antrean Bongkar Muat Truk (Discrete-Event Simulation)
Tugas Modul 14 - Simulasi Sistem Logistik menggunakan Python SimPy & Streamlit

Identitas Mahasiswa:
- Nama  : Rian Surya
- NIM   : 301240058
- Kelas : 5C (Teknik Informatika - Universitas Bale Bandung)
"""

import random
import simpy
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

# Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="Simulasi Sistem Logistik (SimPy) - Modul 14",
    page_icon="🚚",
    layout="wide",
)

# Parameter Default Sesuai Modul 14
DEFAULT_SEED = 42
DEFAULT_SIM_TIME = 1000.0          # Durasi simulasi (menit)
DEFAULT_MEAN_INTERARRIVAL = 10.0   # Rata-rata selang kedatangan truk (menit)
DEFAULT_SERVICE_MIN = 8.0          # Durasi bongkar muat minimum (menit)
DEFAULT_SERVICE_MAX = 16.0         # Durasi bongkar muat maksimum (menit)
MONITOR_INTERVAL = 5.0             # Interval pemantauan antrean (menit)


def run_logistics_simulation(
    num_docks: int = 1,
    sim_time: float = DEFAULT_SIM_TIME,
    mean_interarrival: float = DEFAULT_MEAN_INTERARRIVAL,
    service_min: float = DEFAULT_SERVICE_MIN,
    service_max: float = DEFAULT_SERVICE_MAX,
    random_seed: int = DEFAULT_SEED,
):
    """Menjalankan simulasi antrean bongkar muat truk berbasis SimPy."""
    random.seed(random_seed)
    np.random.seed(random_seed)

    env = simpy.Environment()
    loading_dock = simpy.Resource(env, capacity=num_docks)

    truck_records = []
    queue_history = []
    busy_time_accumulator = [0.0]

    def truck_process(truck_id: int):
        arrival_time = env.now
        with loading_dock.request() as req:
            yield req
            start_service = env.now
            wait_time = start_service - arrival_time

            service_duration = random.uniform(service_min, service_max)
            yield env.timeout(service_duration)

            end_service = env.now
            # Hitung waktu sibuk efektif dalam batas SIM_TIME
            effective_end = min(end_service, sim_time)
            effective_start = min(start_service, sim_time)
            busy_time_accumulator[0] += max(0.0, effective_end - effective_start)

            truck_records.append(
                {
                    "ID_Truk": f"TRK-{truck_id:03d}",
                    "Waktu_Datang": round(arrival_time, 2),
                    "Mulai_Bongkar": round(start_service, 2),
                    "Selesai_Bongkar": round(end_service, 2),
                    "Waktu_Tunggu": round(wait_time, 2),
                    "Durasi_Layanan": round(service_duration, 2),
                    "Total_Di_Sistem": round(end_service - arrival_time, 2),
                }
            )

    def truck_generator():
        truck_id = 0
        while True:
            interarrival = random.expovariate(1.0 / mean_interarrival)
            yield env.timeout(interarrival)
            truck_id += 1
            env.process(truck_process(truck_id))

    def queue_monitor():
        while True:
            queue_history.append(
                {
                    "Waktu": env.now,
                    "Panjang_Antrean": len(loading_dock.queue),
                    "Dock_Terpakai": loading_dock.count,
                }
            )
            yield env.timeout(MONITOR_INTERVAL)

    env.process(truck_generator())
    env.process(queue_monitor())
    env.run(until=sim_time)

    df_trucks = pd.DataFrame(truck_records)
    df_queue = pd.DataFrame(queue_history)

    total_capacity_time = num_docks * sim_time
    utilization = (busy_time_accumulator[0] / total_capacity_time) * 100.0 if total_capacity_time > 0 else 0.0

    metrics = {
        "Kapasitas_Dock": num_docks,
        "Total_Truk_Dilayani": len(df_trucks),
        "Rata_Waktu_Tunggu": round(df_trucks["Waktu_Tunggu"].mean(), 2) if not df_trucks.empty else 0.0,
        "Maks_Waktu_Tunggu": round(df_trucks["Waktu_Tunggu"].max(), 2) if not df_trucks.empty else 0.0,
        "Rata_Durasi_Layanan": round(df_trucks["Durasi_Layanan"].mean(), 2) if not df_trucks.empty else 0.0,
        "Rata_Panjang_Antrean": round(df_queue["Panjang_Antrean"].mean(), 2) if not df_queue.empty else 0.0,
        "Maks_Panjang_Antrean": int(df_queue["Panjang_Antrean"].max()) if not df_queue.empty else 0,
        "Utilisasi_Dock_Persen": round(utilization, 2),
    }

    return df_trucks, df_queue, metrics


def main():
    st.title("🚚 Simulasi Sistem Logistik: Antrean Bongkar Muat Truk")
    st.caption(
        "Tugas Modul 14 — Pemodelan Discrete-Event Simulation menggunakan Python SimPy | "
        "Rian Surya (NIM: 301240058 | Kelas 5C)"
    )

    # Sidebar Parameter Simulasi
    st.sidebar.header("⚙️ Parameter Simulasi")
    random_seed = st.sidebar.number_input("Random Seed", min_value=1, max_value=9999, value=DEFAULT_SEED, step=1)
    sim_time = st.sidebar.slider("Durasi Simulasi (menit)", min_value=200, max_value=3000, value=int(DEFAULT_SIM_TIME), step=100)
    mean_interarrival = st.sidebar.slider(
        "Rata-rata Selang Kedatangan Truk (menit)", min_value=2.0, max_value=30.0, value=DEFAULT_MEAN_INTERARRIVAL, step=0.5
    )
    service_min, service_max = st.sidebar.slider(
        "Rentang Durasi Bongkar Muat Uniform (menit)",
        min_value=2.0,
        max_value=30.0,
        value=(DEFAULT_SERVICE_MIN, DEFAULT_SERVICE_MAX),
        step=0.5,
    )
    selected_docks = st.sidebar.selectbox("Kapasitas Loading Dock (Simulasi Detail)", options=[1, 2, 3, 4], index=0)

    # Jalankan Simulasi Utama & Perbandingan Skenario 1 vs 2 Dock
    df_trucks_main, df_queue_main, metrics_main = run_logistics_simulation(
        num_docks=selected_docks,
        sim_time=float(sim_time),
        mean_interarrival=float(mean_interarrival),
        service_min=float(service_min),
        service_max=float(service_max),
        random_seed=int(random_seed),
    )

    _, df_queue_1, metrics_1 = run_logistics_simulation(
        num_docks=1,
        sim_time=float(sim_time),
        mean_interarrival=float(mean_interarrival),
        service_min=float(service_min),
        service_max=float(service_max),
        random_seed=int(random_seed),
    )
    _, df_queue_2, metrics_2 = run_logistics_simulation(
        num_docks=2,
        sim_time=float(sim_time),
        mean_interarrival=float(mean_interarrival),
        service_min=float(service_min),
        service_max=float(service_max),
        random_seed=int(random_seed),
    )

    # KPI Ringkas
    st.subheader(f"📊 Ringkasan Kinerja Sistem ({selected_docks} Loading Dock)")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Truk Dilayani", f"{metrics_main['Total_Truk_Dilayani']} truk")
    col2.metric("Rata-rata Waktu Tunggu", f"{metrics_main['Rata_Waktu_Tunggu']} mnt")
    col3.metric("Rata-rata Panjang Antrean", f"{metrics_main['Rata_Panjang_Antrean']} truk")
    col4.metric("Utilisasi Loading Dock", f"{metrics_main['Utilisasi_Dock_Persen']}%")

    st.divider()

    # Visualisasi Grafik
    st.subheader("📈 Visualisasi Dinamika Antrean & Distribusi Waktu Tunggu")
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))

    # Grafik 1: Panjang Antrean terhadap Waktu (Monitor tiap 5 menit)
    axes[0].plot(df_queue_main["Waktu"], df_queue_main["Panjang_Antrean"], color="#1f77b4", linewidth=1.6, label=f"{selected_docks} Dock")
    axes[0].fill_between(df_queue_main["Waktu"], df_queue_main["Panjang_Antrean"], color="#1f77b4", alpha=0.18)
    axes[0].set_title("Panjang Antrean Truk Sepanjang Waktu (Interval 5 Menit)")
    axes[0].set_xlabel("Waktu Simulasi (menit)")
    axes[0].set_ylabel("Jumlah Truk Mengantre")
    axes[0].grid(True, linestyle="--", alpha=0.4)
    axes[0].legend()

    # Grafik 2: Histogram Waktu Tunggu Truk
    if not df_trucks_main.empty:
        axes[1].hist(df_trucks_main["Waktu_Tunggu"], bins=15, color="#2ca02c", edgecolor="white", alpha=0.85)
        axes[1].axvline(
            metrics_main["Rata_Waktu_Tunggu"],
            color="#d62728",
            linestyle="--",
            linewidth=1.5,
            label=f"Rata-rata: {metrics_main['Rata_Waktu_Tunggu']} mnt",
        )
    axes[1].set_title("Distribusi Waktu Tunggu Truk")
    axes[1].set_xlabel("Waktu Tunggu (menit)")
    axes[1].set_ylabel("Frekuensi Truk")
    axes[1].grid(True, linestyle="--", alpha=0.4)
    axes[1].legend()

    plt.tight_layout()
    st.pyplot(fig)

    st.divider()

    # Perbandingan Skenario 1 Dock vs 2 Dock
    st.subheader("⚖️ Perbandingan Skenario: 1 Loading Dock vs 2 Loading Dock")
    df_compare = pd.DataFrame([metrics_1, metrics_2])
    df_compare["Skenario"] = ["Skenario 1 (1 Loading Dock)", "Skenario 2 (2 Loading Dock)"]
    cols_order = [
        "Skenario",
        "Total_Truk_Dilayani",
        "Rata_Waktu_Tunggu",
        "Maks_Waktu_Tunggu",
        "Rata_Panjang_Antrean",
        "Maks_Panjang_Antrean",
        "Utilisasi_Dock_Persen",
    ]
    st.dataframe(df_compare[cols_order], use_container_width=True, hide_index=True)

    fig_cmp, ax_cmp = plt.subplots(figsize=(11, 3.8))
    ax_cmp.plot(df_queue_1["Waktu"], df_queue_1["Panjang_Antrean"], label="1 Loading Dock", color="#d62728", linewidth=1.6)
    ax_cmp.plot(df_queue_2["Waktu"], df_queue_2["Panjang_Antrean"], label="2 Loading Dock", color="#2ca02c", linewidth=1.6)
    ax_cmp.set_title("Perbandingan Panjang Antrean: 1 Dock vs 2 Dock")
    ax_cmp.set_xlabel("Waktu Simulasi (menit)")
    ax_cmp.set_ylabel("Panjang Antrean (truk)")
    ax_cmp.grid(True, linestyle="--", alpha=0.4)
    ax_cmp.legend()
    plt.tight_layout()
    st.pyplot(fig_cmp)

    # Log Data Simulasi & Ekspor CSV
    with st.expander("📋 Lihat Log Detail Aktivitas Truk"):
        st.dataframe(df_trucks_main, use_container_width=True, hide_index=True)
        csv_data = df_trucks_main.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Unduh Log Simulasi (CSV)",
            data=csv_data,
            file_name=f"hasil_simulasi_logistik_{selected_docks}_dock.csv",
            mime="text/csv",
        )


if __name__ == "__main__":
    main()
