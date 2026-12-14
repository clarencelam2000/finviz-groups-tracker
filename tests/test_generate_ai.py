"""
Tests for scripts/generate_ai.py pure functions.
No real filesystem I/O, no real API calls.
"""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import generate_ai


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def snap_df():
    return pd.DataFrame({
        "date": [pd.Timestamp("2026-06-10").date()] * 3,
        "name": ["Energy", "Technology", "Healthcare"],
        "perf_week":  [2.5, -1.0,  0.8],
        "perf_month": [5.0, -2.0,  1.5],
        "perf_ytd":   [12.0, -3.0, 4.0],
    })


@pytest.fixture
def delta_df():
    return pd.DataFrame({
        "date": [pd.Timestamp("2026-06-10").date()] * 3,
        "name": ["Energy", "Technology", "Healthcare"],
        "rank_ytd":          [1.0, 3.0, 2.0],
        "rank_ytd_delta_5d": [5.0, -3.0, 1.0],
        "momentum_score":    [0.85, 0.30, 0.60],
    })


# ---------------------------------------------------------------------------
# serialize_snapshot_summary
# ---------------------------------------------------------------------------

def test_snapshot_summary_basic(snap_df):
    result = generate_ai.serialize_snapshot_summary(snap_df)
    assert "Energy" in result
    assert "+12.0%" in result
    assert "PERFORMANCE SNAPSHOT" in result


def test_snapshot_summary_empty():
    result = generate_ai.serialize_snapshot_summary(pd.DataFrame())
    assert "No" in result


def test_snapshot_summary_sorted_by_ytd(snap_df):
    result = generate_ai.serialize_snapshot_summary(snap_df)
    energy_pos = result.index("Energy")
    tech_pos = result.index("Technology")
    assert energy_pos < tech_pos  # Energy (12% ytd) appears before Technology (-3% ytd)


# ---------------------------------------------------------------------------
# serialize_top_movers
# ---------------------------------------------------------------------------

def test_top_movers_basic(delta_df):
    result = generate_ai.serialize_top_movers(delta_df)
    assert "Energy" in result
    assert "TOP GAINERS" in result
    assert "TOP LOSERS" in result


def test_top_movers_empty_df():
    result = generate_ai.serialize_top_movers(pd.DataFrame())
    assert "No" in result


def test_top_movers_missing_delta_col():
    df = pd.DataFrame({"name": ["A"], "momentum_score": [0.5]})
    result = generate_ai.serialize_top_movers(df)
    assert "No" in result


def test_top_movers_all_nan_delta():
    df = pd.DataFrame({
        "name": ["A", "B"],
        "rank_ytd_delta_5d": [float("nan"), float("nan")],
    })
    result = generate_ai.serialize_top_movers(df)
    assert "No" in result


def test_top_movers_nan_rank_ytd_does_not_raise():
    # rank_ytd_delta_5d is valid but rank_ytd is NaN — must not raise ValueError
    df = pd.DataFrame({
        "name": ["A", "B"],
        "rank_ytd_delta_5d": [5.0, -3.0],
        "rank_ytd": [float("nan"), float("nan")],
        "momentum_score": [0.7, 0.3],
    })
    result = generate_ai.serialize_top_movers(df)
    assert "N/A" in result
    assert "A" in result


# ---------------------------------------------------------------------------
# serialize_momentum_leaders
# ---------------------------------------------------------------------------

def test_momentum_leaders_basic(delta_df):
    result = generate_ai.serialize_momentum_leaders(delta_df)
    assert "Energy" in result
    assert "0.850" in result
    assert "MOMENTUM LEADERS" in result


def test_momentum_leaders_empty():
    result = generate_ai.serialize_momentum_leaders(pd.DataFrame())
    assert "No" in result


def test_momentum_leaders_respects_n(delta_df):
    result = generate_ai.serialize_momentum_leaders(delta_df, n=1)
    assert "Energy" in result
    assert "Technology" not in result


# ---------------------------------------------------------------------------
# serialize_strength_signals
# ---------------------------------------------------------------------------

def test_strength_signals_all_green_breadth(snap_df, delta_df):
    # Energy (2.5/5.0/12.0) and Healthcare (0.8/1.5/4.0) are all-green; Tech is not.
    result = generate_ai.serialize_strength_signals(snap_df, delta_df)
    assert "STRENGTH SIGNALS" in result
    assert "2 of 3" in result
    assert "Energy" in result
    assert "Technology" not in result.split("Sustained")[0].split("All-green:")[-1]


def test_strength_signals_empty():
    result = generate_ai.serialize_strength_signals(pd.DataFrame(), pd.DataFrame())
    assert "Not enough data" in result


def test_strength_signals_sustained_strong():
    snap = pd.DataFrame({
        "name": ["A", "B", "C", "D"],
        "perf_week": [1.0, 1.0, -1.0, 1.0],
        "perf_month": [1.0, 1.0, 1.0, 1.0],
        "perf_ytd": [1.0, 1.0, 1.0, 1.0],
    })
    delta = pd.DataFrame({
        "name": ["A", "B", "C", "D"],
        "rank_month": [1.0, 2.0, 3.0, 10.0],
        "rank_quarter": [1.0, 2.0, 3.0, 10.0],
        "rank_half": [1.0, 2.0, 3.0, 10.0],
        "momentum_score": [0.9, 0.8, 0.7, 0.2],
    })
    result = generate_ai.serialize_strength_signals(snap, delta, top_n=3)
    assert "Sustained strong" in result
    assert "A" in result and "B" in result and "C" in result
    # D is rank 10 — outside top 3, should not be in the sustained line
    sustained_line = [ln for ln in result.splitlines() if "Sustained strong" in ln][0]
    assert "D" not in sustained_line


# ---------------------------------------------------------------------------
# serialize_momentum_laggards
# ---------------------------------------------------------------------------

def test_momentum_laggards_basic(delta_df):
    result = generate_ai.serialize_momentum_laggards(delta_df)
    assert "MOMENTUM LAGGARDS" in result
    assert "Technology" in result   # lowest momentum (0.30)
    assert "0.300" in result


def test_momentum_laggards_empty():
    result = generate_ai.serialize_momentum_laggards(pd.DataFrame())
    assert "No momentum data" in result


def test_momentum_laggards_orders_weakest_first(delta_df):
    result = generate_ai.serialize_momentum_laggards(delta_df, n=1)
    assert "Technology" in result
    assert "Energy" not in result   # strongest, excluded when n=1


# ---------------------------------------------------------------------------
# serialize_divergences
# ---------------------------------------------------------------------------

def test_divergences_not_enough_history():
    df = pd.DataFrame({"name": ["A"], "momentum_score": [0.5]})  # no rank_ytd_delta_5d
    result = generate_ai.serialize_divergences(pd.DataFrame(), df)
    assert "Not enough history" in result


def test_divergences_fading():
    # strong momentum (>=0.60) but rank slipping (delta < 0)
    delta = pd.DataFrame({
        "name": ["Tech"],
        "momentum_score": [0.72],
        "rank_ytd_delta_5d": [-4.0],
    })
    result = generate_ai.serialize_divergences(pd.DataFrame(), delta)
    assert "Fading" in result
    assert "Tech" in result


def test_divergences_emerging():
    # rank jumping (>=3) but momentum below median
    delta = pd.DataFrame({
        "name": ["Up", "Strong"],
        "momentum_score": [0.20, 0.90],
        "rank_ytd_delta_5d": [6.0, 0.0],
    })
    result = generate_ai.serialize_divergences(pd.DataFrame(), delta)
    assert "Emerging" in result
    assert "Up" in result


def test_divergences_fragile_all_green():
    snap = pd.DataFrame({
        "name": ["Frag"],
        "perf_week": [1.0], "perf_month": [1.0], "perf_ytd": [1.0],
    })
    delta = pd.DataFrame({
        "name": ["Frag"],
        "momentum_score": [0.55],
        "rank_ytd_delta_5d": [0.0],
        "rank_agreement": [0.40],   # below 0.50 threshold
    })
    result = generate_ai.serialize_divergences(snap, delta)
    assert "Fragile all-green" in result
    assert "Frag" in result


def test_divergences_none_found(delta_df):
    # default fixture: Energy momentum high but delta positive; no divergences
    result = generate_ai.serialize_divergences(pd.DataFrame(), delta_df)
    assert "No notable divergences" in result


# ---------------------------------------------------------------------------
# build_note_prompt
# ---------------------------------------------------------------------------

def test_note_prompt_contains_date(snap_df, delta_df):
    prompt = generate_ai.build_note_prompt("sector", snap_df, delta_df, "2026-06-10")
    assert "2026-06-10" in prompt


def test_note_prompt_contains_group_name(snap_df, delta_df):
    prompt = generate_ai.build_note_prompt("sector", snap_df, delta_df, "2026-06-10")
    assert "sectors" in prompt


def test_note_prompt_industry_label(snap_df, delta_df):
    prompt = generate_ai.build_note_prompt("industry", snap_df, delta_df, "2026-06-10")
    assert "industries" in prompt


def test_note_prompt_requests_markdown_sections(snap_df, delta_df):
    """The note must ask for the TL;DR + the three signal-driven sections."""
    prompt = generate_ai.build_note_prompt("sector", snap_df, delta_df, "2026-06-10")
    assert "TL;DR" in prompt
    for header in ["## Strength", "## Movers & Momentum", "## Divergences"]:
        assert header in prompt
    # No forced-JSON instructions
    assert "JSON" not in prompt
    assert "response_schema" not in prompt


def test_note_prompt_embeds_computed_signals(snap_df, delta_df):
    """Prompt feeds our computed signal blocks, not a raw snapshot table."""
    prompt = generate_ai.build_note_prompt("sector", snap_df, delta_df, "2026-06-10")
    assert "STRENGTH SIGNALS" in prompt
    assert "DIVERGENCES" in prompt
    assert "Energy" in prompt


# ---------------------------------------------------------------------------
# build_phase_prompt
# ---------------------------------------------------------------------------

def test_phase_prompt_contains_date(snap_df, delta_df):
    prompt = generate_ai.build_phase_prompt(snap_df, delta_df, "2026-06-10")
    assert "2026-06-10" in prompt


def test_phase_prompt_lists_phases(snap_df, delta_df):
    prompt = generate_ai.build_phase_prompt(snap_df, delta_df, "2026-06-10")
    for phase in ["Early Cycle", "Mid Cycle", "Late Cycle", "Defensive"]:
        assert phase in prompt


def test_phase_prompt_is_plain_text(snap_df, delta_df):
    """Phase prompt asks for two plain-text lines, not JSON."""
    prompt = generate_ai.build_phase_prompt(snap_df, delta_df, "2026-06-10")
    assert "Label:" in prompt
    assert "Why:" in prompt
    assert "JSON" not in prompt


# ---------------------------------------------------------------------------
# parse_phase_response (plain-text Label: / Why:)
# ---------------------------------------------------------------------------

def test_parse_phase_structured():
    text = "Label: Late Cycle\nWhy: Energy leads while Utilities lag."
    result = generate_ai.parse_phase_response(text)
    assert result["label"] == "Late Cycle"
    assert "Energy" in result["reasoning"]


def test_parse_phase_case_insensitive_prefix():
    text = "LABEL: Mid Cycle\nWHY: Industrials and tech leading."
    result = generate_ai.parse_phase_response(text)
    assert result["label"] == "Mid Cycle"
    assert "Industrials" in result["reasoning"]


def test_parse_phase_fallback_first_line_is_label():
    result = generate_ai.parse_phase_response("Defensive\nUtilities and staples are bid.")
    assert result["label"] == "Defensive"
    assert "Utilities" in result["reasoning"]


def test_parse_phase_empty_label_when_blank():
    result = generate_ai.parse_phase_response("")
    assert result["label"] == ""
    assert result["reasoning"] == ""


# ---------------------------------------------------------------------------
# _call_api fake client helper
# ---------------------------------------------------------------------------

def _make_client(responses):
    """Return a fake client whose generate_content() yields responses in order.
    Each entry is either a string (success) or an exception instance (raise)."""
    from unittest.mock import MagicMock
    call_count = {"n": 0}

    def _generate_content(**_kwargs):
        idx = call_count["n"]
        call_count["n"] += 1
        r = responses[idx]
        if isinstance(r, Exception):
            raise r
        mock_resp = MagicMock()
        mock_resp.text = r
        return mock_resp

    client = MagicMock()
    client.models.generate_content.side_effect = _generate_content
    return client


def _make_routed_client(routes):
    """Return a fake client that routes responses by a substring found in the
    prompt, so tests don't depend on TASK_SPECS ordering. `routes` is a list of
    (marker, response) pairs; the first marker contained in the prompt wins."""
    from unittest.mock import MagicMock

    def _generate_content(**kwargs):
        prompt = kwargs.get("contents", "") or ""
        for marker, resp in routes:
            if marker in prompt:
                mock_resp = MagicMock()
                mock_resp.text = resp
                return mock_resp
        raise AssertionError(f"no route matched prompt: {prompt[:120]}")

    client = MagicMock()
    client.models.generate_content.side_effect = _generate_content
    return client


# Markers uniquely identifying each task's prompt (for _make_routed_client).
#
# Each marker is a short literal substring that appears exactly once in its
# prompt template.  If you rename a phrase in a prompt, update the matching
# marker here too — otherwise _make_routed_client will throw AssertionError
# ("no route matched prompt") and the test will fail with a confusing message.
#
# Where each marker lives in generate_ai.py:
#   _ROTMAP_MARK  → build_rotation_map_prompt() "PAIRING RULE:"
#   _WATCH_MARK   → build_watchlist_prompt()  "WATCHLIST CANDIDATES:"  (section header)
#   _RISK_MARK    → build_risk_radar_prompt() "risk-aware markets analyst"
#   _PHASE_MARK   → build_phase_prompt()      "Classic phases"
#   _NOTE_MARK    → build_note_prompt()       "concise daily note"
_ROTMAP_MARK = "PAIRING RULE"
_WATCH_MARK = "WATCHLIST CANDIDATES"
_RISK_MARK = "risk-aware markets analyst"
_PHASE_MARK = "Classic phases"
_NOTE_MARK = "concise daily note"
_BRIEF_MARK = "morning-after brief"
_GOOD_BRIEF = ("- **Tape:** SPY is drifting.\n- **Participation:** Narrow.\n"
               "- **Leadership:** Trucking leads.\n- **Picks:** None listed.\n"
               "- **Watch:** Nothing flagged.")

_BRIEFING_ROUTES = [
    (_ROTMAP_MARK, "- OUT: Utilities -> IN: Energy - momentum handoff"),
    (_WATCH_MARK, "- Energy - rs_cross: watch for RS confirmation"),
    (_RISK_MARK, "## Relative Strength\nEnergy beats SPY on 6/7.\n## Risks\n- No notable risks today."),
]


def test_gemini_model_is_pinned_version():
    assert generate_ai.GEMINI_MODEL == "gemini-3.8-flash"


# ---------------------------------------------------------------------------
# generate_for_group — freeform note + plain-text phase
# ---------------------------------------------------------------------------

def test_generate_for_group_stores_note_string(monkeypatch):
    """The note is stored verbatim as a plain string; sectors also get a phase dict."""
    from unittest.mock import MagicMock
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    generate_ai._reset_tracking()
    mock_genai = MagicMock()
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    snap = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Energy"],
        "perf_week": [2.0], "perf_month": [3.0], "perf_ytd": [5.0],
    })
    delta = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Energy"],
        "rank_ytd": [1.0], "rank_ytd_delta_5d": [2.0], "momentum_score": [0.8],
    })
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)

    note_md = "**TL;DR:** Energy leads.\n\n## Strength\n- Energy all-green"
    routes = [
        (_NOTE_MARK, note_md),
        (_PHASE_MARK, "Label: Late Cycle\nWhy: Energy leads."),
    ] + _BRIEFING_ROUTES
    client = _make_routed_client(routes)
    result = generate_ai.generate_for_group(client, "sector", "2026-06-11")

    assert result["note"] == note_md
    assert isinstance(result["note"], str)
    assert result["rotation_phase"] == {"label": "Late Cycle", "reasoning": "Energy leads."}
    # Focused briefing fields
    assert isinstance(result["rotation_map"], str) and "Energy" in result["rotation_map"]
    assert isinstance(result["watchlist"], str)
    assert result["risk_radar"]["relative_strength"].startswith("Energy beats")
    assert "No notable risks" in result["risk_radar"]["risks"]


def test_generate_for_group_industry_note_only(monkeypatch):
    """Industries get a note + briefing but no rotation_phase (sectors-only)."""
    from unittest.mock import MagicMock
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    generate_ai._reset_tracking()
    mock_genai = MagicMock()
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    snap = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Trucking"],
        "perf_week": [2.0], "perf_month": [3.0], "perf_ytd": [5.0],
    })
    delta = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Trucking"],
        "rank_ytd": [1.0], "rank_ytd_delta_5d": [2.0], "momentum_score": [0.8],
    })
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)

    routes = ([(_BRIEF_MARK, _GOOD_BRIEF), (_NOTE_MARK, "**TL;DR:** Trucking leads industries.")]
              + _BRIEFING_ROUTES)
    client = _make_routed_client(routes)
    result = generate_ai.generate_for_group(client, "industry", "2026-06-11")

    assert result["note"].startswith("**TL;DR:**")
    assert "rotation_phase" not in result  # sectors-only
    assert "rotation_map" in result and "watchlist" in result and "risk_radar" in result
    assert result["brief"] == _GOOD_BRIEF
    # note + rotation_map + watchlist + risk_radar + brief = 5 calls (no phase; brief
    # passes its check, so no retry)
    assert client.models.generate_content.call_count == 5


# ---------------------------------------------------------------------------
# TASK_SPECS and _expected_fields
# ---------------------------------------------------------------------------

def test_task_specs_has_expected_names():
    names = {s["name"] for s in generate_ai.TASK_SPECS}
    assert names == {"note", "rotation_phase", "rotation_map",
                     "watchlist", "risk_radar", "brief"}


def test_task_specs_focused_briefing_tasks_cover_both_groups():
    for name in ("rotation_map", "watchlist", "risk_radar"):
        spec = next(s for s in generate_ai.TASK_SPECS if s["name"] == name)
        assert "sector" in spec["group_types"]
        assert "industry" in spec["group_types"]
        assert spec.get("pass_group_type") is True


def test_task_specs_structured_tasks_have_parsers():
    for name in ("risk_radar",):
        spec = next(s for s in generate_ai.TASK_SPECS if s["name"] == name)
        assert callable(spec.get("parse"))


def test_task_specs_note_covers_both_group_types():
    spec = next(s for s in generate_ai.TASK_SPECS if s["name"] == "note")
    assert "sector" in spec["group_types"]
    assert "industry" in spec["group_types"]
    assert spec.get("pass_group_type") is True
    # No JSON-schema machinery anymore
    assert "response_schema" not in spec
    assert "use_json_schema" not in spec


def test_task_specs_rotation_phase_sector_only():
    spec = next(s for s in generate_ai.TASK_SPECS if s["name"] == "rotation_phase")
    assert spec["group_types"] == ("sector",)
    assert "response_schema" not in spec


def test_expected_fields_includes_focused_briefing_for_both_groups():
    fields = set(generate_ai._expected_fields())
    assert fields == {
        "sectors.note", "sectors.rotation_phase",
        "sectors.rotation_map", "sectors.watchlist", "sectors.risk_radar",
        "industries.note", "industries.rotation_map",
        "industries.watchlist", "industries.risk_radar", "industries.brief",
    }


def test_generate_for_group_empty_snapshot_returns_existing(monkeypatch):
    """Empty snapshot returns existing dict unchanged and records no_data/skipped."""
    generate_ai._reset_tracking()
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: pd.DataFrame())
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: pd.DataFrame())

    existing = {"note": "old note"}
    client = _make_client([])
    result = generate_ai.generate_for_group(client, "sector", "2026-06-11", existing=existing)

    assert result == existing
    assert client.models.generate_content.call_count == 0
    assert generate_ai._field_log["sectors.note"]["status"] == "skipped"
    assert generate_ai._field_log["sectors.rotation_phase"]["status"] == "no_data"


def test_generate_for_group_industry_empty_snapshot_records_no_data(monkeypatch):
    """Industry empty snapshot records no_data for the note."""
    generate_ai._reset_tracking()
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: pd.DataFrame())
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: pd.DataFrame())

    client = _make_client([])
    generate_ai.generate_for_group(client, "industry", "2026-06-11")

    assert client.models.generate_content.call_count == 0
    assert generate_ai._field_log["industries.note"]["status"] == "no_data"


def test_call_api_happy_path(monkeypatch):
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    client = _make_client(["  hello world  "])
    result = generate_ai._call_api(client, "prompt")
    assert result.text == "hello world"
    assert isinstance(result.latency, float) and result.latency >= 0
    assert isinstance(result.usage, dict)


def test_call_api_retries_on_quota_error(monkeypatch):
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    sleep_calls = []
    monkeypatch.setattr("time.sleep", lambda s: sleep_calls.append(s))
    client = _make_client([Exception("429 quota exceeded"), "ok"])
    result = generate_ai._call_api(client, "prompt")
    assert result.text == "ok"
    assert len(sleep_calls) >= 1  # slept before retry


def test_call_api_reraises_non_quota_exception_immediately(monkeypatch):
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    client = _make_client([ValueError("unrelated error")])
    with pytest.raises(ValueError, match="unrelated error"):
        generate_ai._call_api(client, "prompt")
    assert client.models.generate_content.call_count == 1


def test_call_api_reraises_after_max_retries(monkeypatch):
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    quota_err = Exception("429 quota exceeded")
    client = _make_client([quota_err] * 4)  # fail all 4 attempts (0..3)
    with pytest.raises(Exception, match="429"):
        generate_ai._call_api(client, "prompt", max_retries=3)
    assert client.models.generate_content.call_count == 4  # initial + 3 retries


def test_call_api_always_passes_config_kwarg(monkeypatch):
    """Every call now carries a config (thinking level + output ceiling apply to all)."""
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    client = _make_client(["result"])
    generate_ai._call_api(client, "prompt")
    call_kwargs = client.models.generate_content.call_args[1]
    assert "config" in call_kwargs  # config is no longer conditional


def test_call_api_config_has_no_schema_but_sets_cap_and_thinking(monkeypatch):
    """Freeform mode: temperature + default output cap + thinking level; never a JSON schema."""
    from unittest.mock import MagicMock
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)

    mock_config_instance = MagicMock()
    mock_types = MagicMock()
    mock_types.GenerateContentConfig.return_value = mock_config_instance
    mock_genai_module = MagicMock()
    mock_genai_module.types = mock_types
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai_module)

    client = _make_client(["result"])
    result = generate_ai._call_api(client, "prompt", generation_config={"temperature": 0.2})

    assert result.text == "result"
    mock_types.GenerateContentConfig.assert_called_once()
    ctor_kwargs = mock_types.GenerateContentConfig.call_args[1]
    assert ctor_kwargs["temperature"] == 0.2
    assert "response_mime_type" not in ctor_kwargs
    assert "response_schema" not in ctor_kwargs
    # AI-WALLET: an anti-truncation cap and a thinking level are now always present.
    assert ctor_kwargs["max_output_tokens"] == generate_ai.DEFAULT_MAX_OUTPUT_TOKENS
    assert "thinking_config" in ctor_kwargs

    call_kwargs = client.models.generate_content.call_args[1]
    assert call_kwargs["config"] is mock_config_instance


# ---------------------------------------------------------------------------
# AI-WALLET: config builder, call ceiling, usage capture, kill switch
# ---------------------------------------------------------------------------

def test_build_call_config_defaults_use_real_sdk():
    """Against the real pinned SDK: LOW thinking + 2048 cap wired onto the config."""
    cfg = generate_ai._build_call_config(None)
    assert cfg.max_output_tokens == generate_ai.DEFAULT_MAX_OUTPUT_TOKENS
    # ThinkingLevel enum stringifies to include the level name (e.g. "...LOW").
    assert "LOW" in str(cfg.thinking_config.thinking_level).upper()


def test_build_call_config_spec_overrides_win():
    """A TASK_SPEC may override thinking_level and max_output_tokens."""
    cfg = generate_ai._build_call_config(
        {"temperature": 0.1, "thinking_level": "high", "max_output_tokens": 512}
    )
    assert cfg.temperature == 0.1
    assert cfg.max_output_tokens == 512
    assert "HIGH" in str(cfg.thinking_config.thinking_level).upper()


def test_call_api_runaway_guard_trips_at_ceiling(monkeypatch):
    """At the per-run call ceiling, _call_api raises RunawayGuardError without an API call."""
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr(generate_ai, "_api_call_count", generate_ai.MAX_API_CALLS_PER_RUN)
    client = _make_client(["nope"])
    with pytest.raises(generate_ai.RunawayGuardError):
        generate_ai._call_api(client, "prompt")
    client.models.generate_content.assert_not_called()


def test_extract_usage_captures_thoughts_and_raw():
    """_extract_usage surfaces thoughts_tokens and a full model_dump, not just 3 fields."""
    class _Meta:
        prompt_token_count = 800
        candidates_token_count = 250
        thoughts_token_count = 1900
        cached_content_token_count = 0
        total_token_count = 2950

        def model_dump(self, exclude_none=False):
            return {
                "prompt_token_count": 800, "candidates_token_count": 250,
                "thoughts_token_count": 1900, "total_token_count": 2950,
            }

    class _Resp:
        usage_metadata = _Meta()

    usage = generate_ai._extract_usage(_Resp())
    assert usage["prompt_tokens"] == 800
    assert usage["output_tokens"] == 250
    assert usage["thoughts_tokens"] == 1900
    assert usage["total_tokens"] == 2950
    assert usage["raw"]["thoughts_token_count"] == 1900


def test_extract_usage_missing_metadata_returns_empty():
    class _Resp:
        usage_metadata = None
    assert generate_ai._extract_usage(_Resp()) == {}


def test_write_run_artifacts_records_tokens_and_cost(tmp_path, monkeypatch):
    """The run-log entry carries actual summed tokens + a dollar cost from real usage."""
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "GEMINI_MODEL", "gemini-3.8-flash")
    generate_ai._reset_tracking()
    generate_ai._capture_log["sectors.note"] = {
        "usage": {"prompt_tokens": 700, "output_tokens": 260, "thoughts_tokens": 2100,
                  "total_tokens": 3060}}
    generate_ai._capture_log["industries.note"] = {
        "usage": {"prompt_tokens": 650, "output_tokens": 240, "thoughts_tokens": 1900,
                  "total_tokens": 2790}}

    generate_ai._write_run_artifacts("complete", False, 12.3, "2026-10-05")

    lines = (tmp_path / "ai_run_log.jsonl").read_text().strip().splitlines()
    entry = json.loads(lines[-1])
    assert entry["tokens"]["prompt_tokens"] == 1350
    assert entry["tokens"]["thoughts_tokens"] == 4000
    assert entry["cost_priced"] is True
    # billed output = (260+2100)+(240+1900)=4500 @ $3.75/1M; input 1350 @ $0.75/1M
    assert entry["cost_usd"] == pytest.approx(4500 / 1e6 * 3.75 + 1350 / 1e6 * 0.75, abs=1e-6)


def test_write_spend_summary_month_to_date(tmp_path, monkeypatch):
    """spend.json sums the month's logged cost and counts priced vs total runs."""
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    log = tmp_path / "ai_run_log.jsonl"
    log.write_text(
        json.dumps({"date": "2026-10-01", "cost_usd": 0.09, "outcome": "complete",
                    "tokens": {"prompt_tokens": 1}}) + "\n"
        + json.dumps({"date": "2026-10-02", "cost_usd": 0.08, "outcome": "complete"}) + "\n"
        + json.dumps({"date": "2026-09-30", "cost_usd": 5.0, "outcome": "complete"}) + "\n"
        + json.dumps({"date": "2026-10-03", "outcome": "skipped"}) + "\n"  # no cost field
    )
    generate_ai._write_spend_summary("2026-10-03")
    summary = json.loads((tmp_path / "ai" / "spend.json").read_text())
    assert summary["month"] == "2026-10"
    assert summary["month_to_date_usd"] == pytest.approx(0.17, abs=1e-6)  # Sept excluded
    assert summary["runs"] == 3          # three October entries
    assert summary["runs_with_cost"] == 2
    assert summary["last_run"]["outcome"] == "skipped"


def _sig_frames():
    snap = pd.DataFrame({"date": [pd.Timestamp("2026-10-05").date()], "name": ["Energy"],
                         "perf_week": [1.0], "perf_month": [2.0], "perf_quarter": [2.0],
                         "perf_half": [2.0], "perf_ytd": [3.0]})
    delta = pd.DataFrame({"date": [pd.Timestamp("2026-10-05").date()], "name": ["Energy"],
                          "rank_ytd": [1.0], "rank_ytd_delta_5d": [1.0], "momentum_score": [0.5]})
    return snap, delta


def test_input_signature_stable_and_sensitive(monkeypatch):
    snap, delta = _sig_frames()
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)
    s1 = generate_ai._compute_input_signature("2026-10-05")
    assert s1 == generate_ai._compute_input_signature("2026-10-05")  # deterministic

    delta2 = delta.copy()
    delta2.loc[0, "momentum_score"] = 0.9  # different input data
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta2)
    assert generate_ai._compute_input_signature("2026-10-05") != s1


def test_main_dedupe_skips_when_inputs_unchanged(tmp_path, monkeypatch):
    """A re-trigger with byte-identical inputs to a complete prior output skips, no API."""
    monkeypatch.setattr(sys, "argv", ["generate_ai"])
    monkeypatch.delenv("AI_DISABLED", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    snap, delta = _sig_frames()
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    monkeypatch.setattr(generate_ai, "_is_complete", lambda d: True)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path)
    recorded = {}
    monkeypatch.setattr(generate_ai, "_write_run_artifacts",
                        lambda outcome, *a, **k: recorded.setdefault("outcome", outcome))
    # If dedupe fails, main reaches backend setup — make that path loud instead of silent.
    monkeypatch.setattr(generate_ai, "_write_capture_tiers",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("reached generation")))

    sig = generate_ai._compute_input_signature("2026-10-05")
    (tmp_path / "2026-10-05.json").write_text(json.dumps(
        {"date": "2026-10-05", "model": "gemini-3.8-flash",
         "input_signature": sig, "sectors": {"note": "x"}}))

    with pytest.raises(SystemExit) as exc:
        generate_ai.main()
    assert exc.value.code == 0
    assert recorded["outcome"] == "skipped_unchanged"


def test_main_kill_switch_exits_without_backend(monkeypatch):
    """AI_DISABLED=1 makes main() exit 0 before any client/backend setup."""
    monkeypatch.setattr(sys, "argv", ["generate_ai"])
    monkeypatch.setenv("AI_DISABLED", "1")
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: pd.DataFrame())
    recorded = {}
    monkeypatch.setattr(generate_ai, "_write_run_artifacts",
                        lambda outcome, *a, **k: recorded.setdefault("outcome", outcome))
    # If the kill switch fails, main() would try to import/create a client — make that loud.
    monkeypatch.setattr(generate_ai, "_has_new_delta_data",
                        lambda _: (_ for _ in ()).throw(AssertionError("reached delta check")))
    with pytest.raises(SystemExit) as exc:
        generate_ai.main()
    assert exc.value.code == 0
    assert recorded["outcome"] == "disabled"


# ---------------------------------------------------------------------------
# _update_index
# ---------------------------------------------------------------------------

def test_update_index_creates_file_if_missing(tmp_path):
    idx = _run_update_index(tmp_path, "2026-06-11", "complete", {"generated_at": "2026-06-11T22:00:00Z"})
    assert len(idx["entries"]) == 1
    assert idx["entries"][0]["date"] == "2026-06-11"
    assert idx["entries"][0]["status"] == "complete"


def _run_update_index(tmp_path, date_str, status, output):
    orig = generate_ai.AI_DIR
    generate_ai.AI_DIR = tmp_path
    generate_ai._update_index(date_str, status, output)
    generate_ai.AI_DIR = orig
    return json.loads((tmp_path / "index.json").read_text())


def test_update_index_upserts_same_date(tmp_path):
    out = {"generated_at": "2026-06-11T22:00:00Z"}
    _run_update_index(tmp_path, "2026-06-11", "partial", out)
    idx = _run_update_index(tmp_path, "2026-06-11", "complete", out)
    dates = [e["date"] for e in idx["entries"]]
    assert dates.count("2026-06-11") == 1
    assert idx["entries"][0]["status"] == "complete"


def test_update_index_newest_first(tmp_path):
    out = {"generated_at": ""}
    for d in ["2026-06-09", "2026-06-11", "2026-06-10"]:
        _run_update_index(tmp_path, d, "complete", out)
    idx = json.loads((tmp_path / "index.json").read_text())
    dates = [e["date"] for e in idx["entries"]]
    assert dates == sorted(dates, reverse=True)


def test_update_index_trims_to_90(tmp_path):
    orig = generate_ai.AI_DIR
    generate_ai.AI_DIR = tmp_path
    # Seed with 90 existing entries
    entries = [{"date": f"2025-{i:04d}", "status": "complete"} for i in range(90)]
    (tmp_path / "index.json").write_text(json.dumps({"entries": entries}))
    generate_ai._update_index("2026-06-11", "complete", {"generated_at": ""})
    generate_ai.AI_DIR = orig
    idx = json.loads((tmp_path / "index.json").read_text())
    assert len(idx["entries"]) == 90


def test_update_index_corrupt_file_fallback(tmp_path):
    (tmp_path / "index.json").write_text("NOTJSON")
    idx = _run_update_index(tmp_path, "2026-06-11", "complete", {"generated_at": ""})
    assert len(idx["entries"]) == 1
    assert idx["entries"][0]["date"] == "2026-06-11"


def test_update_index_rotation_phase_extracted(tmp_path):
    output = {
        "generated_at": "2026-06-11T22:00:00Z",
        "sectors": {
            "rotation_phase": {"label": "Late Cycle", "reasoning": "Energy leads."}
        },
    }
    idx = _run_update_index(tmp_path, "2026-06-11", "complete", output)
    assert idx["entries"][0]["rotation_phase"] == "Late Cycle"


def test_update_index_missing_rotation_phase(tmp_path):
    idx = _run_update_index(tmp_path, "2026-06-11", "complete", {"generated_at": ""})
    assert idx["entries"][0]["rotation_phase"] == ""


def test_main_exits_zero_without_api_key(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0


def _write_snap_csv(sectors_dir, snap_date):
    import csv
    snap_csv = sectors_dir / "snapshots.csv"
    with open(snap_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "name", "perf_week", "perf_ytd"])
        writer.writeheader()
        writer.writerow({"date": snap_date, "name": "Energy", "perf_week": "1.0", "perf_ytd": "5.0"})


def test_main_uses_snapshot_date_not_today(monkeypatch, tmp_path):
    """AI file name must match the latest snapshot date, not date.today().

    The workflow starts at 22:00 UTC but rate-limit retries can push the AI
    step past midnight UTC, making date.today() return the next calendar day
    while the snapshot CSV still holds the prior market date.
    """
    snap_date = "2026-06-10"  # market date, intentionally not today
    sectors_dir = tmp_path / "sectors"
    sectors_dir.mkdir(parents=True)
    _write_snap_csv(sectors_dir, snap_date)

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    artifact_calls = []
    monkeypatch.setattr(generate_ai, "_write_run_artifacts",
                        lambda *args: artifact_calls.append(args))

    with pytest.raises(SystemExit):
        generate_ai.main()

    assert artifact_calls, "expected _write_run_artifacts to be called"
    assert artifact_calls[0][3] == snap_date, (
        f"AI date should be snapshot date {snap_date!r}, got {artifact_calls[0][3]!r}"
    )


def test_main_falls_back_to_today_when_no_snapshot(monkeypatch, tmp_path):
    """With no snapshot data, date falls back to date.today() — no crash."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    # Simulate missing snapshot by returning empty DataFrame
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: pd.DataFrame())
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    artifact_calls = []
    monkeypatch.setattr(generate_ai, "_write_run_artifacts",
                        lambda *args: artifact_calls.append(args))

    with pytest.raises(SystemExit):
        generate_ai.main()

    assert artifact_calls, "expected _write_run_artifacts to be called"
    date_used = artifact_calls[0][3]
    # Should be a valid YYYY-MM-DD string (date.today() fallback)
    assert len(date_used) == 10 and date_used[4] == "-" and date_used[7] == "-"


def test_main_falls_back_to_today_when_snapshot_dates_all_invalid(monkeypatch, tmp_path):
    """Snapshot with all-unparseable dates → load_latest_snapshot returns empty → fallback, no crash."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    # load_latest_snapshot returns empty when all dates are NaT (filters to latest == NaT → empty)
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: pd.DataFrame())
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    artifact_calls = []
    monkeypatch.setattr(generate_ai, "_write_run_artifacts",
                        lambda *args: artifact_calls.append(args))

    with pytest.raises(SystemExit):
        generate_ai.main()

    date_used = artifact_calls[0][3]
    assert len(date_used) == 10 and date_used[4] == "-" and date_used[7] == "-"


# ---------------------------------------------------------------------------
# skip-trap: empty results must not write a file
# ---------------------------------------------------------------------------

def test_main_does_not_write_file_when_all_calls_fail(monkeypatch, tmp_path):
    # Simulate a total API outage: generate_for_group returns {} for both groups.
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "generate_for_group", lambda *_, **__: {})
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    # Inject a fake google.genai so the lazy import inside main() succeeds.
    mock_genai = MagicMock()
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0
    # No dated JSON file should have been written — allows the next run to retry
    assert not any((tmp_path / "ai").glob("????-??-??.json"))


# ---------------------------------------------------------------------------
# _is_complete
# ---------------------------------------------------------------------------

def test_is_complete_returns_true_for_full_data():
    _briefing = {"rotation_map": "r",
                 "watchlist": "w", "risk_radar": {"risks": "k"}}
    data = {
        "sectors": {
            "note": "Some markdown note",
            "rotation_phase": {"label": "Defensive", "reasoning": "..."},
            **_briefing,
        },
        "industries": {"note": "Industry note", "brief": "b", **_briefing},
    }
    assert generate_ai._is_complete(data) is True


def test_is_complete_returns_false_for_missing_note():
    data = {
        "sectors": {"rotation_phase": {"label": "Defensive", "reasoning": "..."}},
        "industries": {"note": "Industry note"},
    }
    assert generate_ai._is_complete(data) is False


def test_is_complete_returns_false_for_missing_industries_note():
    data = {
        "sectors": {
            "note": "Some markdown note",
            "rotation_phase": {"label": "Defensive", "reasoning": "..."},
        },
        "industries": {},
    }
    assert generate_ai._is_complete(data) is False


def test_is_complete_returns_false_for_actual_partial_file():
    data = {
        "sectors": {"note": "Defensive sectors leading..."},
        "industries": {},
    }
    assert generate_ai._is_complete(data) is False


# ---------------------------------------------------------------------------
# _missing_fields
# ---------------------------------------------------------------------------

def test_missing_fields_empty_data():
    missing = generate_ai._missing_fields({})
    assert set(missing) == {
        "sectors.note", "sectors.rotation_phase",
        "sectors.rotation_map", "sectors.watchlist", "sectors.risk_radar",
        "industries.note", "industries.rotation_map",
        "industries.watchlist", "industries.risk_radar", "industries.brief",
    }


def test_missing_fields_partial_file():
    data = {
        "sectors": {"note": "Some text"},
        "industries": {},
    }
    missing = generate_ai._missing_fields(data)
    assert "sectors.rotation_phase" in missing
    assert "industries.note" in missing
    assert "sectors.note" not in missing


def test_missing_fields_complete_data():
    _briefing = {"rotation_map": "r",
                 "watchlist": "w", "risk_radar": {"risks": "k"}}
    data = {
        "sectors": {
            "note": "text",
            "rotation_phase": {"label": "Defensive", "reasoning": "..."},
            **_briefing,
        },
        "industries": {"note": "text", "brief": "b", **_briefing},
    }
    assert generate_ai._missing_fields(data) == []


# ---------------------------------------------------------------------------
# generate_for_group skips already-present fields
# ---------------------------------------------------------------------------

def test_generate_for_group_skips_existing_note(monkeypatch):
    from unittest.mock import MagicMock
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    generate_ai._reset_tracking()
    mock_genai = MagicMock()
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    # Supply every field except rotation_phase so only that one call is made
    existing = {
        "note": "Already written note",
        "rotation_map": "x",
        "watchlist": "y", "risk_radar": {"risks": "z"},
    }
    client = _make_client(["Label: Late Cycle\nWhy: Energy leads."])

    snap = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Energy"],
        "perf_week": [2.0], "perf_month": [3.0], "perf_ytd": [5.0],
    })
    delta = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Energy"],
        "rank_ytd": [1.0], "rank_ytd_delta_5d": [2.0], "momentum_score": [0.8],
    })
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)

    result = generate_ai.generate_for_group(client, "sector", "2026-06-11", existing=existing)

    # Note was pre-existing — should NOT have been regenerated
    assert result["note"] == "Already written note"
    # API was called for rotation_phase only (1 call, not 2)
    assert client.models.generate_content.call_count == 1
    assert generate_ai._field_log["sectors.note"]["status"] == "skipped"
    assert generate_ai._field_log["sectors.note"]["was_new"] is False


# ---------------------------------------------------------------------------
# main() incremental completion
# ---------------------------------------------------------------------------

def test_main_completes_partial_file(monkeypatch, tmp_path):
    """Re-running with a partial file passes existing fields to generate_for_group (incremental)."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    # Write the partial file (only sectors.note present)
    import datetime as _dt
    today = _dt.date.today().isoformat()
    (tmp_path / "ai").mkdir(parents=True)
    partial = {
        "date": today,
        "generated_at": "2026-06-11T04:30:50Z",
        "model": "gemini-flash-latest",
        "sectors": {"note": "Existing note"},
        "industries": {},
    }
    with open(tmp_path / "ai" / f"{today}.json", "w") as f:
        json.dump(partial, f)

    call_log = []
    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        call_log.append((group_type, list(existing.keys()) if existing else []))
        _b = {"rotation_map": "r",
              "watchlist": "w", "risk_radar": {"risks": "k"}}
        if group_type == "sector":
            return {
                "note": "Sector note",
                "rotation_phase": {"label": "Defensive", "reasoning": "test"},
                **_b,
            }
        return {"note": "Industry note", "brief": "b", **_b}

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    generate_ai.main()

    with open(tmp_path / "ai" / f"{today}.json") as f:
        result = json.load(f)

    assert result["sectors"]["note"] == "Sector note"
    assert isinstance(result["sectors"]["rotation_phase"], dict)
    assert result["industries"]["note"] == "Industry note"

    assert call_log[0][0] == "sector"
    assert call_log[1][0] == "industry"
    # With incremental loading: sectors existing has "note" key from partial file
    assert "note" in call_log[0][1]
    # industries existing is empty (no fields in partial industries)
    assert call_log[1][1] == []

    assert (tmp_path / "ai_run_summary.json").exists()
    with open(tmp_path / "ai_run_summary.json") as f:
        summary = json.load(f)
    assert summary["outcome"] == "complete"


def test_main_force_regenerates_complete_file(monkeypatch, tmp_path):
    '''Verify we force-regenerate even when file is complete. No caching ai insights. '''
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    import datetime as _dt
    today = _dt.date.today().isoformat()
    (tmp_path / "ai").mkdir(parents=True)
    complete = {
        "date": today,
        "generated_at": "2026-06-11T04:30:50Z",
        "model": "gemini-flash-latest",
        "sectors": {
            "note": "text",
            "rotation_phase": {"label": "Defensive", "reasoning": "..."},
        },
        "industries": {"note": "Industry text"},
    }
    with open(tmp_path / "ai" / f"{today}.json", "w") as f:
        json.dump(complete, f)

    generate_called = []
    def mock_generate(*_, **__):
        generate_called.append(True)
        # Return full data so outcome is "complete" not "failed"
        _b = {"rotation_map": "r",
              "watchlist": "w", "risk_radar": {"risks": "k"}}
        if len(generate_called) == 1:  # sector call
            return {
                "note": "Sector content",
                "rotation_phase": {"label": "Early Cycle", "reasoning": "test"},
                **_b,
            }
        else:  # industry call
            return {"note": "Industry content", "brief": "b", **_b}
    monkeypatch.setattr(generate_ai, "generate_for_group", mock_generate)
    # Mock both parent and child so import succeeds even without google-genai installed.
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    # main() completes normally (no SystemExit) since content is generated
    generate_ai.main()

    # generate_for_group MUST be called — we always force regenerate now
    assert generate_called == [True, True]  # called for sector and industry

    with open(tmp_path / "ai_run_summary.json") as f:
        summary = json.load(f)
    assert summary["outcome"] == "complete"  # regenerated, not skipped


# Error handling tests for transient API failures
def test_call_api_retries_on_empty_response(monkeypatch):
    """Test that empty response.text is treated as retryable error."""
    from unittest.mock import MagicMock

    client = MagicMock()
    # First two calls return empty text, third succeeds
    response_empty = MagicMock()
    response_empty.text = None
    response_ok = MagicMock()
    response_ok.text = "Energy leads."

    client.models.generate_content.side_effect = [response_empty, response_empty, response_ok]
    monkeypatch.setattr(generate_ai, "_INTER_CALL_DELAY", 0)
    monkeypatch.setattr(generate_ai, "_RETRY_BASE_DELAY", 0)

    result = generate_ai._call_api(client, "prompt", max_retries=3)
    assert result.text == "Energy leads."
    assert client.models.generate_content.call_count == 3


def test_call_api_retries_on_whitespace_response(monkeypatch):
    """Test that whitespace-only response.text is treated as retryable error."""
    from unittest.mock import MagicMock

    client = MagicMock()
    response_ws = MagicMock()
    response_ws.text = "   \n\n  "
    response_ok = MagicMock()
    response_ok.text = "Energy leads."

    client.models.generate_content.side_effect = [response_ws, response_ok]
    monkeypatch.setattr(generate_ai, "_INTER_CALL_DELAY", 0)
    monkeypatch.setattr(generate_ai, "_RETRY_BASE_DELAY", 0)

    result = generate_ai._call_api(client, "prompt", max_retries=3)
    assert result.text == "Energy leads."


# ---------------------------------------------------------------------------
# _has_new_delta_data
# ---------------------------------------------------------------------------

def _write_delta_csv(delta_dir: Path, date_str: str) -> None:
    delta_dir.mkdir(parents=True, exist_ok=True)
    csv_path = delta_dir / "deltas.csv"
    csv_path.write_text(f"date,name,rank_week\n{date_str},Energy,1\n")


def test_has_new_delta_data_true_when_sectors_has_date(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    _write_delta_csv(tmp_path / "sectors", "2026-06-13")
    assert generate_ai._has_new_delta_data("2026-06-13") is True


def test_has_new_delta_data_true_when_only_industries_has_date(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    # sectors CSV has older date; industries has today
    _write_delta_csv(tmp_path / "sectors", "2026-06-12")
    _write_delta_csv(tmp_path / "industries", "2026-06-13")
    assert generate_ai._has_new_delta_data("2026-06-13") is True


def test_has_new_delta_data_false_when_neither_has_date(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    _write_delta_csv(tmp_path / "sectors", "2026-06-12")
    _write_delta_csv(tmp_path / "industries", "2026-06-12")
    assert generate_ai._has_new_delta_data("2026-06-13") is False


def test_has_new_delta_data_false_when_csvs_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    # No CSVs at all
    assert generate_ai._has_new_delta_data("2026-06-13") is False


def test_has_new_delta_data_false_and_warns_on_corrupt_csv(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    sectors_dir = tmp_path / "sectors"
    sectors_dir.mkdir(parents=True)
    # Write a CSV without the "date" column — causes usecols KeyError
    (sectors_dir / "deltas.csv").write_text("name,rank_week\nEnergy,1\n")
    result = generate_ai._has_new_delta_data("2026-06-13")
    assert result is False
    captured = capsys.readouterr()
    assert "WARNING" in captured.out


# ---------------------------------------------------------------------------
# main() skip gate — force flag and env var
# ---------------------------------------------------------------------------

def test_main_skips_when_no_delta_data(monkeypatch, tmp_path):
    """main() exits 0 with outcome=skipped when no delta data and force=False."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: False)

    artifact_calls = []
    monkeypatch.setattr(generate_ai, "_write_run_artifacts",
                        lambda *args: artifact_calls.append(args))

    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()

    assert exc_info.value.code == 0
    assert artifact_calls, "expected _write_run_artifacts to be called"
    assert artifact_calls[0][0] == "skipped"


def test_main_force_flag_bypasses_skip(monkeypatch, tmp_path):
    """--force-ai flag causes generation even when _has_new_delta_data returns False."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: False)

    generate_called = []
    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        generate_called.append(group_type)
        if group_type == "sector":
            return {
                "briefing": "text",
                "rotation_phase": {"label": "Defensive", "reasoning": "test"},
                "watchlist": [{"name": "Energy", "thesis": "ok"}],
            }
        return {
            "briefing": "text",
            "rotation_phase": {"label": "Tech", "reasoning": "test"},
            "watchlist": [{"name": "Software", "thesis": "ok"}],
        }

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    import sys as _sys
    orig_argv = _sys.argv
    _sys.argv = [orig_argv[0], "--force-ai"]
    try:
        (tmp_path / "ai").mkdir(parents=True)
        generate_ai.main()
    finally:
        _sys.argv = orig_argv

    assert "sector" in generate_called


def test_main_force_env_var_bypasses_skip(monkeypatch, tmp_path):
    """FORCE_AI=1 env var causes generation even when _has_new_delta_data returns False."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv("FORCE_AI", "1")
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: False)

    generate_called = []
    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        generate_called.append(group_type)
        if group_type == "sector":
            return {
                "briefing": "text",
                "rotation_phase": {"label": "Defensive", "reasoning": "test"},
                "watchlist": [{"name": "Energy", "thesis": "ok"}],
            }
        return {
            "briefing": "text",
            "rotation_phase": {"label": "Tech", "reasoning": "test"},
            "watchlist": [{"name": "Software", "thesis": "ok"}],
        }

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    (tmp_path / "ai").mkdir(parents=True)
    generate_ai.main()

    assert "sector" in generate_called


# ---------------------------------------------------------------------------
# Fix 1: Incremental loading — complete files are regenerated fresh
# ---------------------------------------------------------------------------

def test_main_regenerates_complete_file_fresh(monkeypatch, tmp_path):
    """Complete file: main() regenerates all fields (no skip). was_incremental=False."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    import datetime as _dt
    today = _dt.date.today().isoformat()
    (tmp_path / "ai").mkdir(parents=True)
    _b = {"rotation_map": "r",
          "watchlist": "w", "risk_radar": {"risks": "k"}}
    complete = {
        "date": today,
        "sectors": {"note": "old", "rotation_phase": {"label": "Defensive", "reasoning": "x"}, **_b},
        "industries": {"note": "old", "brief": "old", **_b},
    }
    (tmp_path / "ai" / f"{today}.json").write_text(json.dumps(complete))

    call_log = []
    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        call_log.append((group_type, dict(existing or {})))
        if group_type == "sector":
            return {"note": "fresh", "rotation_phase": {"label": "Early Cycle", "reasoning": "x"}}
        return {"note": "fresh-ind"}

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    generate_ai.main()

    # Both groups regenerated (not skipped)
    assert len(call_log) == 2
    # existing passed to generate_for_group is empty (complete file not loaded as incremental)
    assert call_log[0][1] == {}
    assert call_log[1][1] == {}


def test_main_partial_file_corrupt_json_falls_back_to_full_generation(monkeypatch, tmp_path):
    """Corrupt partial file falls back to full generation, no crash."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    import datetime as _dt
    today = _dt.date.today().isoformat()
    (tmp_path / "ai").mkdir(parents=True)
    (tmp_path / "ai" / f"{today}.json").write_text("NOT VALID JSON {{{")

    call_log = []
    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        call_log.append((group_type, dict(existing or {})))
        if group_type == "sector":
            return {"briefing": "text", "rotation_phase": {"label": "Defensive", "reasoning": "x"},
                    "watchlist": [{"name": "E", "thesis": "ok"}]}
        return {"briefing": "text", "rotation_phase": {"label": "Tech", "reasoning": "x"},
                "watchlist": [{"name": "S", "thesis": "ok"}]}

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    generate_ai.main()  # must not crash

    # Falls back to full generation with empty existing
    assert len(call_log) == 2
    assert call_log[0][1] == {}


# ---------------------------------------------------------------------------
# Fix 2: DailyQuotaExhaustedError — detection and abort
# ---------------------------------------------------------------------------

def test_call_api_raises_daily_quota_error_without_retrying(monkeypatch):
    """When Gemini returns GenerateRequestsPerDayPerProjectPerModel error, raise immediately, no retry."""
    daily_quota_err = Exception(
        "429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': "
        "'Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, "
        "limit: 20, model: gemini-2.5-flash', 'status': 'RESOURCE_EXHAUSTED', 'details': [{"
        "'@type': 'type.googleapis.com/google.rpc.QuotaFailure', 'violations': [{"
        "'quotaMetric': 'generativelanguage.googleapis.com/generate_content_free_tier_requests', "
        "'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier'}]}]}}"
    )
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    sleep_calls = []
    monkeypatch.setattr("time.sleep", lambda s: sleep_calls.append(s))
    generate_ai._reset_tracking()
    client = _make_client([daily_quota_err])

    with pytest.raises(generate_ai.DailyQuotaExhaustedError):
        generate_ai._call_api(client, "prompt")

    # Only ONE API call — no retries
    assert client.models.generate_content.call_count == 1
    # No sleep for retries
    assert sleep_calls == []
    # rate_limit_hits not incremented for daily quota errors
    assert generate_ai._rate_limit_hits == 0


def test_call_api_retries_per_minute_quota_not_daily(monkeypatch):
    """Per-minute rate limit (no 'GenerateRequestsPerDayPerProjectPerModel') should still retry."""
    per_minute_err = Exception(
        "429 RESOURCE_EXHAUSTED. Quota exceeded for metric: "
        "generativelanguage.googleapis.com/generate_content_requests_per_minute"
    )
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    sleep_calls = []
    monkeypatch.setattr("time.sleep", lambda s: sleep_calls.append(s))
    generate_ai._reset_tracking()
    client = _make_client([per_minute_err, "ok"])

    result = generate_ai._call_api(client, "prompt")
    assert result.text == "ok"
    assert client.models.generate_content.call_count == 2
    assert len(sleep_calls) >= 1
    assert generate_ai._rate_limit_hits == 1


def test_generate_for_group_propagates_daily_quota_error(monkeypatch):
    """DailyQuotaExhaustedError raised inside generate_for_group propagates to caller."""
    from unittest.mock import MagicMock
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    generate_ai._reset_tracking()
    mock_genai = MagicMock()
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    snap = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-11").date()],
        "name": ["Energy"],
        "perf_week": [2.0], "perf_month": [3.0], "perf_ytd": [5.0],
    })
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: pd.DataFrame())

    def fail_with_daily_quota(client, prompt, **kwargs):
        raise generate_ai.DailyQuotaExhaustedError("daily quota hit")

    monkeypatch.setattr(generate_ai, "_call_api", fail_with_daily_quota)

    with pytest.raises(generate_ai.DailyQuotaExhaustedError):
        generate_ai.generate_for_group(_make_client([]), "sector", "2026-06-11")

    # First field (note) was logged as quota_exhausted
    assert generate_ai._field_log["sectors.note"]["status"] == "quota_exhausted"


def test_main_saves_partial_and_aborts_on_daily_quota(monkeypatch, tmp_path):
    """When DailyQuotaExhaustedError raised during generation, partial output is saved and outcome=quota_exhausted."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    import datetime as _dt
    today = _dt.date.today().isoformat()
    (tmp_path / "ai").mkdir(parents=True)

    call_count = {"n": 0}
    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        call_count["n"] += 1
        if call_count["n"] == 1:
            # First call (sector): succeeds partially
            return {"briefing": "partial sector briefing"}
        # Second call (industry): hits daily quota
        raise generate_ai.DailyQuotaExhaustedError("daily quota exhausted")

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0

    # Partial file should be written (sectors has content)
    ai_file = tmp_path / "ai" / f"{today}.json"
    assert ai_file.exists(), "Partial output file must be saved on quota exhaustion"
    with open(ai_file) as f:
        saved = json.load(f)
    assert saved["sectors"]["briefing"] == "partial sector briefing"

    # Run log shows quota_exhausted outcome
    log_path = tmp_path / "ai_run_log.jsonl"
    assert log_path.exists()
    log_entry = json.loads(log_path.read_text().strip().split("\n")[-1])
    assert log_entry["outcome"] == "quota_exhausted"


def test_main_no_partial_file_written_when_quota_hits_on_first_field(monkeypatch, tmp_path):
    """If quota hits on the very first field, no partial file is written."""
    from unittest.mock import MagicMock
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)

    import datetime as _dt
    today = _dt.date.today().isoformat()
    (tmp_path / "ai").mkdir(parents=True)

    def fake_generate(client, group_type, date_str, existing=None, **_kw):
        raise generate_ai.DailyQuotaExhaustedError("quota on first call")

    monkeypatch.setattr(generate_ai, "generate_for_group", fake_generate)
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)

    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0

    # No partial file written — nothing was generated
    assert not (tmp_path / "ai" / f"{today}.json").exists()

    log_entry = json.loads((tmp_path / "ai_run_log.jsonl").read_text().strip())
    assert log_entry["outcome"] == "quota_exhausted"


# ---------------------------------------------------------------------------
# Vertex AI dual-mode client init (migration)
# ---------------------------------------------------------------------------

def _run_main_capture_client(monkeypatch, tmp_path):
    """Run main() far enough to init the client, then short-circuit generation.

    generate_for_group returns {} so main() hits the skip-trap and exits 0
    without writing a dated file. Returns the injected mock genai module so the
    caller can assert on the genai.Client(...) call kwargs.
    """
    from unittest.mock import MagicMock
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    monkeypatch.setattr(generate_ai, "generate_for_group", lambda *_, **__: {})
    monkeypatch.setattr(generate_ai, "_backend", "unset")
    mock_genai = MagicMock()
    mock_google = MagicMock()
    mock_google.genai = mock_genai
    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)
    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0
    return mock_genai


def test_main_uses_vertex_client_when_flag_set(monkeypatch, tmp_path):
    """GOOGLE_GENAI_USE_VERTEXAI=true without express key → ADC path (project+location)."""
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-project")
    monkeypatch.setenv("GOOGLE_CLOUD_LOCATION", "us-east1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # Delete express key so we exercise the ADC (not vertex_express) path
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    mock_genai = _run_main_capture_client(monkeypatch, tmp_path)

    kwargs = mock_genai.Client.call_args.kwargs
    assert kwargs.get("vertexai") is True
    assert kwargs.get("project") == "test-project"
    assert kwargs.get("location") == "us-east1"
    assert "api_key" not in kwargs
    assert generate_ai._backend == "vertex_ai"


def test_main_uses_ai_studio_client_when_flag_absent(monkeypatch, tmp_path):
    """No toggle + GEMINI_API_KEY set → genai.Client(api_key=...), backward compatible."""
    monkeypatch.delenv("GOOGLE_GENAI_USE_VERTEXAI", raising=False)
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    mock_genai = _run_main_capture_client(monkeypatch, tmp_path)

    kwargs = mock_genai.Client.call_args.kwargs
    assert kwargs.get("api_key") == "test-key"
    assert "vertexai" not in kwargs
    assert generate_ai._backend == "google_ai_studio"


def test_main_exits_zero_when_vertex_flag_set_but_no_project(monkeypatch, tmp_path):
    """Toggle on but no GOOGLE_CLOUD_PROJECT and no GOOGLE_API_KEY → graceful skip (exit 0)."""
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # Also remove express key so neither Vertex path is configured
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0


def test_main_exits_zero_when_no_flag_and_no_key(monkeypatch, tmp_path):
    """No toggle and no GEMINI_API_KEY → graceful skip (existing behavior preserved)."""
    monkeypatch.delenv("GOOGLE_GENAI_USE_VERTEXAI", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0


def test_run_log_includes_backend_field(monkeypatch, tmp_path):
    """_write_run_artifacts records the active backend in ai_run_log.jsonl."""
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    generate_ai._reset_tracking()
    monkeypatch.setattr(generate_ai, "_backend", "vertex_ai")
    generate_ai._write_run_artifacts("complete", False, 1.0, "2026-06-14")
    log_entry = json.loads((tmp_path / "ai_run_log.jsonl").read_text().strip())
    assert log_entry["backend"] == "vertex_ai"


# ---------------------------------------------------------------------------
# Briefing: focused parsers + serializers
# ---------------------------------------------------------------------------

def test_parse_risk_radar_splits_rs_and_risks():
    text = (
        "## Relative Strength\nTechnology beats SPY on 7/7.\n"
        "## Risks\n- Tech fragile: all-green but low agreement"
    )
    out = generate_ai.parse_risk_radar_response(text)
    assert "7/7" in out["relative_strength"]
    assert "fragile" in out["risks"]


def test_serialize_rotation_pairs_includes_both_directions_and_metrics():
    snap = pd.DataFrame({
        "name": ["Energy", "Utilities", "Tech"],
        "perf_week": [2.1, -0.8, 0.5], "perf_month": [4.0, -1.0, 1.2],
    })
    delta = pd.DataFrame({
        "name": ["Energy", "Utilities", "Tech"],
        "rank_ytd_delta_5d": [8.0, -7.0, 1.0],
        "regime_short_long": [0.4, -0.3, 0.0],
        "rs_slope": [0.05, -0.03, 0.0],
        "rs_cross": [1, 0, 0],
    })
    out = generate_ai.serialize_rotation_pairs(snap, delta, n=2)
    assert "OUTFLOWS" in out and "INFLOWS" in out
    assert "Utilities" in out and "Energy" in out
    assert "regime" in out and "rs_slope" in out
    assert "wk=" in out  # perf context merged from snapshot
    assert "RS-cross-up" in out


def test_serialize_rotation_pairs_empty():
    out = generate_ai.serialize_rotation_pairs(pd.DataFrame(), pd.DataFrame())
    assert "Not enough history" in out


def test_serialize_breadth_metrics_quantifies_state():
    snap = pd.DataFrame({
        "name": ["A", "B"],
        "perf_week": [1.0, -1.0], "perf_month": [2.0, -2.0],
        "perf_quarter": [1.0, -1.0], "perf_half": [1.0, -1.0], "perf_ytd": [1.0, -1.0],
    })
    delta = pd.DataFrame({
        "name": ["A", "B"], "rank_agreement": [0.9, 0.3], "momentum_accel": [0.05, -0.05],
    })
    out = generate_ai.serialize_breadth_metrics(snap, delta)
    assert "All-green breadth" in out and "%" in out
    assert "Mean rank agreement" in out
    assert "Momentum accel" in out


def test_serialize_watchlist_candidates_labels_triggers():
    delta = pd.DataFrame({
        "name": ["Copper", "Aero", "Energy", "Boring"],
        "rs_cross": [1, 0, 0, 0],
        "rs_new_high": [0, 1, 0, 0],
        "rank_ytd_delta_5d": [0.0, 0.0, 6.0, 0.0],
        "momentum_score": [0.5, 0.5, 0.2, 0.5],
        "momentum_accel": [0.0, 0.0, 0.03, 0.0],
    })
    out = generate_ai.serialize_watchlist_candidates(delta, delta)
    assert "Copper" in out and "rs_cross" in out
    assert "Aero" in out and "rs_new_high" in out
    assert "Energy" in out and "emerging" in out


def test_serialize_watchlist_candidates_no_triggers():
    delta = pd.DataFrame({"name": ["X"], "rs_cross": [0], "rs_new_high": [0],
                          "rank_ytd_delta_5d": [0.0], "momentum_score": [0.5]})
    out = generate_ai.serialize_watchlist_candidates(delta, delta)
    assert "No standout triggers" in out


def test_serialize_rs_signals_reports_score_and_flags():
    delta = pd.DataFrame({
        "name": ["Energy", "Tech"],
        "rs_score": [0.85, 0.20],
        "beats_benchmark_week": [1, 0],
        "beats_benchmark_month": [1, 0],
        "rs_new_high": [1, 0],
        "rs_cross": [0, 1],
    })
    out = generate_ai.serialize_rs_signals(delta)
    assert "Energy" in out and "rs_score" in out
    assert "RS new highs" in out
    assert "RS crosses" in out


def test_serialize_rs_signals_describes_rs_score_as_six_timeframes():
    """rs_score counts week..YTD (6, day excluded); the prompt said 7 (RS-SPARSE audit)."""
    delta = pd.DataFrame({"name": ["Energy"], "rs_score": [0.5]})
    out = generate_ai.serialize_rs_signals(delta)
    assert "fraction of 6 timeframes" in out
    assert "fraction of 7" not in out


def test_serialize_rs_signals_beat_count_excludes_day():
    """Per-row 'beats SPY on N/M' must count the same 6 timeframes as the header
    (PR #447 review: rows said N/7 under a '6 timeframes' header)."""
    tfs = ["week", "month", "quarter", "half", "year", "ytd", "day"]
    row = {"name": ["Energy"], "rs_score": [1.0]}
    row.update({f"beats_benchmark_{t}": [1] for t in tfs})
    out = generate_ai.serialize_rs_signals(pd.DataFrame(row))
    assert "beats SPY on 6/6 timeframes" in out
    assert "/7" not in out


def test_serialize_rs_signals_no_benchmark():
    out = generate_ai.serialize_rs_signals(pd.DataFrame({"name": ["X"]}))
    assert "No benchmark" in out


# ---------------------------------------------------------------------------
# Phase 1: CallResult, _extract_usage, _record_capture, _write_capture_tiers
# ---------------------------------------------------------------------------

def test_callresult_fields():
    """CallResult carries text, usage dict, and float latency."""
    r = generate_ai.CallResult(text="hello", usage={"prompt_tokens": 10}, latency=1.5)
    assert r.text == "hello"
    assert r.usage == {"prompt_tokens": 10}
    assert r.latency == 1.5


def test_extract_usage_present(monkeypatch):
    """_extract_usage pulls token counts from usage_metadata."""
    from unittest.mock import MagicMock
    meta = MagicMock()
    meta.prompt_token_count = 100
    meta.candidates_token_count = 50
    meta.total_token_count = 150
    response = MagicMock()
    response.usage_metadata = meta
    usage = generate_ai._extract_usage(response)
    assert usage["prompt_tokens"] == 100
    assert usage["output_tokens"] == 50
    assert usage["total_tokens"] == 150


def test_extract_usage_absent():
    """_extract_usage returns {} when response raises on usage_metadata access."""
    class _Resp:
        @property
        def usage_metadata(self):
            raise AttributeError("no usage_metadata")
    usage = generate_ai._extract_usage(_Resp())
    assert usage == {}


def test_record_capture_accumulates_entries():
    """_record_capture populates _capture_log with the expected shape."""
    generate_ai._reset_tracking()
    generate_ai._record_capture(
        "sectors.rotation_map",
        input_blocks="MARKET STATE: breadth 7/11",
        prompt="full prompt text",
        generation_config={"temperature": 0.4},
        raw="## Headline\nEnergy leads",
        parsed={"headline": "Energy leads"},
        usage={"prompt_tokens": 100, "output_tokens": 50, "total_tokens": 150},
        latency=2.3,
        status="ok",
    )
    assert "sectors.rotation_map" in generate_ai._capture_log
    entry = generate_ai._capture_log["sectors.rotation_map"]
    assert entry["input_blocks"] == "MARKET STATE: breadth 7/11"
    assert entry["prompt"] == "full prompt text"
    assert entry["raw_response"] == "## Headline\nEnergy leads"
    assert entry["parsed_output"] == {"headline": "Energy leads"}
    assert entry["usage"]["prompt_tokens"] == 100
    assert entry["latency_seconds"] == 2.3
    assert entry["status"] == "ok"


def test_record_capture_defaults_empty():
    """_record_capture with minimal kwargs fills in safe defaults."""
    generate_ai._reset_tracking()
    generate_ai._record_capture("sectors.note", input_blocks="some data", status="error")
    entry = generate_ai._capture_log["sectors.note"]
    assert entry["prompt"] == ""
    assert entry["usage"] == {}
    assert entry["parsed_output"] is None
    assert entry["raw_response"] == ""


def test_write_capture_tiers_tier1_always_written(tmp_path, monkeypatch):
    """Tier-1 provenance is always written regardless of capture_on flag."""
    monkeypatch.setattr(generate_ai, "PROVENANCE_DIR", tmp_path / "provenance")
    monkeypatch.setattr(generate_ai, "CAPTURE_DIR", tmp_path / "debug")
    monkeypatch.setattr(generate_ai, "GEMINI_MODEL", "gemini-test")
    monkeypatch.setattr(generate_ai, "_backend", "vertex_ai")
    generate_ai._reset_tracking()
    generate_ai._record_capture("sectors.rotation_map", input_blocks="block A", status="ok")

    generate_ai._write_capture_tiers("2026-06-18", capture_on=False)

    prov_path = tmp_path / "provenance" / "2026-06-18.json"
    assert prov_path.exists()
    prov = json.loads(prov_path.read_text())
    assert prov["date"] == "2026-06-18"
    assert prov["sectors.rotation_map"]["input_blocks"] == "block A"
    # Tier-2 should NOT be written when capture_on=False
    assert not (tmp_path / "debug" / "2026-06-18.json").exists()


def test_write_capture_tiers_tier2_written_when_capture_on(tmp_path, monkeypatch):
    """Tier-2 debug file is written only when capture_on=True."""
    monkeypatch.setattr(generate_ai, "PROVENANCE_DIR", tmp_path / "provenance")
    monkeypatch.setattr(generate_ai, "CAPTURE_DIR", tmp_path / "debug")
    monkeypatch.setattr(generate_ai, "GEMINI_MODEL", "gemini-test")
    monkeypatch.setattr(generate_ai, "_backend", "vertex_ai")
    generate_ai._reset_tracking()
    generate_ai._record_capture("sectors.rotation_map", input_blocks="block A",
                                prompt="full prompt", raw="raw text",
                                usage={"total_tokens": 99}, latency=1.1, status="ok")

    generate_ai._write_capture_tiers("2026-06-18", capture_on=True)

    debug_path = tmp_path / "debug" / "2026-06-18.json"
    assert debug_path.exists()
    debug = json.loads(debug_path.read_text())
    assert debug["date"] == "2026-06-18"
    assert debug["model"] == "gemini-test"
    assert "sectors.rotation_map" in debug["calls"]
    assert debug["calls"]["sectors.rotation_map"]["prompt"] == "full prompt"
    assert debug["calls"]["sectors.rotation_map"]["usage"]["total_tokens"] == 99


def test_prune_tier2_keeps_retention_days(tmp_path, monkeypatch):
    """_prune_tier2 removes files beyond CAPTURE_RETENTION_DAYS, newest first."""
    monkeypatch.setattr(generate_ai, "CAPTURE_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "CAPTURE_RETENTION_DAYS", 3)
    for i in range(5):
        (tmp_path / f"2026-06-{10+i:02d}.json").write_text("{}")

    generate_ai._prune_tier2()

    remaining = sorted(p.name for p in tmp_path.glob("*.json"))
    assert remaining == ["2026-06-12.json", "2026-06-13.json", "2026-06-14.json"]


def test_reset_tracking_clears_capture_log():
    """_reset_tracking() zeros _capture_log alongside the other tracking globals."""
    generate_ai._capture_log["sectors.note"] = {"input_blocks": "x"}
    generate_ai._reset_tracking()
    assert generate_ai._capture_log == {}


# ---------------------------------------------------------------------------
# Phase 2: --preview mode
# ---------------------------------------------------------------------------

def test_preview_builds_prompts_no_api_calls(monkeypatch, tmp_path, capsys):
    """--preview prints prompts and writes Tier-1 but makes zero API calls."""
    monkeypatch.setattr(generate_ai, "PROVENANCE_DIR", tmp_path / "provenance")
    monkeypatch.setattr(generate_ai, "CAPTURE_DIR", tmp_path / "debug")

    snap = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-18").date()],
        "name": ["Energy"],
        "perf_week": [2.0], "perf_month": [3.0], "perf_ytd": [5.0],
    })
    delta = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-18").date()],
        "name": ["Energy"],
        "rank_ytd": [1.0], "rank_ytd_delta_5d": [2.0], "momentum_score": [0.8],
    })
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)
    generate_ai._reset_tracking()

    api_call_count_before = generate_ai._api_call_count
    generate_ai._run_preview("2026-06-18", task_filter="note", group_filter="sector")

    # No API calls were made
    assert generate_ai._api_call_count == api_call_count_before

    # Tier-1 provenance was written
    prov_path = tmp_path / "provenance" / "2026-06-18.json"
    assert prov_path.exists()

    # Output includes prompt text
    captured = capsys.readouterr()
    assert "INPUT BLOCKS" in captured.out or "COMPUTED SIGNALS" in captured.out or "Energy" in captured.out


def test_preview_json_flag_outputs_valid_json(monkeypatch, tmp_path, capsys):
    """--json flag produces valid JSON lines, not human-readable text."""
    monkeypatch.setattr(generate_ai, "PROVENANCE_DIR", tmp_path / "provenance")
    monkeypatch.setattr(generate_ai, "CAPTURE_DIR", tmp_path / "debug")

    snap = pd.DataFrame({
        "date": [pd.Timestamp("2026-06-18").date()],
        "name": ["Energy"],
        "perf_week": [1.0], "perf_month": [2.0], "perf_ytd": [3.0],
    })
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: pd.DataFrame())
    generate_ai._reset_tracking()

    generate_ai._run_preview("2026-06-18", task_filter="note", group_filter="sector", as_json=True)

    captured = capsys.readouterr()
    for line in captured.out.strip().splitlines():
        if line.strip().startswith("{"):
            obj = json.loads(line)
            assert "fkey" in obj
            assert "prompt" in obj
            break
    else:
        assert False, "No JSON line found in preview output"


# ---------------------------------------------------------------------------
# Phase 7: Vertex express-key auth path
# ---------------------------------------------------------------------------

def test_main_uses_vertex_express_when_google_api_key_set(monkeypatch, tmp_path):
    """GOOGLE_GENAI_USE_VERTEXAI=true + GOOGLE_API_KEY → vertex_express (no ADC needed)."""
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_API_KEY", "express-key-123")
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    mock_genai = _run_main_capture_client(monkeypatch, tmp_path)

    kwargs = mock_genai.Client.call_args.kwargs
    assert kwargs.get("vertexai") is True
    assert kwargs.get("api_key") == "express-key-123"
    assert "project" not in kwargs
    assert generate_ai._backend == "vertex_express"


def test_main_vertex_express_takes_priority_over_adc(monkeypatch, tmp_path):
    """When both GOOGLE_API_KEY and GOOGLE_CLOUD_PROJECT are set, express key wins."""
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_API_KEY", "express-key-456")
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "some-project")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    mock_genai = _run_main_capture_client(monkeypatch, tmp_path)

    kwargs = mock_genai.Client.call_args.kwargs
    assert kwargs.get("api_key") == "express-key-456"
    assert generate_ai._backend == "vertex_express"


def test_main_exits_zero_when_vertex_flag_and_neither_key_nor_project(monkeypatch, tmp_path):
    """Vertex toggle on but no express key and no project → graceful skip (exit 0)."""
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("FORCE_AI", raising=False)
    monkeypatch.setattr(generate_ai, "AI_DIR", tmp_path / "ai")
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "_has_new_delta_data", lambda _: True)
    with pytest.raises(SystemExit) as exc_info:
        generate_ai.main()
    assert exc_info.value.code == 0


def test_backend_value_is_vertex_express_when_express_key_used(monkeypatch, tmp_path):
    """_backend is set to 'vertex_express' when Vertex+GOOGLE_API_KEY path is taken."""
    monkeypatch.setenv("GOOGLE_GENAI_USE_VERTEXAI", "true")
    monkeypatch.setenv("GOOGLE_API_KEY", "my-key")
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    _run_main_capture_client(monkeypatch, tmp_path)
    assert generate_ai._backend == "vertex_express"


# ---------------------------------------------------------------------------
# AI-BRIEF: per-field reuse, brief check + retry, figure checks, resume captures
# ---------------------------------------------------------------------------

def _industry_fixture(monkeypatch, tmp_path):
    monkeypatch.setattr(generate_ai, "_last_api_call", 0.0)
    monkeypatch.setattr("time.sleep", lambda _: None)
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)  # brief inputs read nothing real
    generate_ai._reset_tracking()
    snap = pd.DataFrame({"date": [pd.Timestamp("2026-06-11").date()], "name": ["Trucking"],
                         "perf_week": [2.0], "perf_month": [3.0], "perf_ytd": [5.0]})
    delta = pd.DataFrame({"date": [pd.Timestamp("2026-06-11").date()], "name": ["Trucking"],
                          "rank_ytd": [1.0], "rank_ytd_delta_5d": [2.0], "momentum_score": [0.8]})
    monkeypatch.setattr(generate_ai, "load_latest_snapshot", lambda _: snap)
    monkeypatch.setattr(generate_ai, "load_latest_delta", lambda _: delta)


def test_generate_for_group_stores_signatures_and_figure_checks(monkeypatch, tmp_path):
    _industry_fixture(monkeypatch, tmp_path)
    routes = ([(_BRIEF_MARK, _GOOD_BRIEF), (_NOTE_MARK, "**TL;DR:** Trucking up 99.9%.")]
              + _BRIEFING_ROUTES)
    result = generate_ai.generate_for_group(_make_routed_client(routes), "industry", "2026-06-11")
    assert set(result["signatures"]) == {"note", "rotation_map", "watchlist", "risk_radar", "brief"}
    assert result["checks"]["note"]["unmatched"] == ["99.9"]
    assert result["checks"]["brief"] == {"figures": 0, "unmatched": []}


def test_unchanged_prompt_reuses_prior_field_without_a_call(monkeypatch, tmp_path):
    _industry_fixture(monkeypatch, tmp_path)
    routes = ([(_BRIEF_MARK, _GOOD_BRIEF), (_NOTE_MARK, "**TL;DR:** Trucking leads.")]
              + _BRIEFING_ROUTES)
    first = generate_ai.generate_for_group(_make_routed_client(routes), "industry", "2026-06-11")
    generate_ai._reset_tracking()
    client = _make_routed_client(routes)
    captures = {"industries.note": {"input_blocks": "ib", "prompt": "p", "raw_response": "r"}}
    second = generate_ai.generate_for_group(client, "industry", "2026-06-11",
                                            prior=first, prior_captures=captures)
    assert client.models.generate_content.call_count == 0
    assert second["note"] == first["note"] and second["signatures"] == first["signatures"]
    assert generate_ai._field_log["industries.note"]["status"] == "reused"
    assert generate_ai._capture_log["industries.note"]["raw_response"] == "r"
    assert generate_ai._capture_log["industries.note"]["reused"] is True


def test_changed_prompt_regenerates_only_that_field(monkeypatch, tmp_path):
    _industry_fixture(monkeypatch, tmp_path)
    routes = ([(_BRIEF_MARK, _GOOD_BRIEF), (_NOTE_MARK, "**TL;DR:** Trucking leads.")]
              + _BRIEFING_ROUTES)
    first = generate_ai.generate_for_group(_make_routed_client(routes), "industry", "2026-06-11")
    first["signatures"]["brief"] = "stale"
    generate_ai._reset_tracking()
    client = _make_routed_client(routes)
    generate_ai.generate_for_group(client, "industry", "2026-06-11", prior=first)
    assert client.models.generate_content.call_count == 1
    assert generate_ai._field_log["industries.brief"]["status"] == "ok"


def test_brief_failing_its_check_is_retried_once_and_the_better_answer_kept(monkeypatch, tmp_path):
    _industry_fixture(monkeypatch, tmp_path)
    from unittest.mock import MagicMock
    answers = iter(["- **Tape:** You should buy.", _GOOD_BRIEF])
    prompts = []

    def _gen(**kw):
        prompt = kw["contents"]
        prompts.append(prompt)
        r = MagicMock()
        if _BRIEF_MARK in prompt:
            r.text = next(answers)
        else:
            r.text = next(resp for mark, resp in
                          [(_NOTE_MARK, "**TL;DR:** ok")] + _BRIEFING_ROUTES if mark in prompt)
        return r

    client = MagicMock()
    client.models.generate_content.side_effect = _gen
    result = generate_ai.generate_for_group(client, "industry", "2026-06-11")
    assert result["brief"] == _GOOD_BRIEF
    retry = [p for p in prompts if "YOUR PREVIOUS ANSWER" in p]
    assert len(retry) == 1 and "should" in retry[0] and "exactly 5 bullets" in retry[0]


def test_resumed_field_keeps_its_capture_and_gains_a_check(monkeypatch, tmp_path):
    _industry_fixture(monkeypatch, tmp_path)
    routes = [(_BRIEF_MARK, _GOOD_BRIEF)] + _BRIEFING_ROUTES
    existing = {"note": "Trucking up 5.0%"}
    captures = {"industries.note": {"input_blocks": "ib", "prompt": "perf 5.0", "raw_response": "x"}}
    result = generate_ai.generate_for_group(_make_routed_client(routes), "industry", "2026-06-11",
                                            existing=existing, prior_captures=captures)
    assert generate_ai._capture_log["industries.note"]["input_blocks"] == "ib"
    assert result["checks"]["note"] == {"figures": 1, "unmatched": []}


def test_run_cost_skips_reused_captures(tmp_path, monkeypatch):
    """PR #533 review: a reused/kept field carries its earlier capture (with usage) for
    provenance; that spend was logged by the run that made the call, so it must not be
    counted again in this run's tokens/cost."""
    monkeypatch.setattr(generate_ai, "DATA_DIR", tmp_path)
    monkeypatch.setattr(generate_ai, "GEMINI_MODEL", "gemini-3.8-flash")
    generate_ai._reset_tracking()
    generate_ai._capture_log["industries.brief"] = {
        "usage": {"prompt_tokens": 100, "output_tokens": 50, "total_tokens": 150}}
    generate_ai._capture_log["industries.note"] = {
        "reused": True,
        "usage": {"prompt_tokens": 9000, "output_tokens": 9000, "total_tokens": 18000}}
    generate_ai._write_run_artifacts("complete", False, 1.0, "2026-10-05")
    entry = json.loads((tmp_path / "ai_run_log.jsonl").read_text().strip().splitlines()[-1])
    assert entry["tokens"]["prompt_tokens"] == 100
    assert entry["tokens"]["output_tokens"] == 50


def test_resumed_field_with_changed_inputs_is_regenerated(monkeypatch, tmp_path):
    """PR #533 review: a partial file (brief missing) resumed after its inputs changed must
    not keep a field whose stored prompt signature no longer matches."""
    _industry_fixture(monkeypatch, tmp_path)
    routes = ([(_BRIEF_MARK, _GOOD_BRIEF), (_NOTE_MARK, "**TL;DR:** Trucking leads.")]
              + _BRIEFING_ROUTES)
    first = generate_ai.generate_for_group(_make_routed_client(routes), "industry", "2026-06-11")
    partial = {k: v for k, v in first.items() if k != "brief"}
    partial["signatures"] = dict(first["signatures"], note="stale")
    generate_ai._reset_tracking()
    client = _make_routed_client(routes)
    result = generate_ai.generate_for_group(client, "industry", "2026-06-11", existing=partial)
    assert client.models.generate_content.call_count == 2  # brief + the stale note
    assert generate_ai._field_log["industries.note"]["status"] == "ok"
    assert generate_ai._field_log["industries.watchlist"]["status"] == "skipped"
    assert result["signatures"]["note"] == first["signatures"]["note"]
