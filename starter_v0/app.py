from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

from chat import run_model_tool_loop, safe_slug, trim_history, write_transcript
from env_loader import load_lab_env
from providers import make_provider
from tools import load_tool_declarations, to_openai_tools
from versioning import artifact_version_dict, build_artifact_version

ROOT = Path(__file__).parent
ARTIFACTS_DIR = ROOT / "artifacts"
TRANSCRIPTS_DIR = ROOT / "transcripts"

# Tải cấu hình môi trường
load_lab_env(ROOT)

st.set_page_config(
    page_title="Agent Lab UI",
    page_icon="🤖",
    layout="wide",
)


def init_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []  # Lưu lịch sử chat dạng {"role": ..., "content": ...}
    if "turns" not in st.session_state:
        st.session_state.turns = []  # Lưu các turn chi tiết để ghi transcript
    if "transcript_id" not in st.session_state:
        st.session_state.transcript_id = None


init_session_state()

# --- SIDEBAR: CẤU HÌNH & VERSIONING ---
st.sidebar.title("🛠️ Agent Settings")

provider_name = st.sidebar.selectbox(
    "Provider",
    ["openrouter", "openai", "anthropic", "gemini"],
    index=0,
)

version_label = st.sidebar.text_input("Artifact Version Label", value="v0")

system_prompt_path = st.sidebar.text_input(
    "System Prompt Path",
    value=str(ARTIFACTS_DIR / "system_prompt.md"),
)
tools_path = st.sidebar.text_input(
    "Tools Path",
    value=str(ARTIFACTS_DIR / "tools.yaml"),
)

history_window = st.sidebar.number_input("History Window (turns)", min_value=1, max_value=20, value=5)
max_tool_rounds = st.sidebar.number_input("Max Tool Rounds", min_value=1, max_value=10, value=4)

model_override = st.sidebar.text_input("Model Override (Optional)", value="")

# Load artifacts và tính version hash
sys_prompt_file = Path(system_prompt_path)
tools_file = Path(tools_path)

# ✅ Đoạn code đã sửa
if sys_prompt_file.exists() and tools_file.exists():
    system_prompt = sys_prompt_file.read_text(encoding="utf-8")
    tool_declarations = load_tool_declarations(tools_file)
    openai_tools = to_openai_tools(tool_declarations)
    artifact_version = build_artifact_version(version_label, sys_prompt_file, tools_file)

    # Chuyển đổi artifact_version thành dict an toàn
    version_data = artifact_version_dict(artifact_version)

    st.sidebar.markdown("---")
    st.sidebar.subheader("📌 Version & Artifact Info")
    st.sidebar.code(f"Version: {version_data.get('artifact_version', '')}")
    
    # Lấy hash an toàn từ dict (tránh AttributeError)
    prompt_sha = version_data.get("system_prompt_sha256", "") or getattr(artifact_version, "system_prompt_sha", "")
    tools_sha = version_data.get("tools_sha256", "") or getattr(artifact_version, "tools_sha", "")

    if prompt_sha:
        st.sidebar.caption(f"Prompt SHA: `{str(prompt_sha)[:8]}`")
    if tools_sha:
        st.sidebar.caption(f"Tools SHA: `{str(tools_sha)[:8]}`")
else:
    st.sidebar.error("Không tìm thấy file system prompt hoặc tools.yaml!")
    st.stop()

# Đổi cấu hình thì xóa chat cũ để tạo session mới
if st.sidebar.button("🔄 Reset Chat Session"):
    st.session_state.messages = []
    st.session_state.turns = []
    st.session_state.transcript_id = None
    st.rerun()

# --- MAIN UI: TIÊU ĐỀ & TRACE VIEW ---
st.title("🤖 Interactive Research Agent")

# Hiển thị Transcript File Path hiện tại nếu có
if st.session_state.transcript_id:
    st.info(f"📂 Transcript active: `transcripts/{st.session_state.transcript_id}.transcript.json`", icon="📝")

# Hiển thị toàn bộ lịch sử hội thoại + Tool Execution Trace
for turn in st.session_state.turns:
    # User message
    with st.chat_message("user"):
        st.markdown(turn["user"])

    # Assistant response & Tool trace details
    with st.chat_message("assistant"):
        # Log chi tiết các Tool Round
        if turn.get("rounds"):
            for r in turn["rounds"]:
                if r.get("tool_calls"):
                    with st.expander(f"⚙️ Round {r['round']} - Tool Calls ({len(r['tool_calls'])})", expanded=False):
                        for call in r["tool_calls"]:
                            st.write(f"**Tool:** `{call['name']}`")
                            st.json(call["args"], expanded=False)

                        for res in r.get("tool_results", []):
                            st.write(f"**Result for `{res['tool']}`:**")
                            st.json(res["result"], expanded=False)

        # Content cuối cùng
        st.markdown(turn.get("assistant_text") or "")

# --- CỬA SỔ NHẬP LIỆU ---
if user_input := st.chat_input("Nhập câu hỏi hoặc yêu cầu..."):
    # Khởi tạo ID transcript nếu là turn đầu tiên
    if not st.session_state.transcript_id:
        timestamp = datetime.now().strftime("%Y%m%dT%H%M%S%f")
        st.session_state.transcript_id = "_".join([
            safe_slug(version_label),
            safe_slug(provider_name),
            timestamp,
        ])

    # Hiển thị ngay message của user
    with st.chat_message("user"):
        st.markdown(user_input)

    # Chuẩn bị context
    provider = make_provider(provider_name)
    selected_model = model_override.strip() or getattr(provider, "default_model", None)

    messages = [
        {"role": "system", "content": system_prompt},
        *trim_history(st.session_state.messages, history_window),
        {"role": "user", "content": user_input},
    ]

    turn_record: dict[str, Any] = {
        "turn_index": len(st.session_state.turns) + 1,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "user": user_input,
        "status": "started",
        "assistant_text": None,
        "rounds": [],
        "tool_events": [],
    }

    # Thực thi Agent Loop
    with st.chat_message("assistant"):
        with st.spinner("Agent đang xử lý và gọi tool..."):
            try:
                result = run_model_tool_loop(
                    provider=provider,
                    messages=messages,
                    tools=openai_tools,
                    model=selected_model,
                    max_tool_rounds=max_tool_rounds,
                )
                turn_record.update(result)
                assistant_text = result["assistant_text"]

                # Hiển thị trace trực tiếp ngay trong luồng xử lý
                if result.get("rounds"):
                    for r in result["rounds"]:
                        if r.get("tool_calls"):
                            with st.expander(f"⚙️ Round {r['round']} - Tool Calls", expanded=True):
                                for call in r["tool_calls"]:
                                    st.write(f"**Tool:** `{call['name']}`")
                                    st.json(call["args"], expanded=False)

                                for res in r.get("tool_results", []):
                                    st.write(f"**Result:**")
                                    st.json(res["result"], expanded=False)

                st.markdown(assistant_text)

                # Lưu vào history
                st.session_state.messages.append({"role": "user", "content": user_input})
                st.session_state.messages.append({"role": "assistant", "content": assistant_text})

            except Exception as exc:
                error_msg = f"{type(exc).__name__}: {str(exc)}"
                turn_record.update({
                    "status": "provider_error",
                    "error": error_msg,
                })
                st.error(f"Lỗi: {error_msg}")

    turn_record["ended_at"] = datetime.now().isoformat(timespec="seconds")
    st.session_state.turns.append(turn_record)

    # Lưu Transcript JSON
    transcript_path = TRANSCRIPTS_DIR / f"{st.session_state.transcript_id}.transcript.json"
    full_transcript = {
        "transcript_id": st.session_state.transcript_id,
        **artifact_version_dict(artifact_version),
        "provider": provider_name,
        "model": selected_model,
        "system_prompt": str(sys_prompt_file),
        "tools": str(tools_file),
        "history_window": history_window,
        "max_tool_rounds": max_tool_rounds,
        "created_at": st.session_state.turns[0]["started_at"],
        "updated_at": datetime.now().isoformat(timespec="seconds"),
        "turns": st.session_state.turns,
    }
    write_transcript(transcript_path, full_transcript)
    st.rerun()