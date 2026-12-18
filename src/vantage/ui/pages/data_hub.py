"""Page 7: Data Upload, Validation Diagnostics, Provenance Control & CSV Export."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from vantage.analytics import compute_ability_usage, compute_round_timeline, compute_team_profiles
from vantage.config import OPTIONAL_COLUMNS, REQUIRED_COLUMNS
from vantage.data import (
    DataProvenance,
    DatasetBundle,
    build_upload_template_csv,
    export_dataframe_to_csv_bytes,
    load_csv_bundle,
)
from vantage.ui.components import render_section_title
from vantage.ui.state import reset_to_demo_bundle, set_active_bundle


def render_data_hub_page(full_bundle: DatasetBundle, filtered_bundle: DatasetBundle) -> None:
    """Render CSV upload validation, dataset provenance switcher, and CSV export tools."""
    col_up, col_exp = st.columns([1.15, 1.0])

    with col_up:
        render_section_title("Upload Verified Match CSV")
        st.caption(
            f"**Required columns:** `{', '.join(REQUIRED_COLUMNS)}`  \n"
            f"**Optional enrichment columns:** `{', '.join(OPTIONAL_COLUMNS)}`"
        )
        st.download_button(
            label="Download Blank CSV Schema Template",
            data=build_upload_template_csv().encode("utf-8"),
            file_name="vantage_upload_template.csv",
            mime="text/csv",
        )

        source_label = st.text_input(
            "Dataset Source Label",
            value="Verified Match Upload",
            help="Displayed in the provenance banner and embedded in exported CSV files.",
        )
        uploaded_file = st.file_uploader("Select Utility Events CSV", type=["csv"])

        if uploaded_file is not None:
            candidate = load_csv_bundle(
                uploaded_file,
                source_label=source_label.strip() or uploaded_file.name,
                provenance=DataProvenance.VERIFIED_UPLOAD,
                description=f"User-uploaded match CSV ({uploaded_file.name}).",
            )
            rep = candidate.validation
            if rep.is_valid:
                st.success(
                    f"Validated **{rep.valid_rows_output:,}** rows "
                    f"({rep.dropped_rows} dropped out of {rep.total_rows_input})."
                )
                if rep.issues:
                    with st.expander(f"Validation Warnings ({len(rep.issues)})"):
                        for iss in rep.issues:
                            st.warning(f"[{iss.field}] {iss.message} ({iss.affected_rows} rows)")
                if st.button("Activate Uploaded Verified Dataset", type="primary"):
                    set_active_bundle(candidate)
                    st.rerun()
            else:
                st.error("Validation failed — dataset cannot be activated.")
                for iss in rep.issues:
                    st.error(f"[{iss.field}] {iss.message}")

        if not full_bundle.metadata.is_synthetic_demo:
            st.markdown("---")
            if st.button("Switch Back to Synthetic Demonstration Dataset"):
                reset_to_demo_bundle()
                st.rerun()

    with col_exp:
        render_section_title("CSV Export (With Provenance Metadata)")
        meta = filtered_bundle.metadata
        st.info(
            f"Exports include `data_provenance` (`{meta.provenance.value}`) and "
            f"`dataset_source_label` (`{meta.source_label}`)."
        )

        prefix = "demo_synthetic" if meta.is_synthetic_demo else "verified_match"
        st.download_button(
            label=f"Export Filtered Utility Events ({len(filtered_bundle.events):,} rows)",
            data=export_dataframe_to_csv_bytes(filtered_bundle.events, meta),
            file_name=f"vantage_{prefix}_events.csv",
            mime="text/csv",
            width="stretch",
            disabled=filtered_bundle.events.empty,
        )

        ability_df = compute_ability_usage(filtered_bundle)
        st.download_button(
            label="Export Ability Usage Summary CSV",
            data=export_dataframe_to_csv_bytes(ability_df, meta),
            file_name=f"vantage_{prefix}_ability_summary.csv",
            mime="text/csv",
            width="stretch",
            disabled=ability_df.empty,
        )

        round_df = compute_round_timeline(filtered_bundle)
        st.download_button(
            label="Export Round-by-Round Summary CSV",
            data=export_dataframe_to_csv_bytes(round_df, meta),
            file_name=f"vantage_{prefix}_rounds.csv",
            mime="text/csv",
            width="stretch",
            disabled=round_df.empty,
        )

        team_df = compute_team_profiles(filtered_bundle)
        st.download_button(
            label="Export Team Performance Comparison CSV",
            data=export_dataframe_to_csv_bytes(team_df, meta),
            file_name=f"vantage_{prefix}_teams.csv",
            mime="text/csv",
            width="stretch",
            disabled=team_df.empty,
        )

    render_section_title("Active Dataset Capability & Validation Audit")
    caps_dict = full_bundle.capabilities.model_dump()
    audit_df = pd.DataFrame(
        [{"Capability / Field Group": k, "Available in Dataset": "Yes" if v else "No"} for k, v in caps_dict.items()]
    )
    st.dataframe(audit_df, width="stretch", hide_index=True)
