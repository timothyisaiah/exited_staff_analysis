"""
Exited Staff Analysis — An app for visualizing and analyzing exited staff data:
backup status, backup location, manager access, and data completeness.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from io import BytesIO
from typing import Optional

# Page config
st.set_page_config(
    page_title="Exited Staff Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom styling
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%);
        padding: 1rem 1.5rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 1rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
    .metric-card h3 { margin: 0; font-size: 0.9rem; opacity: 0.9; }
    .metric-card .value { font-size: 2rem; font-weight: 700; margin: 0.25rem 0 0 0; }
    .warning-card { background: linear-gradient(135deg, #8b4513 0%, #a0522d 100%); }
    .success-card { background: linear-gradient(135deg, #2d5a2d 0%, #3d7a3d 100%); }
</style>
""", unsafe_allow_html=True)


def find_column(df: pd.DataFrame, keywords: list) -> Optional[str]:
    """Find first column whose name contains any of the given keywords (case-insensitive)."""
    cols_lower = {c: c.lower() for c in df.columns}
    for kw in keywords:
        for col, col_lower in cols_lower.items():
            if kw.lower() in col_lower:
                return col
    return None


def load_data(uploaded_file) -> Optional[pd.DataFrame]:
    """Load CSV or Excel file into a DataFrame."""
    if uploaded_file is None:
        return None
    try:
        if uploaded_file.name.lower().endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file, engine="openpyxl")
        return df
    except Exception as e:
        st.error(f"Could not load file: {e}")
        return None


def normalize_backup_location(val) -> str:
    """Normalize backup location for grouping (handle blanks and variations)."""
    if pd.isna(val) or str(val).strip() == "":
        return "No record / Unknown"
    s = str(val).strip()
    if "box" in s.lower():
        return "BOX"
    if "user" in s.lower() and "pc" in s.lower():
        return "User's PC"
    if "pc" in s.lower() or "computer" in s.lower():
        return "User's PC"
    return s  # keep other values as-is


def apply_filters(
    df: pd.DataFrame,
    col_name: Optional[str],
    col_location: Optional[str],
    col_email: Optional[str],
    filter_name: str,
    filter_locations: list,
    filter_email: str,
) -> pd.DataFrame:
    """Apply Full Name, Location, and Email filters to the dataframe."""
    out = df.copy()
    if col_name and filter_name.strip():
        out = out[
            out[col_name].astype(str).str.lower().str.contains(
                filter_name.strip().lower(), na=False
            )
        ]
    if col_location and filter_locations:
        out = out[out[col_location].isin(filter_locations)]
    if col_email and filter_email.strip():
        out = out[
            out[col_email].astype(str).str.lower().str.contains(
                filter_email.strip().lower(), na=False
            )
        ]
    return out


def run_analysis(df: pd.DataFrame) -> None:
    """Run all analyses and render visualizations."""
    col_backup = find_column(
        df,
        ["current location of backed up data", "backed up data", "backup location", "backup"],
    )
    col_manager = find_column(
        df,
        ["manager that has acc", "manager that has access", "manager", "access"],
    )
    col_location = find_column(df, ["location"])
    col_name = find_column(df, ["full name", "full name", "name"])
    col_id = find_column(df, ["workday employee id", "employee id", "workday"])

    if col_backup is None:
        st.warning(
            "Could not find a column for 'Current location of backed up data'. "
            "Please ensure your file has a column with 'backed up' or 'backup' in the name."
        )
    if col_manager is None:
        st.warning(
            "Could not find a column for 'Manager that has access'. "
            "Looking for a column with 'manager' or 'access' in the name."
        )

    total = len(df)

    # --- Metrics row ---
    st.subheader("Overview")
    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        st.metric("Total exits", total)

    no_backup_info = 0
    if col_backup:
        no_backup_info = df[col_backup].isna() | (df[col_backup].astype(str).str.strip() == "")
        no_backup_info = no_backup_info.sum()
    with c2:
        st.metric("No backup record / unknown", int(no_backup_info))

    no_manager_info = 0
    if col_manager:
        no_manager_info = df[col_manager].isna() | (df[col_manager].astype(str).str.strip() == "")
        no_manager_info = no_manager_info.sum()
    with c3:
        st.metric("No manager access info", int(no_manager_info))

    with_backup = total - no_backup_info if col_backup else 0
    with c4:
        st.metric("With backup record", int(with_backup))

    with_manager = total - no_manager_info if col_manager else 0
    with c5:
        st.metric("With manager access info", int(with_manager))

    st.divider()

    # --- Backup: where is data backed up? ---
    if col_backup:
        st.subheader("Where is data backed up?")
        df_backup = df.copy()
        df_backup["Backup category"] = df_backup[col_backup].apply(normalize_backup_location)
        backup_counts = df_backup["Backup category"].value_counts().reset_index()
        backup_counts.columns = ["Location", "Count"]

        b1, b2 = st.columns([1, 1])
        with b1:
            fig_backup = px.pie(
                backup_counts,
                values="Count",
                names="Location",
                title="Backup location distribution",
                color_discrete_sequence=px.colors.qualitative.Set3,
            )
            fig_backup.update_traces(textposition="inside", textinfo="percent+label")
            st.plotly_chart(fig_backup, use_container_width=True)
        with b2:
            fig_bar = px.bar(
                backup_counts,
                x="Location",
                y="Count",
                title="Count by backup location",
                color="Count",
                color_continuous_scale="Blues",
            )
            st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()

    # --- Who has access (manager) ---
    if col_manager:
        st.subheader("Who has access to their data?")
        has_manager = df[col_manager].notna() & (df[col_manager].astype(str).str.strip() != "")
        manager_counts = df.loc[has_manager, col_manager].value_counts().reset_index()
        manager_counts.columns = ["Manager", "Count"]

        m1, m2 = st.columns([1, 1])
        with m1:
            # Top managers by number of exits they have access to
            top_n = min(15, len(manager_counts))
            top = manager_counts.head(top_n)
            fig_manager = px.bar(
                top,
                x="Manager",
                y="Count",
                title=f"Top {top_n} managers by number of exits (data access)",
                labels={"Count": "Number of exits"},
            )
            fig_manager.update_xaxes(tickangle=-45)
            st.plotly_chart(fig_manager, use_container_width=True)
        with m2:
            # Pie: has manager vs no manager
            has = has_manager.sum()
            no_has = total - has
            fig_pie = px.pie(
                values=[has, no_has],
                names=["Manager assigned", "No manager info"],
                title="Manager access assigned vs not assigned",
                color_discrete_sequence=["#2ecc71", "#e74c3c"],
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    st.divider()

    # --- Location breakdown ---
    if col_location:
        st.subheader("Exits by location")
        loc_counts = df[col_location].value_counts().reset_index()
        loc_counts.columns = ["Location", "Count"]
        top_loc = loc_counts.head(20)
        fig_loc = px.bar(
            top_loc,
            x="Location",
            y="Count",
            title="Exits by location (top 20)",
            color="Count",
            color_continuous_scale="Viridis",
        )
        fig_loc.update_xaxes(tickangle=-45)
        st.plotly_chart(fig_loc, use_container_width=True)

    st.divider()

    # --- Records with no backup info / no manager ---
    st.subheader("Records needing attention")
    need_attention = df.copy()
    if col_backup:
        need_attention["No backup info"] = need_attention[col_backup].isna() | (
            need_attention[col_backup].astype(str).str.strip() == ""
        )
    else:
        need_attention["No backup info"] = False
    if col_manager:
        need_attention["No manager info"] = need_attention[col_manager].isna() | (
            need_attention[col_manager].astype(str).str.strip() == ""
        )
    else:
        need_attention["No manager info"] = False

    need_attention["Missing any"] = need_attention["No backup info"] | need_attention["No manager info"]
    attention_df = need_attention[need_attention["Missing any"]].drop(columns=["Missing any"])

    if len(attention_df) > 0:
        display_cols = [c for c in [col_id, col_name, col_backup, col_manager, col_location] if c]
        display_cols = [c for c in display_cols if c in attention_df.columns]
        st.dataframe(attention_df[display_cols], use_container_width=True, hide_index=True)
        # Download
        buf = BytesIO()
        attention_df.to_csv(buf, index=False)
        st.download_button(
            "Download records needing attention (CSV)",
            buf.getvalue(),
            file_name="exited_staff_needing_attention.csv",
            mime="text/csv",
        )
    else:
        st.info("All records have both backup location and manager access information.")

    st.divider()

    # --- Full data table (optional) ---
    with st.expander("View full dataset"):
        st.dataframe(df, use_container_width=True, hide_index=True)


def main():
    st.title("Exited Staff Analysis")
    st.markdown(
        "Upload a CSV or Excel file to track **exits**, **backup status**, **backup location**, "
        "and **manager access**. Identify records with no backup or access information."
    )

    # --- Sidebar: foldable file selection ---
    with st.sidebar:
        with st.expander("📁 File selection", expanded=True):
            uploaded_file = st.file_uploader(
                "Choose a file (CSV or Excel)",
                type=["csv", "xlsx", "xls"],
                help="Expected columns: e.g. 'Current location of backed up data', 'Manager that has access', 'Location'",
            )
            if uploaded_file is not None:
                st.caption(f"**{uploaded_file.name}**")

    if uploaded_file is not None:
        df = load_data(uploaded_file)
        if df is not None and not df.empty:
            # Resolve filter columns
            col_name = find_column(df, ["full name", "name"])
            col_location = find_column(df, ["location"])
            col_email = find_column(df, ["work email", "email", "email address"])

            # --- Main page filters ---
            st.subheader("Filters")
            filter_col1, filter_col2, filter_col3 = st.columns(3)
            with filter_col1:
                filter_name = st.text_input(
                    "Full Name",
                    placeholder="Search by name...",
                    key="filter_name",
                )
            with filter_col2:
                location_options = []
                if col_location:
                    location_options = sorted(df[col_location].dropna().astype(str).unique().tolist())
                filter_locations = st.multiselect(
                    "Location",
                    options=location_options,
                    default=[],
                    placeholder="All locations",
                    key="filter_location",
                )
            with filter_col3:
                filter_email = st.text_input(
                    "Email",
                    placeholder="Search by email...",
                    key="filter_email",
                )

            # Apply filters
            filtered_df = apply_filters(
                df,
                col_name,
                col_location,
                col_email,
                filter_name,
                filter_locations,
                filter_email,
            )

            total_records = len(df)
            showing = len(filtered_df)
            if showing < total_records:
                st.caption(f"Showing **{showing}** of **{total_records}** records (filtered).")
            else:
                st.caption(f"Showing all **{total_records}** records.")

            if filtered_df.empty:
                st.warning("No records match the current filters. Adjust filters or clear them.")
            else:
                run_analysis(filtered_df)
        elif df is not None:
            st.warning("The file is empty.")
        else:
            st.info("Upload a file to run the analysis.")
    else:
        st.info("👆 Open the **File selection** panel in the sidebar to upload a CSV or Excel file.")
        st.markdown("---")
        st.markdown(
            "**Expected columns (names may vary):**  \n"
            "- Workday Employee ID  \n"
            "- Full Name  \n"
            "- Location  \n"
            "- Current location of backed up data  \n"
            "- Manager that has access  \n"
        )


if __name__ == "__main__":
    main()
