"""Streamlit session state helpers for active dataset and provenance switching."""

from __future__ import annotations

import streamlit as st

from vantage.data import DatasetBundle, generate_synthetic_demo_bundle

_ACTIVE_BUNDLE_KEY = "vantage_active_bundle"
_DEMO_CACHE_KEY = "vantage_demo_bundle_cache"


def get_demo_bundle() -> DatasetBundle:
    """Return the cached deterministic synthetic demonstration bundle."""
    if _DEMO_CACHE_KEY not in st.session_state:
        st.session_state[_DEMO_CACHE_KEY] = generate_synthetic_demo_bundle()
    return st.session_state[_DEMO_CACHE_KEY]


def get_active_bundle() -> DatasetBundle:
    """Return the active DatasetBundle, defaulting to the synthetic demonstration dataset."""
    if _ACTIVE_BUNDLE_KEY not in st.session_state:
        st.session_state[_ACTIVE_BUNDLE_KEY] = get_demo_bundle()
    return st.session_state[_ACTIVE_BUNDLE_KEY]


def set_active_bundle(bundle: DatasetBundle) -> None:
    """Replace the active DatasetBundle in session state."""
    st.session_state[_ACTIVE_BUNDLE_KEY] = bundle


def reset_to_demo_bundle() -> None:
    """Restore the active dataset back to the synthetic demonstration bundle."""
    st.session_state[_ACTIVE_BUNDLE_KEY] = get_demo_bundle()
