import os
import requests
import streamlit as st

API_BASE = os.environ.get("EMOTION_API_BASE", "http://localhost:8000")


def fetch_entries(limit: int = 50, public_only: bool = True):
    resp = requests.get(
        f"{API_BASE}/entries",
        params={"limit": limit, "public_only": str(public_only).lower()},
    )
    resp.raise_for_status()
    return resp.json()


def send_vote(entry_id: str, verdict: str, suggested_label: str | None, comment: str | None):
    payload = {
        "entry_id": entry_id,
        "verdict": verdict,
        "suggested_label": suggested_label or None,
        "comment": comment or None,
    }
    resp = requests.post(f"{API_BASE}/vote", json=payload)
    resp.raise_for_status()
    return resp.json()


def set_visibility(entry_id: str, is_public: bool):
    payload = {
        "entry_id": entry_id,
        "is_public": is_public,
    }
    resp = requests.post(f"{API_BASE}/visibility", json=payload)
    resp.raise_for_status()
    return resp.json()


def render_entry(entry: dict, allow_visibility_controls: bool):
    """
    Render a single entry card.
    - allow_visibility_controls=True: show public/private toggles.
    """
    with st.container():
        st.markdown(f"**ID:** `{entry['id']}`")
        st.markdown(f"**Timestamp (UTC):** {entry['timestamp']}")
        st.markdown("**Redacted text:**")
        st.write(entry["redacted_text"])
        st.markdown(
            f"**Model sentiment:** `{entry['sentiment']}` "
            f"(confidence: {entry['confidence']:.2f})"
        )
        if entry.get("notes"):
            with st.expander("Model notes"):
                st.write(entry["notes"])

        if allow_visibility_controls:
            is_public = entry.get("is_public", False)
            st.markdown(
                f"**Visibility:** "
                f"{'🟢 Public' if is_public else '🔒 Private'}"
            )

            col_v1, col_v2 = st.columns(2)
            with col_v1:
                if not is_public:
                    if st.button("Make public", key=f"pub-{entry['id']}"):
                        try:
                            set_visibility(entry["id"], True)
                            st.success("Set to public.")
                            st.experimental_rerun()
                        except Exception as e:
                            st.error(f"Failed to update visibility: {e}")
            with col_v2:
                if is_public:
                    if st.button("Make private", key=f"priv-{entry['id']}"):
                        try:
                            set_visibility(entry["id"], False)
                            st.success("Set to private.")
                            st.experimental_rerun()
                        except Exception as e:
                            st.error(f"Failed to update visibility: {e}")

        # Voting section (allowed in both modes)
        st.markdown("**Your review:**")
        col1, col2, col3 = st.columns([1, 1, 2])
        with col1:
            verdict = st.selectbox(
                "Verdict",
                ["agree", "disagree", "wrong-label"],
                key=f"verdict-{entry['id']}",
            )
        with col2:
            suggested_label = st.selectbox(
                "Suggested label (optional)",
                ["", "anxiety", "boredom", "sadness", "happiness", "neutral", "none"],
                key=f"suggested-{entry['id']}",
            )
        with col3:
            comment = st.text_input(
                "Comment (optional)",
                key=f"comment-{entry['id']}",
            )

        if st.button("Submit vote", key=f"vote-{entry['id']}"):
            try:
                res = send_vote(
                    entry_id=entry["id"],
                    verdict=verdict,
                    suggested_label=suggested_label if suggested_label else None,
                    comment=comment if comment else None,
                )
                st.success(f"Vote recorded: {res}")
            except Exception as e:
                st.error(f"Failed to submit vote: {e}")

        st.markdown("---")


def main():
    st.title("Emotion Analysis Review")

    st.sidebar.header("Settings")
    mode = st.sidebar.radio("Mode", ["Viewer", "User"])
    limit = st.sidebar.slider(
        "Number of entries to show", min_value=10, max_value=200, value=50, step=10
    )

    viewer_mode = mode == "Viewer"

    st.sidebar.markdown(
        "**Mode explanation:**\n\n"
        "- **Viewer**: see only entries the user has set public.\n"
        "- **User**: see all entries and control which ones are public."
    )

    try:
        entries = fetch_entries(
            limit=limit,
            public_only=viewer_mode,  # True for viewer, False for user
        )
    except Exception as e:
        st.error(f"Failed to load entries: {e}")
        return

    if not entries:
        if viewer_mode:
            st.info("No public entries yet.")
        else:
            st.info("No entries logged yet.")
        return

    allow_visibility_controls = not viewer_mode

    for entry in entries:
        render_entry(entry, allow_visibility_controls=allow_visibility_controls)


if __name__ == "__main__":
    main()
