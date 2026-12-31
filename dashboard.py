import streamlit as st
import random
import pandas as pd
from datetime import datetime
from zoneinfo import ZoneInfo
from collections import deque
from io import BytesIO
from supabase import create_client

# Page configuration must be the first Streamlit command.
st.set_page_config(
    page_title="IMM - Industrial Machine Monitoring",
    page_icon="⚙️",
    layout="wide"
)

st.markdown("""
<style>
.stButton > button {
    background-color: #FFD600 !important;
    color: #000000 !important;
    border: 1px solid #FFD600 !important;
    font-weight: bold !important;
}

.stButton > button p {
    color: #000000 !important;
}

.stButton > button:hover {
    background-color: #F07818 !important;
    color: #000000 !important;
}

.stDownloadButton > button {
    color: #000000 !important;
    font-weight: bold !important;
}
/* Save Settings and Download buttons */
.stButton button,
.stDownloadButton button {
    color: #000000 !important;
    font-weight: bold !important;
}

.stButton button p,
.stDownloadButton button p {
    color: #000000 !important;
}
/* Force all Streamlit buttons to have black text */
.stButton button,
.stButton button *,
button[kind="primary"],
button[kind="primary"] *,
button[kind="secondary"],
button[kind="secondary"] * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    font-weight: bold !important;
}
/* SAVE SETTINGS button */
.stFormSubmitButton button {
    background-color: #FFD600 !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    font-weight: bold !important;
    border: 1px solid #FFD600 !important;
}

.stFormSubmitButton button p {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
</style>
""", unsafe_allow_html=True)

INDIA_TZ = ZoneInfo("Asia/Kolkata")


# ---------------- SUPABASE CONNECTION ----------------

SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


# ---------------- MACHINE DATABASE ----------------

def load_machines():
    response = (
        supabase.table("machines")
        .select("*")
        .eq("is_active", True)
        .order("machine_name")
        .execute()
    )
    return response.data or []


def load_machine_parameters(machine_id):
    response = (
        supabase.table("machine_parameters")
        .select("*")
        .eq("machine_id", machine_id)
        .eq("is_enabled", True)
        .order("parameter_name")
        .execute()
    )
    return response.data or []


try:
    machines = load_machines()
except Exception as exc:
    st.error(f"Machine database connection failed: {exc}")
    st.stop()

if not machines:
    st.error("No active machines registered in Supabase.")
    st.stop()


# ---------------- MACHINE SELECTION ----------------

machine_codes = [m["machine_code"] for m in machines]

selected_code = st.sidebar.selectbox(
    "🏭 SELECT MACHINE",
    machine_codes,
    format_func=lambda code: next(
        f'{m["machine_name"]} ({m["machine_code"]})'
        for m in machines
        if m["machine_code"] == code
    ),
    key="machine_selection"
)

selected_machine = next(
    m for m in machines
    if m["machine_code"] == selected_code
)

MACHINE_ID = selected_machine["id"]
MACHINE_NAME = selected_machine["machine_name"]
CONTROLLER_BRAND = selected_machine["controller_brand"]
CONTROLLER_MODEL = selected_machine["controller_model"]

# Keep this variable for compatibility with existing dashboard sections.
controller = CONTROLLER_BRAND

try:
    machine_parameters = load_machine_parameters(MACHINE_ID)
except Exception as exc:
    st.error(f"Parameter loading failed: {exc}")
    st.stop()


# ---------------- CONTROLLER BRANDING ----------------

if controller == "B&R":
    brand_color = "#F07818"
    brand_soft = "rgba(240, 120, 24, 0.13)"
    brand_name = "B&R INDUSTRIAL CONTROLLER"
else:
    brand_color = "#F2D500"
    brand_soft = "rgba(242, 213, 0, 0.13)"
    brand_name = "FANUC INDUSTRIAL CONTROLLER"


st.markdown(
    f"""
    <style>
    .stApp {{
        background: linear-gradient(
            180deg, #101820 0%, #111827 42%, #0b1220 100%
        );
    }}
    [data-testid="stSidebar"] {{
        background: #0b111a;
        border-right: 1px solid #263445;
    }}
    [data-testid="stMetric"] {{
        background: #172231;
        border: 1px solid #2c3b4d;
        border-left: 4px solid {brand_color};
        padding: 14px 16px;
        border-radius: 12px;
    }}
    [data-testid="stMetricLabel"] p {{
        color: #b8c5d3 !important;
        font-weight: 650;
    }}
    [data-testid="stMetricValue"] {{
        color: #f7fafc !important;
    }}
    .imm-controller-card {{
        background: linear-gradient(
            120deg, {brand_soft}, rgba(18, 29, 43, .96)
        );
        border: 1px solid {brand_color};
        border-left: 7px solid {brand_color};
        padding: 20px 24px;
        border-radius: 15px;
        margin: 8px 0 18px 0;
    }}
    .imm-controller-kicker {{
        color: #aebdca;
        font-size: 12px;
        letter-spacing: 2px;
        font-weight: 700;
    }}
    .imm-controller-name {{
        color: #ffffff;
        font-size: 27px;
        font-weight: 850;
        margin-top: 4px;
    }}
    .imm-controller-state {{
        color: {brand_color};
        font-size: 13px;
        font-weight: 800;
        margin-top: 5px;
    }}
    html, body, .stApp {{
        color: #F4F7FB !important;
    }}
    .stApp h1, .stApp h2, .stApp h3,
    .stApp p, .stApp label {{
        color: #F4F7FB !important;
    }}
    .stApp input, .stApp textarea {{
        color: #17212B !important;
    }}
    .stApp [data-baseweb="select"] * {{
        color: #17212B !important;
    }}
    .stApp button {{
        color: #17212B !important;
        font-weight: 700;
    }}
    .stApp .block-container {{
        padding-top: 2.25rem !important;
        padding-bottom: 3rem !important;
    }}
    </style>

    <div class="imm-controller-card">
        <div class="imm-controller-kicker">
            IMM | SELECTED MACHINE
        </div>
        <div class="imm-controller-name">{MACHINE_NAME}</div>
        <div class="imm-controller-state">
            ● {CONTROLLER_BRAND} | {CONTROLLER_MODEL}
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.markdown(
    f"""
    <div style="padding:12px;border:1px solid {brand_color};
    border-radius:10px;background:{brand_soft};">
        <div style="font-size:11px;">ACTIVE MACHINE</div>
        <div style="font-size:20px;font-weight:800;color:{brand_color};">
            {MACHINE_NAME}
        </div>
        <div>{CONTROLLER_BRAND} | {CONTROLLER_MODEL}</div>
    </div>
    """,
    unsafe_allow_html=True
)

st.subheader("🏭 SMART FACTORY | REAL-TIME MACHINE MONITORING")

st.title("⚙️ INDUSTRIAL MACHINE MONITORING (IMM)")


# ---------------- MACHINE PARAMETER MONITORING ----------------

st.divider()
st.header(f"📡 {MACHINE_NAME} - MACHINE PARAMETERS")

try:
    history_response = (
        supabase.table("parameter_history")
        .select(
            "parameter_code, parameter_value, text_value, "
            "json_value, recorded_at"
        )
        .eq("machine_id", MACHINE_ID)
        .order("recorded_at", desc=True)
        .limit(500)
        .execute()
    )

    history_rows = history_response.data or []

    # Latest reading for each parameter
    latest_readings = {}

    for row in history_rows:
        code = row["parameter_code"]

        if code not in latest_readings:
            value = row.get("json_value")

            if value is None:
                value = row.get("text_value")

            if value is None:
                value = row.get("parameter_value")

            latest_readings[code] = {
                "value": value,
                "time": row.get("recorded_at")
            }

    if not machine_parameters:
        st.warning("No enabled parameters found for this machine.")

    else:
        parameter_columns = st.columns(3)

        for index, parameter in enumerate(machine_parameters):
            code = parameter["parameter_code"]
            name = parameter["parameter_name"]
            unit = parameter.get("unit") or ""

            reading = latest_readings.get(code)

            with parameter_columns[index % 3]:
                if reading is None:
                    st.metric(name, "Awaiting data")
                    st.caption(f"{code} | No recorded reading")
                else:
                    value = reading["value"]

                    if value is None:
                        display_value = "No value"
                    else:
                        display_value = f"{value} {unit}".strip()

                    st.metric(name, display_value)
                    st.caption(
                        f"{code} | Last update: {reading['time']}"
                    )

except Exception as exc:
    st.error(f"Parameter history loading failed: {exc}")

# ---------------- SESSION STATE ----------------
defaults = {
    "history": deque(maxlen=100),
    "alarm_history": [],
    "limits": {
        "voltage_low": 380.0,
        "voltage_high": 420.0,
        "current_low": 5.0,
        "current_high": 20.0,
        "temperature_high": 70.0,
        "rpm_low": 500,
        "rpm_high": 1500
    },
    "admin_logged": False,
    "uptime_seconds": 0.0,
    "downtime_seconds": 0.0,
    "last_status_time": None,
    "previous_status": None,
    "total_production": 0,
    "good_products": 0,
    "rejected_products": 0,
    "shift_counts": {
        "A": {"total": 0, "good": 0, "rejected": 0},
        "B": {"total": 0, "good": 0, "rejected": 0},
        "C": {"total": 0, "good": 0, "rejected": 0}
    },
    "selected_shift": "A",
    "shift_times": {
        "A": {"start": "06:00", "end": "14:00"},
        "B": {"start": "14:00", "end": "22:00"},
        "C": {"start": "22:00", "end": "06:00"}
    },
    "shift_handover_history": [],
    "previous_shift": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        # Use fresh mutable containers rather than sharing the defaults.
        if isinstance(value, dict):
            st.session_state[key] = value.copy()
        elif isinstance(value, list):
            st.session_state[key] = value.copy()
        elif isinstance(value, deque):
            st.session_state[key] = deque(maxlen=value.maxlen)
        else:
            st.session_state[key] = value


def read_machine_state():
    """Read the single shared row from Supabase."""
    response = (
        supabase.table("machine_state")
        .select("*")
        .eq("id", 1)
        .execute()
    )
    if not response.data:
        raise RuntimeError("machine_state table has no row with id = 1")
    return response.data[0]


def read_shift_settings():
    response = (
        supabase.table("shift_settings")
        .select("*")
        .eq("id", 1)
        .execute()
    )

    if not response.data:
        raise RuntimeError("Shift settings row not found.")

    row = response.data[0]

    return {
        "A": {
            "start": str(row["shift_a_start"])[:5],
            "end": str(row["shift_a_end"])[:5]
        },
        "B": {
            "start": str(row["shift_b_start"])[:5],
            "end": str(row["shift_b_end"])[:5]
        },
        "C": {
            "start": str(row["shift_c_start"])[:5],
            "end": str(row["shift_c_end"])[:5]
        }
    }


def apply_shift_settings(times):
    st.session_state.shift_times = times


def apply_shared_state(row):
    """Copy shared database counters into this user's Streamlit session."""
    st.session_state.total_production = int(row.get("total_production") or 0)
    st.session_state.good_products = int(row.get("good_products") or 0)
    st.session_state.rejected_products = int(row.get("rejected_products") or 0)

    counts = row.get("shift_counts") or {}
    for shift in ("A", "B", "C"):
        values = counts.get(shift) or {}
        st.session_state.shift_counts[shift] = {
            "total": int(values.get("total") or 0),
            "good": int(values.get("good") or 0),
            "rejected": int(values.get("rejected") or 0)
        }


def reset_shared_counters():
    """Reset the shared database row, not only the current browser session."""
    zero_counts = {
        "A": {"total": 0, "good": 0, "rejected": 0},
        "B": {"total": 0, "good": 0, "rejected": 0},
        "C": {"total": 0, "good": 0, "rejected": 0}
    }
    (
        supabase.table("machine_state")
        .update({
            "total_production": 0,
            "good_products": 0,
            "rejected_products": 0,
            "shift_counts": zero_counts,
            "updated_at": datetime.now().astimezone().isoformat()
        })
        .eq("id", 1)
        .execute()
    )
    apply_shared_state(read_machine_state())


# Load shared shift timings from Supabase
try:
    shared_shift_times = read_shift_settings()
    apply_shift_settings(shared_shift_times)
except Exception as exc:
    st.warning(f"Shift timing sync failed: {exc}")

# ---------------- ADMIN LOGIN / SETTINGS ----------------
st.sidebar.header("ADMIN LOGIN")

if not st.session_state.admin_logged:
    password = st.sidebar.text_input("Admin Password", type="password")
    if st.sidebar.button("Login"):
        if password == "admin1234":
            st.session_state.admin_logged = True
            st.rerun()
        else:
            st.sidebar.error("Wrong Password")
else:
    # st.sidebar.success("Admin Logged In")
    st.sidebar.markdown("""
<div style="
    background-color: #111111;
    color: #FFD600;
    padding: 12px;
    border: 2px solid #FFD600;
    border-radius: 8px;
    font-weight: bold;
    text-align: center;
">
    ADMIN LOGGED IN
</div>
""", unsafe_allow_html=True)

    st.sidebar.subheader("EDIT SHIFT TIMING")

    with st.sidebar.form("shift_timing_form"):
        shift_a_start = st.text_input(
            "Shift A Start (HH:MM)",
            value=st.session_state.shift_times["A"]["start"]
        )
        shift_a_end = st.text_input(
            "Shift A End (HH:MM)",
            value=st.session_state.shift_times["A"]["end"]
        )
        shift_b_start = st.text_input(
            "Shift B Start (HH:MM)",
            value=st.session_state.shift_times["B"]["start"]
        )
        shift_b_end = st.text_input(
            "Shift B End (HH:MM)",
            value=st.session_state.shift_times["B"]["end"]
        )
        shift_c_start = st.text_input(
            "Shift C Start (HH:MM)",
            value=st.session_state.shift_times["C"]["start"]
        )
        shift_c_end = st.text_input(
            "Shift C End (HH:MM)",
            value=st.session_state.shift_times["C"]["end"]
        )

        if st.form_submit_button("SAVE SHIFT TIMING"):
            import re

            new_times = {
                "A": {"start": shift_a_start, "end": shift_a_end},
                "B": {"start": shift_b_start, "end": shift_b_end},
                "C": {"start": shift_c_start, "end": shift_c_end}
            }

            valid_format = all(
                re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", new_times[s][k])
                for s in ("A", "B", "C")
                for k in ("start", "end")
            )

            if not valid_format:
                st.sidebar.error("Invalid time. Use HH:MM format.")

            else:
                durations = []

                for shift in ("A", "B", "C"):
                    start = int(new_times[shift]["start"][:2]) * \
                        60 + int(new_times[shift]["start"][3:])
                    end = int(new_times[shift]["end"][:2]) * \
                        60 + int(new_times[shift]["end"][3:])
                    durations.append((end - start) % 1440)

                if (
                    any(duration == 0 for duration in durations)
                    or sum(durations) != 1440
                ):
                    st.sidebar.error(
                        "Invalid timing. Shifts must cover 24 hours."
                    )

                else:
                    try:
                        supabase.table("shift_settings").update({
                            "shift_a_start": new_times["A"]["start"],
                            "shift_a_end": new_times["A"]["end"],
                            "shift_b_start": new_times["B"]["start"],
                            "shift_b_end": new_times["B"]["end"],
                            "shift_c_start": new_times["C"]["start"],
                            "shift_c_end": new_times["C"]["end"],
                            "updated_at": datetime.now().isoformat()
                        }).eq("id", 1).execute()

                        st.session_state.shift_times = new_times

                        st.sidebar.success(
                            "Shift timing saved to shared database!"
                        )

                    except Exception as exc:
                        st.sidebar.error(
                            f"Database save failed: {exc}"
                        )
    st.sidebar.subheader("Production Reset")
    confirm_reset = st.sidebar.checkbox("I confirm Production Reset")
    if st.sidebar.button("RESET PRODUCTION COUNTERS"):
        if not confirm_reset:
            st.sidebar.warning("Please confirm reset first.")
        else:
            try:
                reset_shared_counters()
                st.sidebar.success("Shared production counters reset.")
                st.rerun()
            except Exception as exc:
                st.sidebar.error(f"Database reset failed: {exc}")

    if st.sidebar.button("Logout"):
        st.session_state.admin_logged = False
        st.rerun()

    with st.sidebar.form("alarm_settings"):
        st.subheader("Alarm Settings")
        limits = st.session_state.limits
        voltage_low = st.number_input(
            "Voltage Low", value=float(limits["voltage_low"]))
        voltage_high = st.number_input(
            "Voltage High", value=float(limits["voltage_high"]))
        current_low = st.number_input(
            "Current Low", value=float(limits["current_low"]))
        current_high = st.number_input(
            "Current High", value=float(limits["current_high"]))
        temperature_high = st.number_input(
            "Temperature High", value=float(limits["temperature_high"]))
        rpm_low = st.number_input("RPM Low", value=int(limits["rpm_low"]))
        rpm_high = st.number_input("RPM High", value=int(limits["rpm_high"]))

        if st.form_submit_button("Save Settings"):
            if voltage_low >= voltage_high or current_low >= current_high or rpm_low >= rpm_high:
                st.error("Low limit must be below high limit.")
            else:
                st.session_state.limits = {
                    "voltage_low": voltage_low,
                    "voltage_high": voltage_high,
                    "current_low": current_low,
                    "current_high": current_high,
                    "temperature_high": temperature_high,
                    "rpm_low": rpm_low,
                    "rpm_high": rpm_high
                }
                st.success("Settings saved for this session.")

# ---------------- GRAPH HELPER ----------------


def show_graph(parameter, upper_limit, unit):
    st.markdown(f"### 📈 {parameter.upper()} TREND")
    graph_type = st.selectbox(
        f"View {parameter} as",
        ["Line", "Bar", "Pie"],
        key=f"{parameter}_graph_type",
        label_visibility="collapsed"
    )

    df = pd.DataFrame(list(st.session_state.history))
    if df.empty or parameter not in df.columns:
        st.info("Waiting for machine data...")
        return

    chart_df = df[["Time", parameter]].tail(30).copy()
    chart_df[parameter] = pd.to_numeric(chart_df[parameter], errors="coerce")
    chart_df = chart_df.dropna()
    if chart_df.empty:
        st.info("Waiting for valid machine samples...")
        return

    latest_value = float(chart_df.iloc[-1][parameter])
    if graph_type == "Line":
        st.line_chart(chart_df, x="Time", y=parameter, height=245)
        st.caption(
            f"Latest: {latest_value:.2f} {unit}  |  Samples: {len(chart_df)}")
    elif graph_type == "Bar":
        st.bar_chart(chart_df, x="Time", y=parameter, height=245)
        st.caption(
            f"Latest: {latest_value:.2f} {unit}  |  Samples: {len(chart_df)}")
    else:
        remaining = max(0.0, float(upper_limit) - max(0.0, latest_value))
        pie_data = pd.DataFrame({
            "Part": ["Current", "Remaining to limit"],
            "Value": [max(0.0, latest_value), remaining]
        })
        if latest_value > upper_limit:
            st.warning(f"Above upper limit: {upper_limit} {unit}")
        st.vega_lite_chart(
            pie_data,
            {
                "mark": {"type": "arc", "innerRadius": 62, "stroke": "#111827", "strokeWidth": 2},
                "encoding": {
                    "theta": {"field": "Value", "type": "quantitative"},
                    "color": {"field": "Part", "type": "nominal",
                              "scale": {"range": [brand_color, "#405064"]}},
                    "tooltip": [
                        {"field": "Part", "type": "nominal"},
                        {"field": "Value", "type": "quantitative"}
                    ]
                },
                "view": {"stroke": None}
            },
            use_container_width=True
        )
        st.caption(
            f"Current: {latest_value:.2f} {unit}  |  Reference upper limit: {upper_limit} {unit}")


# ---------------- LIVE DASHBOARD ----------------
st.subheader("🖥️ LIVE MACHINE DASHBOARD")


@st.fragment(run_every="3s")
def live_dashboard():
    # ---------------- SHIFT SYNCHRONIZATION ----------------
    try:
        shared_shift_times = read_shift_settings()
        apply_shift_settings(shared_shift_times)
    except Exception as exc:
        st.error(f"Shift timing sync failed: {exc}")
        return

    current_time_text = datetime.now(INDIA_TZ).strftime("%H:%M")

    def time_to_minutes(value):
        hour, minute = map(int, value.split(":"))
        return hour * 60 + minute

    now_minutes = time_to_minutes(current_time_text)
    automatic_shift = "C"

    for shift, timing in st.session_state.shift_times.items():
        start = time_to_minutes(timing["start"])
        end = time_to_minutes(timing["end"])

        if start < end:
            if start <= now_minutes < end:
                automatic_shift = shift
        else:
            if now_minutes >= start or now_minutes < end:
                automatic_shift = shift

    st.session_state.selected_shift = automatic_shift
    current_shift = automatic_shift

    # ---------------- SHARED PRODUCTION DATA ----------------
    try:
        shared_row = read_machine_state()
        apply_shared_state(shared_row)
        st.caption(
            f"Production database sync: "
            f"{shared_row.get('updated_at', 'available')}"
        )
    except Exception as exc:
        st.error(f"Could not read shared production data: {exc}")
        return

    st.subheader("🏭 AUTOMATIC SHIFT MANAGEMENT")
    # st.success(f"CURRENT SHIFT: {automatic_shift}")
    st.markdown(
        f"""
    <div style="
        background-color: #111111;
        color: #FFD600;
        padding: 14px;
        border: 2px solid #FFD600;
        border-radius: 8px;
        font-size: 22px;
        font-weight: bold;
        text-align: center;
    ">
        CURRENT SHIFT: {automatic_shift}
    </div>
    """,
        unsafe_allow_html=True
    )

    # Keep existing admin production test unchanged.
    if st.session_state.get("admin_logged", False):
        st.subheader("ADMIN - PRODUCTION TEST")

        if st.button("TEST PRODUCTION PULSE"):
            try:
                supabase.rpc(
                    "record_production",
                    {
                        "p_shift": current_shift,
                        "p_produced": 1,
                        "p_good": 1,
                        "p_rejected": 0
                    }
                ).execute()

                st.success("Production event recorded.")
                apply_shared_state(read_machine_state())

            except Exception as exc:
                st.error(f"Production event failed: {exc}")

    # ---------------- REAL MACHINE PARAMETER DATA ----------------
    st.divider()
    st.subheader(f"📡 {MACHINE_NAME} - LIVE MACHINE PARAMETERS")

    # ---------------- TEST MACHINE DATA BUTTON ----------------
    if st.session_state.get("admin_logged", False):
        if st.button(
            "🧪 TEST MACHINE DATA",
            key=f"test_machine_data_{selected_code}"
        ):
            try:
                sample_values = {
                    "CURRENT": 12.5,
                    "MACHINE_STATUS": "RUNNING",
                    "PRODUCTION": 1250,
                    "RPM": 1200,
                    "TEMPERATURE": 48.5,
                    "VOLTAGE": 400.0,
                    "CNC_ALARM": "NO ALARM",
                    "CNC_STATUS": "READY",
                    "CYCLE_TIME": 45.5,
                    "FEED_RATE": 250.0,
                    "OPERATING_MODE": "AUTO",
                    "PART_COUNT": 1250,
                    "PROGRAM_NUMBER": "O1234",
                    "SPINDLE_LOAD": 45.0,
                    "SPINDLE_RPM": 1800,
                    "X_LOAD": 12.0,
                    "X_POSITION": 125.5,
                    "Y_LOAD": 10.0,
                    "Y_POSITION": 80.5,
                    "Z_LOAD": 15.0,
                    "Z_POSITION": 45.5
                }

                test_rows = []

                for parameter in machine_parameters:
                    code = parameter["parameter_code"]

                    if code not in sample_values:
                        continue

                    value = sample_values[code]

                    row = {
                        "machine_id": MACHINE_ID,
                        "parameter_id": parameter["id"],
                        "parameter_code": code,
                        "recorded_at": datetime.now(
                            INDIA_TZ
                        ).isoformat()
                    }

                    if isinstance(value, (int, float)):
                        row["parameter_value"] = float(value)
                    else:
                        row["text_value"] = str(value)

                    test_rows.append(row)

                st.write("TEST: Button clicked")
                st.write("Machine:", MACHINE_NAME)
                st.write("Machine ID:", MACHINE_ID)
                st.write("Records prepared:", len(test_rows))

                if not test_rows:
                    st.error("No matching parameter records found.")

                else:
                    result = (
                        supabase.table("parameter_history")
                        .insert(test_rows)
                        .select("id, parameter_code, recorded_at")
                        .execute()
                    )

                    st.write("INSERT RESPONSE:")
                    st.json(result.data or [])

                    if result.data:
                        st.success(
                            f"SUCCESS: {len(result.data)} records saved."
                        )
                        st.rerun()
                    else:
                        st.warning("Insert returned no records.")

            except Exception as exc:
                st.error("DATABASE INSERT ERROR:")
                st.exception(exc)

    latest_readings = {}
    graph_rows = {}

    for row in history_rows:
        code = row.get("parameter_code")

        if not code:
            continue

        value = row.get("json_value")

        if value is None:
            value = row.get("text_value")

        if value is None:
            value = row.get("parameter_value")

        if code not in latest_readings:
            latest_readings[code] = {
                "value": value,
                "time": row.get("recorded_at")
            }

        # Keep numeric readings for parameter trend graphs.
        numeric_value = row.get("parameter_value")

        if numeric_value is not None:
            try:
                graph_rows.setdefault(code, []).append({
                    "Time": row.get("recorded_at"),
                    "Value": float(numeric_value)
                })
            except (TypeError, ValueError):
                pass

    # ---------------- MACHINE STATUS ----------------
    status_codes = ["MACHINE_STATUS", "CNC_STATUS"]
    machine_status = None

    for code in status_codes:
        reading = latest_readings.get(code)
        if reading and reading["value"] is not None:
            machine_status = reading["value"]
            break

    status_col1, status_col2 = st.columns(2)

    with status_col1:
        st.metric(
            "MACHINE STATUS",
            str(machine_status) if machine_status is not None
            else "Awaiting data"
        )

    with status_col2:
        latest_update = None

        if latest_readings:
            latest_update = max(
                (
                    item["time"]
                    for item in latest_readings.values()
                    if item["time"]
                ),
                default=None
            )

        st.metric(
            "LAST DATA UPDATE",
            str(latest_update) if latest_update else "No data"
        )

    # ---------------- PARAMETER DISPLAY ----------------
    st.markdown("### ⚙️ PARAMETER READINGS")

    if not machine_parameters:
        st.warning("No enabled parameters configured for this machine.")

    else:
        parameter_columns = st.columns(3)

        for index, parameter in enumerate(machine_parameters):
            code = parameter["parameter_code"]
            name = parameter["parameter_name"]
            unit = parameter.get("unit") or ""

            reading = latest_readings.get(code)

            with parameter_columns[index % 3]:
                if reading is None:
                    st.metric(name, "Awaiting data")
                    st.caption(f"{code} | No recorded reading")
                else:
                    value = reading["value"]

                    if value is None:
                        display_value = "No value"
                    elif isinstance(value, (dict, list)):
                        display_value = str(value)
                    else:
                        display_value = f"{value} {unit}".strip()

                    st.metric(name, display_value)
                    st.caption(
                        f"{code} | Last update: "
                        f"{reading['time'] or 'Unknown'}"
                    )

    # ---------------- PARAMETER TREND GRAPH ----------------
    st.divider()
    st.subheader("📊 MACHINE PARAMETER ANALYTICS")

    numeric_codes = [
        code for code, rows in graph_rows.items()
        if len(rows) > 1
    ]

    if numeric_codes:
        parameter_names = {
            p["parameter_code"]: p["parameter_name"]
            for p in machine_parameters
        }

        selected_graph_code = st.selectbox(
            "SELECT PARAMETER FOR TREND",
            numeric_codes,
            format_func=lambda code: (
                f"{parameter_names.get(code, code)} ({code})"
            ),
            key=f"graph_parameter_{selected_code}"
        )

        graph_data = pd.DataFrame(
            graph_rows[selected_graph_code]
        )

        graph_data["Time"] = pd.to_datetime(
            graph_data["Time"], errors="coerce"
        )

        graph_data = (
            graph_data.dropna(subset=["Time"])
            .sort_values("Time")
            .set_index("Time")
        )

        if not graph_data.empty:
            st.line_chart(
                graph_data["Value"],
                use_container_width=True
            )
    else:
        st.info(
            "Numeric history is not available yet. "
            "Graphs will appear when machine data is recorded."
        )

    # ---------------- SHARED PRODUCTION COUNTERS ----------------
    st.divider()
    st.subheader("🏭 PRODUCTION MONITORING")

    total = st.session_state.total_production
    good = st.session_state.good_products
    rejected = st.session_state.rejected_products

    rejection_percent = (
        rejected / total * 100 if total > 0 else 0
    )

    p1, p2, p3, p4 = st.columns(4)
    p1.metric("TOTAL PRODUCTION", total)
    p2.metric("GOOD PRODUCTS", good)
    p3.metric("REJECTED PRODUCTS", rejected)
    p4.metric("REJECTION %", f"{rejection_percent:.1f}%")

    st.caption(
        "Production counters above continue using the existing "
        "shared production database."
    )

    # ---------------- ACTUAL DATABASE ALARMS ----------------
    st.divider()
    st.subheader("🚨 ACTIVE MACHINE ALARMS")

    try:
        alarm_response = (
            supabase.table("machine_alarms")
            .select(
                "alarm_code, alarm_message, alarm_severity, occurred_at"
            )
            .eq("machine_id", MACHINE_ID)
            .eq("is_active", True)
            .order("occurred_at", desc=True)
            .limit(100)
            .execute()
        )

        active_alarms = alarm_response.data or []

        if active_alarms:
            alarm_df = pd.DataFrame(active_alarms)

            def color_alarm(row):
                severity = str(row["alarm_severity"]).upper()

                if severity in ["CRITICAL", "HIGH"]:
                    color = "background-color: #B71C1C; color: white; font-weight: bold"
                elif severity in ["MEDIUM", "WARNING"]:
                    color = "background-color: #FFD600; color: black; font-weight: bold"
                else:
                    color = "background-color: #228B22; color: white; font-weight: bold"

                return [color] * len(row)

            styled_alarms = alarm_df.style.apply(
                color_alarm,
                axis=1
            )

            st.dataframe(
                styled_alarms,
                use_container_width=True,
                hide_index=True
            )

        else:
            # st.success("No active alarms recorded in database.")
            st.markdown("""
<div style="
    background-color: #228B22;
    color: white;
    padding: 12px;
    border-radius: 8px;
    font-weight: bold;
    text-align: center;
">
    NO ACTIVE ALARMS
</div>
""", unsafe_allow_html=True)

    except Exception as exc:
        st.warning(f"Could not load machine alarms: {exc}")

    st.caption(
        f"IMM | {MACHINE_NAME} | {CONTROLLER_BRAND} "
        f"{CONTROLLER_MODEL} | Database readings"
    )


live_dashboard()


# ---------------- SHIFT REPORT (reads shared database values) ----------------
st.header("📊 SHIFT-WISE PRODUCTION REPORT")


@st.fragment(run_every="3s")
def shift_report_section():
    try:
        report_row = read_machine_state()
        report_counts = report_row.get("shift_counts") or {}
    except Exception as exc:
        st.error(f"Could not load shift report from Supabase: {exc}")
        return

    report_rows = []
    for shift_name in ("A", "B", "C"):
        data = report_counts.get(shift_name) or {
            "total": 0, "good": 0, "rejected": 0}
        shift_total = int(data.get("total") or 0)
        shift_good = int(data.get("good") or 0)
        shift_rejected = int(data.get("rejected") or 0)
        rejection = shift_rejected / shift_total * 100 if shift_total > 0 else 0

        start_time = st.session_state.shift_times[shift_name]["start"]
        end_time = st.session_state.shift_times[shift_name]["end"]
        start_minutes = int(start_time[:2]) * 60 + int(start_time[3:])
        end_minutes = int(end_time[:2]) * 60 + int(end_time[3:])
        duration = (end_minutes - start_minutes) % 1440

        report_rows.append({
            "Shift": shift_name,
            "Start Time": start_time,
            "End Time": end_time,
            "Duration": f"{duration // 60}h {duration % 60}m",
            "Total Production": shift_total,
            "Good Products": shift_good,
            "Rejected Products": shift_rejected,
            "Rejection %": round(rejection, 1)
        })

    shift_df = pd.DataFrame(report_rows)
    st.dataframe(shift_df, use_container_width=True)

    shift_output = BytesIO()
    with pd.ExcelWriter(shift_output, engine="openpyxl") as writer:
        shift_df.to_excel(writer, index=False, sheet_name="Shift Report")

    st.download_button(
        "📥 Download Shift Report Excel",
        data=shift_output.getvalue(),
        file_name="IMM_Shift_Report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


shift_report_section()

st.subheader("📋 AUTOMATIC SHIFT HANDOVER HISTORY")
if st.session_state.shift_handover_history:
    handover_df = pd.DataFrame(st.session_state.shift_handover_history)
    st.dataframe(handover_df, use_container_width=True)

    handover_output = BytesIO()
    with pd.ExcelWriter(handover_output, engine="openpyxl") as writer:
        handover_df.to_excel(writer, index=False, sheet_name="Handover Report")

    st.download_button(
        "📥 Download Handover Report",
        data=handover_output.getvalue(),
        file_name="IMM_Shift_Handover.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
else:
    # st.info("No Shift Handover Record Available Yet.")
    st.markdown("""
<div style="
    background-color: #228B22;
    color: white;
    padding: 12px;
    border-radius: 8px;
    font-weight: bold;
    text-align: center;
">
    NO SHIFT HANDOVER RECORD AVAILABLE YET
</div>
""", unsafe_allow_html=True)


# ---------------- ALARM HISTORY ----------------
st.divider()
st.header("🚨 ALARM HISTORY")

if st.session_state.alarm_history:
    alarm_df = pd.DataFrame(st.session_state.alarm_history)

    def color_alarm_history(row):
        severity = str(
            row.get("alarm_severity", row.get("severity", ""))).upper()

        if severity in ["CRITICAL", "HIGH"]:
            color = "background-color: #B71C1C; color: white; font-weight: bold"
        elif severity in ["MEDIUM", "WARNING"]:
            color = "background-color: #FFD600; color: black; font-weight: bold"
        else:
            color = "background-color: #228B22; color: white; font-weight: bold"

        return [color] * len(row)

    styled_alarm_df = alarm_df.style.apply(
        color_alarm_history,
        axis=1
    )

    st.dataframe(
        styled_alarm_df,
        use_container_width=True,
        hide_index=True
    )

    alarm_output = BytesIO()
    with pd.ExcelWriter(alarm_output, engine="openpyxl") as writer:
        alarm_df.to_excel(writer, index=False, sheet_name="Alarm History")

    st.download_button(
        label="📥 Download Alarm History Excel",
        data=alarm_output.getvalue(),
        file_name="IMM_Alarm_History.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

else:
    st.markdown("""
    <div style="
        background-color: #228B22;
        color: white;
        padding: 12px;
        border-radius: 8px;
        font-weight: bold;
        text-align: center;
    ">
        NO ALARMS RECORDED YET
    </div>
    """, unsafe_allow_html=True)
st.caption(
    f"IMM MONITORING PLATFORM | {MACHINE_NAME} | "
    f"{CONTROLLER_BRAND} SELECTED | SUPABASE DATABASE READINGS"
)
