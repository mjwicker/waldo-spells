"""Tests for llama_backend stub behavior (no model required)."""

import os
import sys
import pathlib
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import llama_backend


def _clear_env():
    for k in ("LLAMA_MODEL_PATH", "LLAMA_SERVER_BIN", "LLAMA_SERVER_PORT", "LLAMA_SERVER_HOST"):
        os.environ.pop(k, None)


def test_is_available_no_env():
    _clear_env()
    assert llama_backend.is_available() is False


def test_is_available_nonexistent_model():
    _clear_env()
    os.environ["LLAMA_MODEL_PATH"] = "/tmp/nonexistent_model.gguf"
    assert llama_backend.is_available() is False


def test_is_available_file_exists_no_server():
    _clear_env()
    with tempfile.NamedTemporaryFile(suffix=".gguf", delete=False) as f:
        f.write(b"fake")
        tmp = f.name
    try:
        os.environ["LLAMA_MODEL_PATH"] = tmp
        # No server binary in env — returns False unless llama-server happens to be in PATH
        # We force it absent by pointing to a nonexistent binary
        os.environ["LLAMA_SERVER_BIN"] = "/nonexistent/llama-server"
        assert llama_backend.is_available() is False
    finally:
        pathlib.Path(tmp).unlink(missing_ok=True)


def test_correct_raises_when_unavailable():
    _clear_env()
    try:
        llama_backend.correct("Hello world")
        assert False, "Should have raised RuntimeError"
    except RuntimeError as e:
        assert "unavailable" in str(e).lower()
        assert "LLAMA_MODEL_PATH" in str(e)


def test_correct_error_message_includes_install_hint():
    _clear_env()
    try:
        llama_backend.correct("test")
    except RuntimeError as e:
        assert "llama.cpp" in str(e) or "LLAMA_MODEL_PATH" in str(e)


def test_is_available_returns_bool():
    _clear_env()
    result = llama_backend.is_available()
    assert isinstance(result, bool)


# Tests for _parse_json_with_repair

def test_parse_json_with_repair_valid_json_passes_through():
    """Valid JSON should parse without modification."""
    valid = '{"corrections": [{"original": "foo", "suggestion": "bar"}]}'
    result = llama_backend._parse_json_with_repair(valid)
    assert result == {"corrections": [{"original": "foo", "suggestion": "bar"}]}


def test_parse_json_with_repair_empty_corrections():
    """Valid JSON with empty corrections array should parse."""
    valid = '{"corrections": []}'
    result = llama_backend._parse_json_with_repair(valid)
    assert result == {"corrections": []}


def test_parse_json_with_repair_pass2_double_brace_before_bracket():
    """Pass 2: Replace }}] → }] (extra closing brace before array close)."""
    # Single item with extra closing brace
    malformed = '{"corrections": [{"original": "of", "suggestion": "have"}]}]'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "of", "suggestion": "have"}]}


def test_parse_json_with_repair_pass2_multiple_extra_braces():
    """Pass 2: Replace }}}] → }] (multiple extra closing braces before bracket)."""
    # This case has extra braces before the array closing bracket
    malformed = '{"corrections": [{"original": "foo", "suggestion": "bar"}}]'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "foo", "suggestion": "bar"}]}


def test_parse_json_with_repair_pass2_multiple_items_with_extra_braces():
    """Pass 2: Handle multiple items in array, each with extra brace."""
    # Model generates array with }}] pattern at the very end
    malformed = '{"corrections": [{"original": "a", "suggestion": "b"}, {"original": "c", "suggestion": "d"}]}]'
    result = llama_backend._parse_json_with_repair(malformed)
    # After pass 2 repair: }}] → }], this becomes valid
    assert len(result["corrections"]) == 2
    assert result["corrections"][0] == {"original": "a", "suggestion": "b"}
    assert result["corrections"][1] == {"original": "c", "suggestion": "d"}


def test_parse_json_with_repair_pass3_missing_array_close():
    """Pass 3: Replace }}} (or more) at end → }]} (missing array close bracket)."""
    # Model emits }} at end (no closing bracket for array)
    malformed = '{"corrections": [{"original": "test", "suggestion": "check"}]}'
    # Simulate truncation: missing ] before final }
    malformed = '{"corrections": [{"original": "test", "suggestion": "check"}}'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "test", "suggestion": "check"}]}


def test_parse_json_with_repair_pass4_truncated_missing_outer_brace():
    """Pass 4: Truncated output ending in ] — append final }."""
    # Missing outer closing brace
    malformed = '{"corrections": [{"original": "foo", "suggestion": "bar"}]'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "foo", "suggestion": "bar"}]}


def test_parse_json_with_repair_pass5_junk_after_last_brace():
    """Pass 5: Strip junk after the last } and retry."""
    malformed = '{"corrections": [{"original": "test", "suggestion": "pass"}]} garbage data here'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "test", "suggestion": "pass"}]}


def test_parse_json_with_repair_all_passes_fail_raises():
    """When all repair passes fail, JSONDecodeError is raised."""
    import json
    completely_malformed = '{{[[['
    try:
        llama_backend._parse_json_with_repair(completely_malformed)
        assert False, "Should have raised json.JSONDecodeError"
    except json.JSONDecodeError:
        pass


def test_parse_json_with_repair_empty_string_raises():
    """Empty string should raise JSONDecodeError."""
    import json
    try:
        llama_backend._parse_json_with_repair('')
        assert False, "Should have raised json.JSONDecodeError"
    except json.JSONDecodeError:
        pass


def test_parse_json_with_repair_complex_multi_item_array():
    """Complex case: multiple corrections with real-world malformation pattern."""
    # Real pattern from Qwen: }}] at the end
    malformed = '{"corrections": [{"original": "soooooo", "suggestion": "so"}, {"original": "teh", "suggestion": "the"}]}]'
    result = llama_backend._parse_json_with_repair(malformed)
    # This tests the regex repair on more complex structures
    assert "corrections" in result
    assert len(result["corrections"]) == 2


# New tests for T-SPELLS-JSON-1: mixed bracket/paren close repair (e.g. [) → [])
# These would have raised "All repair passes failed" before the fix; now succeed.
# Sprint Close Gate: new tests added for parsing/repair change.

def test_parse_json_with_repair_paren_array_close_simple():
    """Pass 2 paren normalize: {"corrections": [)}  (bare [) case) → [] ."""
    import json
    malformed = '{"corrections": [)}'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": []}


def test_parse_json_with_repair_paren_array_close_after_item():
    """Pass 2: ) used after object item in array, e.g. ...} ) } → proper [] close."""
    malformed = '{"corrections": [{"original": "of", "suggestion": "have"})}'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "of", "suggestion": "have"}]}


def test_parse_json_with_repair_paren_normalize_multi():
    """Pass 2 + subsequent: mixed paren on complex output still recovers items."""
    malformed = '{"corrections": [{"original": "teh", "suggestion": "the"}, {"original": "recieve", "suggestion": "receive"}) }'
    result = llama_backend._parse_json_with_repair(malformed)
    assert "corrections" in result
    assert len(result["corrections"]) == 2
    assert result["corrections"][0]["original"] == "teh"


def test_parse_json_with_repair_paren_normalize_then_later_pass_append():
    """Pass 2 paren fix turns ) to ], leaving unclosed root obj; later pass 5 appends }."""
    # Input has paren close + missing final } for object (common truncation mix)
    malformed = '{"corrections": [{"original": "x", "suggestion": "y"} )'
    result = llama_backend._parse_json_with_repair(malformed)
    assert result == {"corrections": [{"original": "x", "suggestion": "y"}]}


# Tests for T-SPELLS-TOK-1: finish_reason="length" handling

def test_correct_finish_reason_length_returns_empty():
    """When llama-server response has finish_reason='length', return empty list cleanly."""
    from unittest.mock import MagicMock, patch

    # Mock is_available to return True
    with patch("llama_backend.is_available") as mock_avail, \
         patch("llama_backend._start_server") as mock_start, \
         patch("requests.post") as mock_post:

        mock_avail.return_value = True

        # Simulate truncated response with finish_reason="length"
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [
                {
                    "finish_reason": "length",
                    "message": {"content": '{"corrections": [{"original": "test", "suggestions": ["TEST"]}]}'}
                }
            ]
        }
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        result = llama_backend.correct("This is a test")

        # Should return empty list, not raise or attempt to parse truncated JSON
        assert result == []
        # Verify POST was called (server did respond)
        assert mock_post.called


def test_correct_finish_reason_stop_returns_corrections():
    """When finish_reason='stop', parse and return corrections normally."""
    from unittest.mock import MagicMock, patch

    with patch("llama_backend.is_available") as mock_avail, \
         patch("llama_backend._start_server") as mock_start, \
         patch("requests.post") as mock_post:

        mock_avail.return_value = True

        # Normal completion with finish_reason="stop"
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": '{"corrections": [{"original": "teh", "suggestion": "the"}]}'}
                }
            ]
        }
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        result = llama_backend.correct("I saw teh dog")

        # Should parse and return the correction
        assert len(result) == 1
        assert result[0].original == "teh"
        assert result[0].suggestions[0] == "the"


def test_correct_long_input_sufficient_tokens():
    """Verify max_tokens=4096 is sufficient for long input without truncation."""
    from unittest.mock import MagicMock, patch

    long_text = "The quick brown fox jumps over the lazy dog. " * 50  # ~2400 chars

    with patch("llama_backend.is_available") as mock_avail, \
         patch("llama_backend._start_server") as mock_start, \
         patch("requests.post") as mock_post:

        mock_avail.return_value = True

        # Return valid response without truncation
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [
                {
                    "finish_reason": "stop",
                    "message": {"content": '{"corrections": []}'}
                }
            ]
        }
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        result = llama_backend.correct(long_text)

        # Verify the call was made with max_tokens=4096
        assert mock_post.called
        call_args = mock_post.call_args
        payload = call_args.kwargs.get("json") or call_args[1].get("json")
        assert payload["max_tokens"] == 4096


# ============================================================================
# Tests for T-SPELLS-HW-1: Hardware-aware smart-tier model selection
# ============================================================================
# Verify constrained-tier detection, model selection for a low-power laptop vs i5, and
# context window sizing.

def test_detect_constrained_low_ram_returns_true():
    """Constrained tier: machine with RAM < 6 GB should return True."""
    from unittest.mock import patch

    # Reset the cache to test fresh detection
    llama_backend._constrained_tier_cache = None

    with patch("os.cpu_count") as mock_cpu, \
         patch("builtins.open", create=True) as mock_open_builtin:

        # Mock /proc/meminfo with 3.6 GB (Mini PC spec)
        mock_cpu.return_value = 4
        mock_open_builtin.return_value.__enter__.return_value.read.return_value = ""
        mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
            "MemTotal:        3763444 kB\n"  # 3.6 GB in KB
        ]

        result = llama_backend._detect_constrained()
        assert result is True


def test_detect_constrained_low_cpu_returns_true():
    """Constrained tier: machine with CPU ≤ 4 cores should return True."""
    from unittest.mock import patch

    # Reset the cache
    llama_backend._constrained_tier_cache = None

    with patch("os.cpu_count") as mock_cpu, \
         patch("builtins.open", create=True) as mock_open_builtin:

        # Mock /proc/meminfo with 8 GB (sufficient RAM)
        mock_cpu.return_value = 4  # Exactly 4 cores → constrained
        mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
            "MemTotal:        8388608 kB\n"  # 8 GB in KB
        ]

        result = llama_backend._detect_constrained()
        assert result is True


def test_detect_constrained_standard_hardware_returns_false():
    """Standard tier: machine with RAM ≥ 6 GB AND CPU > 4 cores should return False."""
    from unittest.mock import patch

    # Reset the cache
    llama_backend._constrained_tier_cache = None

    with patch("os.cpu_count") as mock_cpu, \
         patch("builtins.open", create=True) as mock_open_builtin:

        # Mock /proc/meminfo with 11.5 GB (i5-8400 desktop spec)
        mock_cpu.return_value = 6  # 6 cores > 4
        mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
            "MemTotal:        12058624 kB\n"  # 11.5 GB in KB
        ]

        result = llama_backend._detect_constrained()
        assert result is False


def test_detect_constrained_caching_behavior():
    """Hardware detection result is cached after first call."""
    from unittest.mock import patch

    # Reset the cache
    llama_backend._constrained_tier_cache = None

    with patch("os.cpu_count") as mock_cpu, \
         patch("builtins.open", create=True) as mock_open_builtin:

        mock_cpu.return_value = 4
        mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
            "MemTotal:        3763444 kB\n"
        ]

        # First call
        result1 = llama_backend._detect_constrained()
        assert result1 is True

        # Second call should return cached value without re-executing mocks
        result2 = llama_backend._detect_constrained()
        assert result2 is True
        assert llama_backend._constrained_tier_cache is True


def test_model_path_constrained_tier_selects_lite():
    """Constrained tier should select SMART_MODEL_LITE when available."""
    from unittest.mock import patch
    import tempfile

    # Reset cache
    llama_backend._constrained_tier_cache = None

    # Create temporary model files
    with tempfile.NamedTemporaryFile(suffix="_lite.gguf", delete=False) as lite_f, \
         tempfile.NamedTemporaryFile(suffix="_full.gguf", delete=False) as full_f, \
         tempfile.NamedTemporaryFile(suffix=".gguf", delete=False) as legacy_f:

        lite_path = lite_f.name
        full_path = full_f.name
        legacy_path = legacy_f.name
        lite_f.write(b"lite model")
        full_f.write(b"full model")
        legacy_f.write(b"legacy model")

    try:
        with patch("os.cpu_count") as mock_cpu, \
             patch("builtins.open", create=True) as mock_open_builtin, \
             patch.dict(os.environ, {
                 "SMART_MODEL_LITE": lite_path,
                 "SMART_MODEL_FULL": full_path,
                 "LLAMA_MODEL_PATH": legacy_path,
             }):

            mock_cpu.return_value = 4  # Constrained
            mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
                "MemTotal:        3763444 kB\n"  # 3.6 GB
            ]

            result = llama_backend._model_path()
            assert result == lite_path
    finally:
        pathlib.Path(lite_path).unlink(missing_ok=True)
        pathlib.Path(full_path).unlink(missing_ok=True)
        pathlib.Path(legacy_path).unlink(missing_ok=True)


def test_model_path_standard_tier_selects_full():
    """Standard tier should select SMART_MODEL_FULL when available."""
    from unittest.mock import patch
    import tempfile

    # Reset cache
    llama_backend._constrained_tier_cache = None

    # Create temporary model files
    with tempfile.NamedTemporaryFile(suffix="_lite.gguf", delete=False) as lite_f, \
         tempfile.NamedTemporaryFile(suffix="_full.gguf", delete=False) as full_f, \
         tempfile.NamedTemporaryFile(suffix=".gguf", delete=False) as legacy_f:

        lite_path = lite_f.name
        full_path = full_f.name
        legacy_path = legacy_f.name
        lite_f.write(b"lite")
        full_f.write(b"full")
        legacy_f.write(b"legacy")

    try:
        with patch("os.cpu_count") as mock_cpu, \
             patch("builtins.open", create=True) as mock_open_builtin, \
             patch.dict(os.environ, {
                 "SMART_MODEL_LITE": lite_path,
                 "SMART_MODEL_FULL": full_path,
                 "LLAMA_MODEL_PATH": legacy_path,
             }):

            mock_cpu.return_value = 6  # Standard (> 4 cores)
            mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
                "MemTotal:        12058624 kB\n"  # 11.5 GB
            ]

            result = llama_backend._model_path()
            assert result == full_path
    finally:
        pathlib.Path(lite_path).unlink(missing_ok=True)
        pathlib.Path(full_path).unlink(missing_ok=True)
        pathlib.Path(legacy_path).unlink(missing_ok=True)


def test_model_path_fallback_to_legacy():
    """When smart models unavailable, fall back to LLAMA_MODEL_PATH."""
    from unittest.mock import patch
    import tempfile

    # Reset cache
    llama_backend._constrained_tier_cache = None

    with tempfile.NamedTemporaryFile(suffix=".gguf", delete=False) as legacy_f:
        legacy_path = legacy_f.name
        legacy_f.write(b"legacy")

    try:
        with patch("os.cpu_count") as mock_cpu, \
             patch("builtins.open", create=True) as mock_open_builtin, \
             patch.dict(os.environ, {
                 "SMART_MODEL_LITE": "/nonexistent/lite.gguf",
                 "SMART_MODEL_FULL": "/nonexistent/full.gguf",
                 "LLAMA_MODEL_PATH": legacy_path,
             }):

            mock_cpu.return_value = 4
            mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
                "MemTotal:        3763444 kB\n"
            ]

            result = llama_backend._model_path()
            assert result == legacy_path
    finally:
        pathlib.Path(legacy_path).unlink(missing_ok=True)


def test_get_hardware_tier_label_constrained():
    """Hardware tier label should return 'constrained' for low-resource machines."""
    from unittest.mock import patch

    # Reset cache
    llama_backend._constrained_tier_cache = None

    with patch("os.cpu_count") as mock_cpu, \
         patch("builtins.open", create=True) as mock_open_builtin:

        mock_cpu.return_value = 4
        mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
            "MemTotal:        3763444 kB\n"
        ]

        label = llama_backend.get_hardware_tier_label()
        assert label == "constrained"


def test_get_hardware_tier_label_standard():
    """Hardware tier label should return 'standard' for standard hardware."""
    from unittest.mock import patch

    # Reset cache
    llama_backend._constrained_tier_cache = None

    with patch("os.cpu_count") as mock_cpu, \
         patch("builtins.open", create=True) as mock_open_builtin:

        mock_cpu.return_value = 6
        mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
            "MemTotal:        12058624 kB\n"
        ]

        label = llama_backend.get_hardware_tier_label()
        assert label == "standard"


def test_ctx_size_constrained_is_1024():
    """Constrained tier context window should be set to 1024 tokens."""
    assert llama_backend._CTX_SIZE_CONSTRAINED == "1024"


def test_ctx_size_standard_is_2048():
    """Standard tier context window should be set to 2048 tokens."""
    assert llama_backend._CTX_SIZE_STANDARD == "2048"


def test_constrained_tier_uses_reduced_context_window():
    """Start server should use 1024 context for constrained tier."""
    from unittest.mock import patch, MagicMock
    import tempfile

    # Reset cache
    llama_backend._constrained_tier_cache = None
    llama_backend._server_process = None

    with tempfile.NamedTemporaryFile(suffix=".gguf", delete=False) as model_f:
        model_path = model_f.name
        model_f.write(b"model")

    try:
        with patch("os.cpu_count") as mock_cpu, \
             patch("builtins.open", create=True) as mock_open_builtin, \
             patch.dict(os.environ, {"LLAMA_MODEL_PATH": model_path}), \
             patch("llama_backend._server_bin") as mock_bin, \
             patch("subprocess.Popen") as mock_popen, \
             patch("time.monotonic") as mock_time, \
             patch("requests.get") as mock_get:

            # Setup: constrained tier
            mock_cpu.return_value = 4
            mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
                "MemTotal:        3763444 kB\n"
            ]
            mock_bin.return_value = "/usr/bin/llama-server"

            # Mock health check to succeed immediately
            mock_time.side_effect = [0, 1]  # First call: 0, second: 1 (past deadline)
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_get.return_value = mock_response
            mock_popen.return_value.poll.return_value = None

            llama_backend._start_server()

            # Verify Popen was called with context window 1024
            assert mock_popen.called
            cmd = mock_popen.call_args[0][0]
            assert "-c" in cmd
            ctx_idx = cmd.index("-c") + 1
            assert cmd[ctx_idx] == "1024"
    finally:
        pathlib.Path(model_path).unlink(missing_ok=True)
        llama_backend._server_process = None


def test_standard_tier_uses_full_context_window():
    """Start server should use 2048 context for standard tier."""
    from unittest.mock import patch, MagicMock
    import tempfile

    # Reset cache
    llama_backend._constrained_tier_cache = None
    llama_backend._server_process = None

    with tempfile.NamedTemporaryFile(suffix=".gguf", delete=False) as model_f:
        model_path = model_f.name
        model_f.write(b"model")

    try:
        with patch("os.cpu_count") as mock_cpu, \
             patch("builtins.open", create=True) as mock_open_builtin, \
             patch.dict(os.environ, {"LLAMA_MODEL_PATH": model_path}), \
             patch("llama_backend._server_bin") as mock_bin, \
             patch("subprocess.Popen") as mock_popen, \
             patch("time.monotonic") as mock_time, \
             patch("requests.get") as mock_get:

            # Setup: standard tier
            mock_cpu.return_value = 6
            mock_open_builtin.return_value.__enter__.return_value.__iter__.return_value = [
                "MemTotal:        12058624 kB\n"
            ]
            mock_bin.return_value = "/usr/bin/llama-server"

            # Mock health check
            mock_time.side_effect = [0, 1]
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_get.return_value = mock_response
            mock_popen.return_value.poll.return_value = None

            llama_backend._start_server()

            # Verify Popen was called with context window 2048
            assert mock_popen.called
            cmd = mock_popen.call_args[0][0]
            assert "-c" in cmd
            ctx_idx = cmd.index("-c") + 1
            assert cmd[ctx_idx] == "2048"
    finally:
        pathlib.Path(model_path).unlink(missing_ok=True)
        llama_backend._server_process = None
