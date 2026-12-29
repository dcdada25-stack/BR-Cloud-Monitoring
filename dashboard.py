
import streamlit as st
import random
import pandas as pd
from datetime import datetime
from collections import deque
from io import BytesIO

st.set_page_config(
    page_title="EDC-EMD & IMM MACHINE Monitoring",
    page_icon="⚙️",
    layout="wide"
)

st.title("⚙️ KL-150 ONLINE MACHINE MONITORING")

if "history" not in st.session_state:
    st.session_state.history = deque(maxlen=100)

if "alarm_history" not in st.session_state:
    st.session_state.alarm_history = []

if "limits" not in st.session_state:
    st.session_state.limits = {
        "voltage_low": 380.0,
        "voltage_high": 420.0,
        "current_low": 5.0,
        "current_high": 20.0,
        "temperature_high": 70.0,
        "rpm_low": 500,
        "rpm_high": 1500
    }

if "admin_logged" not in st.session_state:
    st.session_state.admin_logged = False
if "uptime_seconds" not in st.session_state:
    st.session_state.uptime_seconds = 0

if "downtime_seconds" not in st.session_state:
    st.session_state.downtime_seconds = 0

if "last_status_time" not in st.session_state:
    st.session_state.last_status_time = None

if "previous_status" not in st.session_state:
    st.session_state.previous_status = None
if "total_production" not in st.session_state:
    st.session_state.total_production = 0

if "good_products" not in st.session_state:
    st.session_state.good_products = 0

if "rejected_products" not in st.session_state:
    st.session_state.rejected_products = 0
if "shift_counts" not in st.session_state:
    st.session_state.shift_counts = {
        "A": {"total": 0, "good": 0, "rejected": 0},
        "B": {"total": 0, "good": 0, "rejected": 0},
        "C": {"total": 0, "good": 0, "rejected": 0}
    }
if "selected_shift" not in st.session_state:
    st.session_state.selected_shift = "A"
if "shift_times" not in st.session_state:
    st.session_state.shift_times = {
        "A": {"start": "06:00", "end": "14:00"},
        "B": {"start": "14:00", "end": "22:00"},
        "C": {"start": "22:00", "end": "06:00"}
    }
# ADMIN LOGIN
# SHIFT HANDOVER HISTORY
if "shift_handover_history" not in st.session_state:
    st.session_state.shift_handover_history = []
st.sidebar.header("ADMIN LOGIN")

if not st.session_state.admin_logged:
    password = st.sidebar.text_input(
        "Admin Password", type="password"
    )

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

            valid_format = True

            for shift, timing in new_times.items():
                for key in ["start", "end"]:
                    if not re.fullmatch(
                        r"([01]\d|2[0-3]):[0-5]\d",
                        timing[key]
                    ):
                        valid_format = False

            if not valid_format:
                st.sidebar.error("Invalid Time! Use HH:MM format.")

            else:
                minutes = []

                for shift in ["A", "B", "C"]:
                    start = (
                        int(new_times[shift]["start"][:2]) * 60
                        + int(new_times[shift]["start"][3:])
                    )
                    minutes.append(start)

                durations = []

                for shift in ["A", "B", "C"]:
                    start = (
                        int(new_times[shift]["start"][:2]) * 60
                        + int(new_times[shift]["start"][3:])
                    )
                    end = (
                        int(new_times[shift]["end"][:2]) * 60
                        + int(new_times[shift]["end"][3:])
                    )

                    duration = (end - start) % 1440
                    durations.append(duration)

                if (
                    any(d == 0 for d in durations)
                    or sum(durations) != 1440
                    or len(set(minutes)) != 3
                ):
                    st.sidebar.error(
                        "Invalid timing! Shifts must cover 24 hours without overlap."
                    )

                else:
                    st.session_state.shift_times = new_times
                    st.sidebar.success("Shift Timing Saved!")
    st.sidebar.subheader("Production Reset")

    confirm_reset = st.sidebar.checkbox(
        "I confirm Production Reset"
    )

    if st.sidebar.button("RESET PRODUCTION COUNTERS"):
        if confirm_reset:
            st.session_state.total_production = 0
            st.session_state.good_products = 0
            st.session_state.rejected_products = 0

            st.session_state.shift_counts = {
                "A": {"total": 0, "good": 0, "rejected": 0},
                "B": {"total": 0, "good": 0, "rejected": 0},
                "C": {"total": 0, "good": 0, "rejected": 0}
            }

            st.sidebar.success("Production Counters Reset!")
            st.rerun()
        else:
            st.sidebar.warning("Please confirm reset first.")

    if st.sidebar.button("Logout"):
        st.session_state.admin_logged = False
        st.rerun()

    with st.sidebar.form("alarm_settings"):
        st.subheader("Alarm Settings")

        l = st.session_state.limits

        voltage_low = st.number_input(
            "Voltage Low", value=float(l["voltage_low"])
        )
        voltage_high = st.number_input(
            "Voltage High", value=float(l["voltage_high"])
        )
        current_low = st.number_input(
            "Current Low", value=float(l["current_low"])
        )
        current_high = st.number_input(
            "Current High", value=float(l["current_high"])
        )
        temperature_high = st.number_input(
            "Temperature High", value=float(l["temperature_high"])
        )
        rpm_low = st.number_input(
            "RPM Low", value=int(l["rpm_low"])
        )
        rpm_high = st.number_input(
            "RPM High", value=int(l["rpm_high"])
        )

        if st.form_submit_button("Save Settings"):
            if (
                voltage_low >= voltage_high
                or current_low >= current_high
                or rpm_low >= rpm_high
            ):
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
                st.success("Settings Saved")


st.subheader("LIVE MACHINE DASHBOARD")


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
        st.line_chart(
            df,
            x="Time",
            y=parameter
        )

    elif graph_type == "Bar":
        st.bar_chart(
            df,
            x="Time",
            y=parameter
        )

    elif graph_type == "Pie":

        current_value = float(df.iloc[-1][parameter])
        remaining = max(0, upper_limit - current_value)

        if current_value > upper_limit:
            pie_data = pd.DataFrame({
                "Part": ["Actual Value"],
                "Value": [current_value]
            })
            st.warning(
                f"Actual value is above upper limit ({upper_limit} {unit})."
            )
        else:
            pie_data = pd.DataFrame({
                "Part": ["Actual Value", "Remaining to Upper Limit"],
                "Value": [current_value, remaining]
            })

        st.vega_lite_chart(
            pie_data,
            {
                "mark": {
	                    "type": "arc",
                    "innerRadius": 45
                },
                "encoding": {
                    "theta": {
                        "field": "Value",
                        "type": "quantitative"
                    },
                    "color": {
                        "field": "Part",
                        "type": "nominal"
                    },
                    "tooltip": [
                        {"field": "Part", "type": "nominal"},
                        {"field": "Value", "type": "quantitative"}
                    ]
                }
            },
            use_container_width=True
        )

        st.caption(
            f"Current Value: {current_value} {unit} | "
            f"Upper Limit: {upper_limit} {unit}"
        )


@st.fragment(run_every="3s")
def live_dashboard():
    from datetime import datetime

    current_time = datetime.now().strftime("%H:%M")

    def time_to_minutes(t):
        h, m = map(int, t.split(":"))
        return h * 60 + m

    now_minutes = time_to_minutes(current_time)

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

    st.subheader("🏭 AUTOMATIC SHIFT MANAGEMENT")

    st.success(
        f"CURRENT SHIFT: {automatic_shift}"
    )

    status = random.choice(["RUNNING", "STOP"])
    voltage = round(random.uniform(370, 430), 2)
    current = round(random.uniform(3, 23), 2)
    temperature = round(random.uniform(30, 85), 2)
    rpm = random.randint(400, 1600)
    produced_now = random.randint(0, 3)

    rejected_now = (
        random.randint(0, produced_now)
        if produced_now > 0 else 0
    )

    good_now = produced_now - rejected_now

    st.session_state.total_production += produced_now
    st.session_state.good_products += good_now
    st.session_state.rejected_products += rejected_now
    current_shift = st.session_state.selected_shift

    if "previous_shift" not in st.session_state:
        st.session_state.previous_shift = current_shift

    if current_shift != st.session_state.previous_shift:
        st.session_state.shift_handover_history.append({
            "Date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "Completed Shift": st.session_state.previous_shift,
            "Total Production": st.session_state.shift_counts[
                st.session_state.previous_shift
            ]["total"],
            "Good Products": st.session_state.shift_counts[
                st.session_state.previous_shift
            ]["good"],
            "Rejected Products": st.session_state.shift_counts[
                st.session_state.previous_shift
            ]["rejected"],
            "Uptime (Seconds)": round(st.session_state.uptime_seconds),
            "Downtime (Seconds)": round(st.session_state.downtime_seconds)
        })

        st.session_state.previous_shift = current_shift

    st.session_state.shift_counts[current_shift]["total"] += produced_now
    st.session_state.shift_counts[current_shift]["good"] += good_now
    st.session_state.shift_counts[current_shift]["rejected"] += rejected_now

    l = st.session_state.limits
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    current_time = datetime.now()

    if st.session_state.last_status_time is not None:
        elapsed = (
            current_time - st.session_state.last_status_time
        ).total_seconds()

        if st.session_state.previous_status == "RUNNING":
            st.session_state.uptime_seconds += elapsed
        elif st.session_state.previous_status == "STOP":
            st.session_state.downtime_seconds += elapsed

    st.session_state.last_status_time = current_time
    st.session_state.previous_status = status
    alarms = []

    if voltage < l["voltage_low"] or voltage > l["voltage_high"]:
        alarms.append(("Voltage", voltage, "Outside voltage limits"))

    if current < l["current_low"] or current > l["current_high"]:
        alarms.append(("Current", current, "Outside current limits"))

    if temperature > l["temperature_high"]:
        alarms.append(("Temperature", temperature, "High temperature"))

    if rpm < l["rpm_low"] or rpm > l["rpm_high"]:
        alarms.append(("RPM", rpm, "Outside RPM limits"))

    for parameter, value, description in alarms:
        st.session_state.alarm_history.append({
            "Date & Time": now,
            "Parameter": parameter,
            "Actual Value": value,
            "Description": description
        })

    st.session_state.history.append({
        "Time": now,
        "Voltage": voltage,
        "Current": current,
        "Temperature": temperature,
        "RPM": rpm,
        "Status": status
    })
    if alarms:
        st.error(
            "🚨 ALARM: " + ", ".join(a[0] for a in alarms)
        )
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

    if total_time > 0:
        availability = (uptime / total_time) * 100
    else:
        availability = 0

    st.metric(
        "📊 MACHINE AVAILABILITY",
        f"{availability:.1f}%"
    )
    total = st.session_state.total_production
    good = st.session_state.good_products
    rejected = st.session_state.rejected_products

    rejection_percent = (
        rejected / total * 100 if total > 0 else 0
    )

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
        show_graph("Voltage", l["voltage_high"], "V")
        st.divider()
        show_graph("Temperature", l["temperature_high"], "°C")

    with col2:
        show_graph("Current", l["current_high"], "A")
        st.divider()
        show_graph("RPM", l["rpm_high"], "RPM")

    st.divider()
    st.subheader("⚙️ MACHINE STATUS DISTRIBUTION")

    status_df = pd.DataFrame(list(st.session_state.history))

    status_counts = (
        status_df["Status"]
        .value_counts()
        .rename_axis("Machine Status")
        .reset_index(name="Count")
    )

    total = status_counts["Count"].sum()

    status_counts["Percentage"] = (
        status_counts["Count"] / total * 100
    ).round(1)

    status_counts["Percentage Label"] = (
        status_counts["Percentage"].astype(str) + "%"
    )

    st.vega_lite_chart(
        status_counts,
        {
            "layer": [
                {
                    "mark": {
                        "type": "arc",
                        "innerRadius": 45
                    },
                    "encoding": {
                        "theta": {
                            "field": "Count",
                            "type": "quantitative"
                        },
                        "color": {
                            "field": "Machine Status",
                            "type": "nominal"
                        },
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
                        "theta": {
                            "field": "Count",
                            "type": "quantitative"
                        },
                        "text": {
                            "field": "Percentage Label"
                        },
                        "color": {
                            "value": "white"
                        }
                    }
                }
            ]
        },
        use_container_width=True
    )
live_dashboard()

st.header("📊 SHIFT-WISE PRODUCTION REPORT")

st.subheader("📋 AUTOMATIC SHIFT HANDOVER HISTORY")

if st.session_state.shift_handover_history:
    handover_df = pd.DataFrame(
        st.session_state.shift_handover_history
    )

    st.dataframe(
        handover_df,
        use_container_width=True
    )

    handover_output = BytesIO()

    with pd.ExcelWriter(
        handover_output,
        engine="openpyxl"
    ) as writer:
        handover_df.to_excel(
            writer,
            index=False,
            sheet_name="Handover Report"
        )

    st.download_button(
        "📥 Download Handover Report",
        data=handover_output.getvalue(),
        file_name="B&R_Shift_Handover.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
else:
    st.info("No Shift Handover Record Available Yet.")

shift_report = []

for shift_name, data in st.session_state.shift_counts.items():

    rejection = (
        data["rejected"] / data["total"] * 100
        if data["total"] > 0 else 0
    )

    start_time = st.session_state.shift_times[shift_name]["start"]
    end_time = st.session_state.shift_times[shift_name]["end"]

    start_minutes = (
        int(start_time[:2]) * 60 + int(start_time[3:])
    )
    end_minutes = (
        int(end_time[:2]) * 60 + int(end_time[3:])
    )

    duration = (end_minutes - start_minutes) % 1440

    hours = duration // 60
    minutes = duration % 60

    shift_report.append({
        "Shift": shift_name,
        "Start Time": start_time,
        "End Time": end_time,
        "Duration": f"{hours}h {minutes}m",
        "Total Production": data["total"],
        "Good Products": data["good"],
        "Rejected Products": data["rejected"],
        "Rejection %": round(rejection, 1)
    })

shift_df = pd.DataFrame(shift_report)

st.dataframe(shift_df, use_container_width=True)

shift_output = BytesIO()

with pd.ExcelWriter(shift_output, engine="openpyxl") as writer:
    shift_df.to_excel(
        writer,
        index=False,
        sheet_name="Shift Report"
    )

st.download_button(
    "📥 Download Shift Report Excel",
    data=shift_output.getvalue(),
    file_name="B&R_Shift_Report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

# ALARM HISTORY
st.divider()
st.header("🚨 ALARM HISTORY")

if st.session_state.alarm_history:

    alarm_df = pd.DataFrame(
        st.session_state.alarm_history
    )

    st.dataframe(
        alarm_df,
        use_container_width=True
    )

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:
        alarm_df.to_excel(
            writer,
            index=False,
            sheet_name="Alarm History"
        )

    st.download_button(
        label="📥 Download Alarm History Excel",
        data=output.getvalue(),
        file_name="B&R_Alarm_History.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

else:
    st.info("No alarms recorded yet.")


st.caption(
    "SIMULATION DATA ONLY - Not connected to actual PLC"
)
