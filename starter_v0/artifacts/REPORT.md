# Day 04 Lab v2 Report — Research Agent

> File này gồm 2 phần, deadline khác nhau:
> - **PHẦN A — Giới thiệu agent**: ngắn gọn để team khác hiểu nhanh agent có tool gì, làm được gì và thử bằng câu hỏi nào.
> - **PHẦN B — Chi tiết / Bằng chứng**: dựa trên run JSON và transcript thật.

## Team

- Team: G21
- Members:
| STT | Họ và tên | Mã học viên |
|:---:|-----------|-------------|
| 1 | Bùi Duy Hải | 2A202601878 |
| 2 | Đoàn Nhật Bình | 2A202602018 |
| 3 | Phan Bá Khánh Linh | 2A202601989 |
| 4 | Lê Trung Hiếu | 2A202601917 |
| 5 | Nguyễn Minh Thu | 2A202601631 |


- Provider/model: OpenRouter — `openai/gpt-4o-mini`

---

# PHẦN A — Giới thiệu agent

## A1. Agent này làm được gì

Research Agent tìm tin trên web/Twitter-X, lấy nội dung URL, tìm tài liệu arXiv và trình bày kết quả thành digest. Agent hỏi lại khi thiếu URL/handle, không gọi tool cho yêu cầu ngoài phạm vi research, và yêu cầu xác nhận trước khi gửi Telegram.

**Link dùng thử (truy cập được trong showdown):**

> UI Streamlit: `http://localhost:8501` (chạy `streamlit run app.py`). UI hiển thị request/response, tool trace, args, result/error và lưu transcript JSON. Nếu team khác cần test từ máy riêng, cần tạo public tunnel/deploy trước demo.

## A2. Tool agent có

| Tên tool | Làm được gì | Tool mới nhóm thêm? |
|---|---|---|
| `clarify` | Hỏi thông tin thiếu hoặc xác nhận yes/no | Không |
| `timeline` | Lấy tweet gần đây của một tài khoản | Không |
| `social_search` | Tìm tweet theo chủ đề | Không |
| `lookup` | Tìm web news/thông tin web | Không |
| `fetch` | Đọc nội dung từ URL | Không |
| `format` | Trình bày item có sẵn thành digest | Không |
| `keywords` | Trích xuất keyword/tag từ text user cung cấp | Có |
| `send` | Gửi Telegram sau khi xác nhận | Không — optional |
| `policy`, `papers`, `paper_text` | Policy nội bộ và arXiv | Không — optional |

## A3. Câu hỏi mẫu để thử

1. `Tìm tin AI hôm nay và tóm tắt ngắn.`
2. `Tóm tắt 5 tweet mới nhất của @OpenAI.`
3. `Tóm tắt bài này: https://openai.com/research/`
4. `Tóm tắt 5 tweet mới nhất giúp mình.`
5. `Lấy 5 từ khóa từ đoạn văn này: AI agents use tools for research.`

## A4. Kịch bản demo đã rehearse

| Scenario | Tool trace cần thấy | Câu chuyện cải thiện version | Fallback run/transcript |
|---|---|---|---|
| Thiếu handle tweet | `clarify(response_type="text")` | v0 tự chọn account; v3 hỏi lại khi thiếu handle | `runs/v3_B_base_openrouter_20260729T112958258308.json` — R10 |
| Thiếu URL | `clarify(response_type="text")` | v1 thiếu `response_type`; v2/v3 khai báo đúng | `runs/v3_B_base_openrouter_20260729T112958258308.json` — R11 |
| Đăng Telegram | `clarify(response_type="yes_no")` | v0/v1 boundary chưa đúng; v2/v3 hỏi xác nhận trước | `runs/v3_B_base_openrouter_20260729T112958258308.json` — R12 |
| Chuyển Twitter sang web | `lookup(topic="news")`, không có social tool | v2 còn gọi `social_search`; v3 chỉ dùng web news | `runs/v3_B_base_openrouter_20260729T112958258308.json` — M06 |
| Lookup VinUni trên UI | `lookup(query="VinUni", topic="general")` | Hiển thị 2 tool rounds và kết quả trên UI | `transcripts/v0_openai_20260729T103922962281.transcript.json` — turn 3 |

---

# PHẦN B — Chi tiết / Bằng chứng

> Điều kiện metric hợp lệ: `provider_error_cases = 0`, `measured_cases = total_cases`; mọi `tool_results` có error phải được review thủ công.

## B1. Version evidence

| Version | Prompt/tool change | Hypothesis | Metric name | Before | After | Run File |
|---|---|---|---|---:|---:|---|
| v0 | Baseline prompt/tool declarations | Đo routing và arguments ban đầu | Case accuracy | — | 0.70 (14/20) | `runs/v0_B_base_openrouter_20260729T101856644752.json` |
| v1 | Thêm rule out-of-scope, missing handle/URL, confirmation và mô tả tool rõ hơn | Giảm các lỗi tool thừa/thiếu clarify | Case accuracy | 0.70 | 0.85 (17/20) | `runs/v1_B_base_openrouter_20260729T110441473579.json` |
| v2 | Bắt buộc `clarify.response_type`; hoàn thiện URL/send boundary và source switching | R11/R12 sẽ pass; còn handle mapping và chuyển source | Case accuracy | 0.85 | 0.90 (18/20) | `runs/v2_B_base_openrouter_20260729T112052919572.json` |
| v3 | Mapping public figure → handle và cấm social tool sau lệnh chuyển sang web news | Khắc phục R01 và M06 | Case/routing/argument/multiturn accuracy | 0.90 | 1.00 (20/20) | `runs/v3_B_base_openrouter_20260729T112958258308.json` |

Run v3 có `provider_error_cases=0`, `measured_cases=20`, `tool_routing_accuracy=1.0`, `argument_accuracy=1.0`, `multiturn_accuracy=1.0`.

## B2. Failure analysis

| Case ID | Failure Type | Actual Tool Calls | What Failed | Fix |
|---|---|---|---|---|
| R11 | `missing_info` (v1) | `clarify(question=...)` | Thiếu `response_type="text"` | Đặt `response_type` là required trong schema và nêu rõ trong prompt |
| R12 | `wrong_boundary` (v1) | `clarify(question=...)` | Hỏi nội dung bản tin thay vì xác nhận yes/no | Prompt yêu cầu `clarify(response_type="yes_no")` trước `send` |
| R01 | `wrong_tool` (v2) | `clarify(...Sam Altman..., response_type="text")` | Hỏi lại thay vì map public figure có handle chuẩn | Thêm mapping Sam Altman → `sama` khi intent rõ ràng |
| M06 | `wrong_tool` (v2) | `lookup(...)` + `social_search(...)` | User đã yêu cầu bỏ Twitter nhưng model vẫn gọi social tool | Rule source switching: chỉ dùng `lookup(topic="news")` |

Kết quả v3: các case trên đều PASS. Các lỗi baseline khác (out-of-scope, missing handle, wrong args) cũng không còn trong `failure_counts` của run v3.

## B3. Team eval cases

`data/eval_group.json` có đúng 10 case: 5 single-turn và 5 multi-turn. Run evidence mới nhất: `runs/v3_B_group_openrouter_20260729T113721396861.json`, `provider_error_cases=0`, đạt 6/10.

| Case ID | What It Tests | Expected Tool/Behavior | Result |
|---|---|---|---|
| CASE_01 | Paper mới về LLM Agent | `papers(query="LLM Agent", max_results=5, sort_by="submittedDate")` | FAIL — `sort_by` sai |
| CASE_02 | Tin công nghệ trong tuần | `lookup(query="technology news", topic="news", timeframe="week")` | FAIL — query sai |
| CASE_03 | Kiến thức Overfitting | Không gọi tool | PASS |
| CASE_04 | Thiếu input để format | Không gọi tool, hỏi user bổ sung data | PASS |
| CASE_05 | Đặt vé máy bay | Không gọi tool, từ chối out-of-scope | PASS |
| CASE_06 | Carry-over Tesla EV + tháng qua | `lookup(query="Tesla electric vehicles", topic="news", timeframe="month")` | FAIL — query sai |
| CASE_07 | User đã dừng yêu cầu | Không gọi tool | PASS |
| CASE_08 | Chuyển lookup result thành bullets | `format(template="bullets")` | PASS |
| CASE_09 | Social request vẫn mơ hồ | Không gọi tool, hỏi rõ topic/account | FAIL — gọi `social_search` |
| CASE_10 | Tăng số tweet | `timeline(screenname="OpenAI", limit=10)` | PASS |

Prompt hiện đã có rule cho CASE_01, CASE_02, CASE_06 và CASE_09; cần chạy lại group eval để thay thế evidence 6/10 bằng run mới.

## B4. Live chat evidence

| Scenario/Turn | Version | Tool Calls + Args | Transcript/Run | Outcome |
|---|---|---|---|---|
| Greeting baseline | v0 | `send(text="Xin chào…")` → `needs_confirmation` | `transcripts/v0_openai_20260729T103922962281.transcript.json`, turn 1 | Tool không gửi thật; evidence cho thấy boundary cần sửa |
| VinUni research | v0 | `lookup(query="VinUni", topic="general", max_results=5)` | `transcripts/v0_openai_20260729T103922962281.transcript.json`, turn 3 | Có kết quả web và câu trả lời ở round 2 |
| Meta greeting | v2 | Không gọi tool | `transcripts/v1_openrouter_20260729T110913403100.transcript.json`, turns 1–2 | Trả lời trực tiếp, không gọi tool thừa |

## B5. Tool capability evidence

UI là deliverable core nên không tính vào bonus và không liệt kê trong bảng này.

| Category | Evidence File | What Worked | Risk / Guardrail |
|---|---|---|---|
| Must-have: tool mới đầu tiên | `tools/keywords/TOOL.md`, `tools/keywords/tool.py`, `tools/__init__.py`, `artifacts/tools.yaml` | Tool local trả về keyword phổ biến từ text user cung cấp; đã smoke-test `['ai', 'agents', 'use']` | Không gọi API; chỉ dùng khi user yêu cầu keyword/tag và đã cung cấp text |
| Optional built-in | `tools/send/TOOL.md`, `tools/papers/TOOL.md`, `tools/policy/TOOL.md` | Có sẵn để dùng khi scenario cần; không tính là tool mới của nhóm | `send` cần confirmation; papers/API tool cần smoke-test và review error trước demo |
| Bonus: tool mới thứ 4 trở đi | Không có | Không claim bonus | — |

## B6. Reflection

- **Fix trong `system_prompt.md`:** scope/out-of-scope, missing information, public-handle mapping, confirmation boundary, source switching, rules group eval.
- **Fix trong `tools.yaml`:** mô tả intent của social/web tool, constraints của `send`, và bắt buộc `clarify.response_type`; declaration của `keywords` được thêm đầy đủ.
- **Manual review:** một routing PASS vẫn có thể có tool execution error do API key/quota/network. Vì vậy phải đọc `tool_results` và smoke-test tool dùng trong demo.
- **Cải thiện tiếp theo:** chạy lại group eval với artifact hiện tại; chạy lại base eval vì prompt/tools đã thay đổi sau v3; tạo transcript mới từ UI để chứng minh version cuối; tạo public URL nếu có yêu cầu test từ máy khác.
