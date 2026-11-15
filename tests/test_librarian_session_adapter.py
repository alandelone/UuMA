"""Unit tests for Librarian Session Card Adapter."""

from __future__ import annotations

import json

from uuma.librarian_conversational_adapter import ConversationalSourceAdapter
from uuma.librarian_session_adapter import (
    build_candidate_record_from_session_card,
    classify_session_category,
    clean_user_text,
    detect_project,
    parse_antigravity_session_data,
    parse_codex_session_data,
)


def test_clean_user_text() -> None:
    raw = (
        "<USER_SETTINGS_CHANGE>auto_apply: true</USER_SETTINGS_CHANGE>"
        "<ADDITIONAL_METADATA>context: null</ADDITIONAL_METADATA>"
        "<USER_REQUEST>\nFix the disk full issue on server\n</USER_REQUEST>"
    )
    cleaned = clean_user_text(raw)
    assert cleaned == "Fix the disk full issue on server"

    raw_plain = "Please inspect Yonc graph database"
    assert clean_user_text(raw_plain) == "Please inspect Yonc graph database"


def test_detect_project() -> None:
    assert detect_project(["/home/user/uuma/src/uuma/orbit.py"]) == "UuMA"
    assert detect_project(["c:\\CodeSpace_Local\\RSTV4\\src\\rstv4\\fieldkg.py"]) == "Scholar / RSTV4"
    assert detect_project([], text_corpus="Working on scholar literature tracking") == "Scholar / RSTV4"
    assert detect_project(["/mnt/nas/yonc/project_graph.sqlite3"]) == "Yonc"
    assert detect_project(["Z:\\Hardware-Lab-Workspace\\printer.cfg"]) == "Forge"
    assert detect_project([], text_corpus="random system check") == "General System"


def test_classify_session_category() -> None:
    # Operations
    cat, sub = classify_session_category(["check this 服务器 根分区已 100% 占满"], ["Cleared journal logs"])
    assert cat == "Experience"
    assert sub == "Troubleshooting & Operations"

    # Architecture
    cat, sub = classify_session_category(["讨论一下存储架构和硬链接去重方案"], ["Proposal: scheme A"])
    assert cat == "Decision"
    assert sub == "Architecture & Decision"

    # Release
    cat, sub = classify_session_category(["准备发布上线 librarian-publisher"], ["Deployed release"])
    assert cat == "Work & Artifacts"
    assert sub == "Release & Deployment"

    # Feature
    cat, sub = classify_session_category(["开发新的 session adapter 模块"], ["Implemented adapter"])
    assert cat == "Work & Artifacts"
    assert sub == "Feature Development"

    # General inquiry
    cat, sub = classify_session_category(["现在是什么时间"], ["It is afternoon."])
    assert cat == "History"
    assert sub == "General Inquiry"


def test_parse_antigravity_session_data() -> None:
    transcript = "\n".join([
        json.dumps({
            "step_index": 0,
            "source": "USER_EXPLICIT",
            "type": "USER_INPUT",
            "content": "<USER_REQUEST>\ncheck this: 服务器磁盘空间告警 100% 占满\n</USER_REQUEST>",
            "created_at": "2026-11-15T10:00:00Z"
        }),
        json.dumps({
            "step_index": 1,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "tool_calls": [{
                "name": "run_command",
                "args": {"CommandLine": "ssh ubuntu-server df -h /mnt/nas/backups"}
            }],
            "content": "正在排查磁盘空间占用情况，已发现 Librarian 存储堆积。",
            "created_at": "2026-11-15T10:01:00Z"
        }),
        json.dumps({
            "step_index": 2,
            "source": "USER_EXPLICIT",
            "type": "USER_INPUT",
            "content": "采用方案 A 硬链接去重并部署发布器",
            "created_at": "2026-11-15T10:05:00Z"
        }),
        json.dumps({
            "step_index": 3,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "tool_calls": [{
                "name": "edit_file",
                "args": {"Path": "c:\\Users\\Alandelone\\CodeSpace_Local\\UuMA\\src\\uuma\\librarian_publish.py"}
            }],
            "content": "已完成硬链接去重，释放了 111GB 物理空间，服务恢复正常运行。",
            "created_at": "2026-11-15T10:10:00Z"
        }),
    ])

    card = parse_antigravity_session_data(transcript, session_id="session-test-01")
    assert card is not None
    assert card.session_id == "session-test-01"
    assert card.project == "UuMA"
    assert card.category == "Experience"
    assert card.sub_category == "Troubleshooting & Operations"
    assert len(card.user_prompts) == 2
    assert "check this: 服务器磁盘空间告警" in card.initial_goal
    assert "已完成硬链接去重" in card.resolution_snippet
    assert "run_command" in card.tools_used
    assert "edit_file" in card.tools_used
    assert any("librarian_publish.py" in p for p in card.touched_files)

    # Build CandidateRecord
    rec = build_candidate_record_from_session_card(card, source_ref="brain/session-test-01/transcript.jsonl")
    assert rec.record_id == "session:antigravity-core:session-test-01"
    assert rec.project == "UuMA"
    assert rec.category == "Experience"
    assert "用户诉求 (User Voice)" in rec.full_content
    assert "解决结果与产出 (Resolution & Outcomes)" in rec.full_content
    assert len(rec.evidence) >= 1


def test_parse_codex_session_data() -> None:
    rollout = "\n".join([
        json.dumps({
            "type": "session_meta",
            "payload": {"session_id": "codex-test-uuid", "cwd": "/home/alandelone/uuma"}
        }),
        json.dumps({
            "ordinal": 1,
            "type": "user_msg",
            "payload": {"text": "Refactor database migrations for Postgres"}
        }),
        json.dumps({
            "ordinal": 2,
            "type": "agent_msg",
            "payload": {"text": "Resolved: Alembic migration scripts updated for Postgres 16."}
        }),
    ])

    card = parse_codex_session_data(rollout, session_id="codex-test-uuid")
    assert card is not None
    assert card.session_id == "codex-test-uuid"
    assert card.project == "UuMA"
    assert "Refactor database migrations" in card.initial_goal
    assert "Resolved: Alembic migration" in card.resolution_snippet

    rec = build_candidate_record_from_session_card(card, source_ref="rollout.jsonl")
    assert rec.record_id == "session:codex-sessions:codex-test-uuid"
    assert len(rec.evidence) >= 1


def test_conversational_source_adapter_modes() -> None:
    transcript = "\n".join([
        json.dumps({
            "step_index": 0,
            "source": "USER_EXPLICIT",
            "type": "USER_INPUT",
            "content": "<USER_REQUEST>\nFix catalog backward compatibility\n</USER_REQUEST>",
            "created_at": "2026-11-12T10:00:00Z"
        }),
        json.dumps({
            "step_index": 1,
            "source": "MODEL",
            "type": "PLANNER_RESPONSE",
            "content": "Fixed: Implemented dual write to catalog.json.",
            "created_at": "2026-11-12T10:01:00Z"
        }),
    ])

    # Mode 1: session card mode (default)
    adapter_session = ConversationalSourceAdapter("antigravity-core")
    records_session = adapter_session.extract(transcript, source_ref="brain/agy-01/logs/transcript.jsonl")
    assert len(records_session) == 1
    assert "用户诉求" in records_session[0].full_content
    assert records_session[0].record_id.startswith("session:antigravity-core:")

    # Mode 2: episode mode
    adapter_episode = ConversationalSourceAdapter("antigravity-core", mode="episode")
    records_episode = adapter_episode.extract(transcript, source_ref="brain/agy-01/logs/transcript.jsonl")
    assert len(records_episode) >= 1
    assert records_episode[0].record_id.startswith("rec_antigravity-core_")
