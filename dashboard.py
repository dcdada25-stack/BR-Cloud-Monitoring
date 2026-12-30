import streamlit as st
import random
import pandas as pd
from datetime import datetime
from collections import deque
from io import BytesIO
from supabase import create_client

# Page configuration must be the first Streamlit command.
st.set_page_config(
    page_title="IMM - Industrial Machine Monitoring",
    page_icon="⚙️",
    layout="wide"
)

# Supabase credentials must be stored in .streamlit/secrets.toml locally
# and in Streamlit Cloud -> App settings -> Secrets.
SUPABASE_URL = st.secrets["SUPABASE_URL"]
SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

st.title("⚙️ INDUSTRIAL MACHINE MONITORING (IMM)")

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
    st.sidebar.success("Admin Logged In")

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
    st.markdown(f"### {parameter} Graph")
    graph_type = st.selectbox(
        f"Select {parameter} Graph Type",
        ["Line", "Bar", "Pie"],
        key=f"{parameter}_graph_type"
    )

    df = pd.DataFrame(list(st.session_state.history))
    if df.empty or parameter not in df.columns:
        st.info("Waiting for machine data...")
        return

    if graph_type == "Line":
        st.line_chart(df, x="Time", y=parameter)
    elif graph_type == "Bar":
        st.bar_chart(df, x="Time", y=parameter)
    else:
        current_value = float(df.iloc[-1][parameter])
        remaining = max(0, upper_limit - current_value)
        pie_data = pd.DataFrame({
            "Part": ["Actual Value", "Remaining to Upper Limit"],
            "Value": [current_value, remaining]
        })
        if current_value > upper_limit:
            st.warning(
                f"Actual value is above upper limit ({upper_limit} {unit}).")
        st.vega_lite_chart(
            pie_data,
            {
                "mark": {"type": "arc", "innerRadius": 45},
                "encoding": {
                    "theta": {"field": "Value", "type": "quantitative"},
                    "color": {"field": "Part", "type": "nominal"},
                    "tooltip": [
                        {"field": "Part", "type": "nominal"},
                        {"field": "Value", "type": "quantitative"}
                    ]
                }
            },
            use_container_width=True
        )
        st.caption(
            f"Current Value: {current_value} {unit} | Upper Limit: {upper_limit} {unit}")


# ---------------- LIVE DASHBOARD ----------------
st.subheader("LIVE MACHINE DASHBOARD")


@st.fragment(run_every="3s")
def live_dashboard():
    try:
        shared_shift_times = read_shift_settings()
        apply_shift_settings(shared_shift_times)
    except Exception as exc:
        st.error(f"Shift timing sync failed: {exc}")
        return

    # Determine the automatic shift using the shared shift schedule.
    current_time_text = datetime.now().strftime("%H:%M")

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

    # Read the same database row on every refresh so all viewers see shared totals.
    try:
        shared_row = read_machine_state()
        apply_shared_state(shared_row)
        st.caption(
            f"Database sync: {shared_row.get('updated_at', 'available')}")
    except Exception as exc:
        st.error(f"Could not read shared production data from Supabase: {exc}")
        return

    st.subheader("🏭 AUTOMATIC SHIFT MANAGEMENT")
    st.success(f"CURRENT SHIFT: {automatic_shift}")

    # Admin-only test event. Each click records exactly one production event.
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
                st.success("Production event recorded in shared database.")
                apply_shared_state(read_machine_state())
            except Exception as exc:
                st.error(f"Production event failed: {exc}")

    # Simulated machine parameters only. Production counters are NOT simulated.
    status = random.choice(["RUNNING", "STOP"])
    voltage = round(random.uniform(370, 430), 2)
    current = round(random.uniform(3, 23), 2)
    temperature = round(random.uniform(30, 85), 2)
    rpm = random.randint(400, 1600)

    # Shift handover history is local to this app session for now.
    if st.session_state.previous_shift is None:
        st.session_state.previous_shift = current_shift

    if current_shift != st.session_state.previous_shift:
        old_shift = st.session_state.previous_shift
        old_counts = st.session_state.shift_counts[old_shift]
        st.session_state.shift_handover_history.append({
            "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Completed Shift": old_shift,
            "Total Production": old_counts["total"],
            "Good Products": old_counts["good"],
            "Rejected Products": old_counts["rejected"],
            "Uptime (Seconds)": round(st.session_state.uptime_seconds),
            "Downtime (Seconds)": round(st.session_state.downtime_seconds)
        })
        st.session_state.previous_shift = current_shift

    limits = st.session_state.limits
    now_text = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    current_datetime = datetime.now()

    if st.session_state.last_status_time is not None:
        elapsed = (current_datetime -
                   st.session_state.last_status_time).total_seconds()
        if st.session_state.previous_status == "RUNNING":
            st.session_state.uptime_seconds += elapsed
        elif st.session_state.previous_status == "STOP":
            st.session_state.downtime_seconds += elapsed

    st.session_state.last_status_time = current_datetime
    st.session_state.previous_status = status

    alarms = []
    if voltage < limits["voltage_low"] or voltage > limits["voltage_high"]:
        alarms.append(("Voltage", voltage, "Outside voltage limits"))
    if current < limits["current_low"] or current > limits["current_high"]:
        alarms.append(("Current", current, "Outside current limits"))
    if temperature > limits["temperature_high"]:
        alarms.append(("Temperature", temperature, "High temperature"))
    if rpm < limits["rpm_low"] or rpm > limits["rpm_high"]:
        alarms.append(("RPM", rpm, "Outside RPM limits"))

    for parameter, value, description in alarms:
        st.session_state.alarm_history.append({
            "Date & Time": now_text,
            "Parameter": parameter,
            "Actual Value": value,
            "Description": description
        })

    st.session_state.history.append({
        "Time": now_text,
        "Voltage": voltage,
        "Current": current,
        "Temperature": temperature,
        "RPM": rpm,
        "Status": status
    })

    if alarms:
        st.error("🚨 ALARM: " + ", ".join(item[0] for item in alarms))
    else:
        st.success("NORMAL: All Parameters Within Demo Limits")

    st.write("Machine Status:", status)

    uptime = int(st.session_state.uptime_seconds)
    downtime = int(st.session_state.downtime_seconds)
    uh, ur = divmod(uptime, 3600)
    um, us = divmod(ur, 60)
    dh, dr = divmod(downtime, 3600)
    dm, ds = divmod(dr, 60)
    uptime_text = f"{uh:02d}:{um:02d}:{us:02d}"
    downtime_text = f"{dh:02d}:{dm:02d}:{ds:02d}"

    st.subheader("⏱️ MACHINE RUNNING TIME")
    u1, u2 = st.columns(2)
    u1.metric("🟢 TOTAL UPTIME", uptime_text)
    u2.metric("🔴 TOTAL DOWNTIME", downtime_text)

    total_time = uptime + downtime
    availability = (uptime / total_time) * 100 if total_time > 0 else 0
    st.metric("📊 MACHINE AVAILABILITY", f"{availability:.1f}%")

    total = st.session_state.total_production
    good = st.session_state.good_products
    rejected = st.session_state.rejected_products
    rejection_percent = rejected / total * 100 if total > 0 else 0

    st.divider()
    st.subheader("🏭 PRODUCTION MONITORING")
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("TOTAL PRODUCTION", total)
    p2.metric("GOOD PRODUCTS", good)
    p3.metric("REJECTED PRODUCTS", rejected)
    p4.metric("REJECTION %", f"{rejection_percent:.1f}%")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Voltage", f"{voltage} V")
    c2.metric("Current", f"{current} A")
    c3.metric("Temperature", f"{temperature} °C")
    c4.metric("RPM", rpm)

    st.divider()
    st.subheader("📊 INDIVIDUAL GRAPH SETTINGS")
    col1, col2 = st.columns(2)
    with col1:
        show_graph("Voltage", limits["voltage_high"], "V")
        st.divider()
        show_graph("Temperature", limits["temperature_high"], "°C")
    with col2:
        show_graph("Current", limits["current_high"], "A")
        st.divider()
        show_graph("RPM", limits["rpm_high"], "RPM")

    st.divider()
    st.subheader("⚙️ MACHINE STATUS DISTRIBUTION")
    status_df = pd.DataFrame(list(st.session_state.history))
    if not status_df.empty:
        status_counts = (
            status_df["Status"].value_counts()
            .rename_axis("Machine Status")
            .reset_index(name="Count")
        )
        status_counts["Percentage"] = (
            status_counts["Count"] / status_counts["Count"].sum() * 100
        ).round(1)
        status_counts["Percentage Label"] = status_counts["Percentage"].astype(
            str) + "%"

        st.vega_lite_chart(
            status_counts,
            {
                "layer": [
                    {
                        "mark": {"type": "arc", "innerRadius": 45},
                        "encoding": {
                            "theta": {"field": "Count", "type": "quantitative"},
                            "color": {"field": "Machine Status", "type": "nominal"},
                            "tooltip": [
                                {"field": "Machine Status"},
                                {"field": "Count"},
                                {"field": "Percentage", "format": ".1f"}
                            ]
                        }
                    },
                    {
                        "mark": {
                            "type": "text",
                            "radius": 100,
                            "fontSize": 14,
                            "fontWeight": "bold"
                        },
                        "encoding": {
                            "theta": {"field": "Count", "type": "quantitative"},
                            "text": {"field": "Percentage Label"},
                            "color": {"value": "white"}
                        }
                    }
                ]
            },
            use_container_width=True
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
    st.info("No Shift Handover Record Available Yet.")


# ---------------- ALARM HISTORY ----------------
st.divider()
st.header("🚨 ALARM HISTORY")

if st.session_state.alarm_history:
    alarm_df = pd.DataFrame(st.session_state.alarm_history)
    st.dataframe(alarm_df, use_container_width=True)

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
    st.info("No alarms recorded yet.")

st.caption("SIMULATION DATA ONLY - Not connected to actual PLC")
