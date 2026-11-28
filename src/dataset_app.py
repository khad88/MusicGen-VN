"""Giao diện local: streamlit run src/dataset_app.py."""

from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path

import streamlit as st

from dataset_workflow import (PROJECT_DIR, clip_path, discover_datasets, export_selection,
                              load_review, process_video, save_review, review_revision)
from dataset_splits import (snapshot, propose, statistics, statistics_by_instrument, coverage_warnings,
                            channel_warnings, load_source_channels,
                            apply_assignments, OPTIONS)

INSTRUMENTS = {"sao_truc": "Sáo trúc", "dan_bau": "Đàn bầu", "dan_tranh": "Đàn tranh"}


def split_panel(directories, data_dir, export_sources):
    st.subheader("4. Chia tập theo bản thu")
    st.caption("Một nguồn luôn nằm trọn trong một tập. Tỷ lệ tính trên clip đã duyệt và đã lưu, gồm cả các clip gối đầu; không phải thời lượng thu độc lập.")
    try:
        groups, versions, _ = snapshot(directories)
        st.write("**Phân bố đang lưu**")
        st.dataframe(statistics(groups), hide_index=True)
        st.caption("Thống kê trên toàn bộ nguồn đã xử lý. Tỷ lệ của bản export có thể khác nếu chỉ chọn một phần nguồn.")
        st.dataframe(groups, hide_index=True)
        columns = st.columns(3)
        ratios = [col.number_input(label, min_value=0, max_value=100, value=value, step=1)
                  for col, label, value in zip(columns, ("Train (%)", "Validation (%)", "Test (%)"), (80, 10, 10))]
        preserve = st.checkbox("Giữ nguyên các nguồn đã phân tập", value=True, key="preserve_splits")
        st.caption("Nguồn cũ có thể đang mặc định train. Bỏ chọn để đề xuất chia lại toàn bộ; sau khi bắt đầu train, nên giữ nguyên bộ validation/test.")
        if sum(ratios) != 100:
            st.warning("Tổng tỷ lệ cần bằng 100%.")
        if st.button("Đề xuất chia tập", key="propose_splits", disabled=sum(ratios) != 100):
            assignments = propose(groups, ratios, preserve, channels=load_source_channels(data_dir))
            st.session_state["split_preview"] = {
                "versions": versions, "ratios": ratios, "preserve": preserve,
                "rows": [{"source": g["source"], "clips": g["clips"], "split": assignments[g["source"]]} for g in groups],
            }
            st.session_state["split_editor_version"] = st.session_state.get("split_editor_version", 0) + 1
        preview = st.session_state.get("split_preview")
        if preview:
            stale = preview["versions"] != versions or preview["ratios"] != ratios or preview["preserve"] != preserve
            st.write("**Xem trước — chưa lưu**")
            st.caption("Có thể đổi tập của từng nguồn trong bảng này. Mọi clip của nguồn sẽ đổi cùng nhau.")
            rows = st.data_editor(preview["rows"], hide_index=True, num_rows="fixed",
                                  disabled=["source", "clips"], key=f"split_editor_{st.session_state['split_editor_version']}",
                                  column_config={"split": st.column_config.SelectboxColumn("Tập", options=list(OPTIONS), required=True)})
            assignments = {r["source"]: r["split"] for r in rows}
            st.dataframe(statistics(groups, assignments), hide_index=True)
            st.write("**Theo từng nhạc cụ**")
            st.dataframe(statistics_by_instrument(groups, assignments), hide_index=True)
            missing = [s for s, ratio in zip(("train", "val", "test"), ratios)
                       if ratio and not any(g["clips"] and assignments.get(g["source"]) == s for g in groups)]
            if missing:
                st.warning("Chưa có clip đã duyệt trong: " + ", ".join(missing) + ". Cần thêm nguồn độc lập hoặc chỉnh phân tập.")
            for warning in coverage_warnings(groups, assignments, ratios) + channel_warnings(
                    groups, assignments, load_source_channels(data_dir), ratios):
                st.warning(warning)
            st.caption("80/10/10 là mục tiêu gần đúng; không cắt một nguồn sang nhiều tập để ép tỷ lệ.")
            if stale:
                st.warning("Dữ liệu hoặc tùy chọn đã đổi. Bấm Đề xuất chia tập để tạo lại bản xem trước.")
            if st.button("Xác nhận lưu phân tập", disabled=stale, key="apply_splits"):
                apply_assignments(discover_datasets(data_dir), assignments, preview["versions"])
                # Chỉ đổi split, giữ nguyên caption đang chỉnh trên giao diện.
                selected = st.session_state.get("review_directory")
                if selected:
                    st.session_state["review_revision"] = review_revision(Path(selected))
                del st.session_state["split_preview"]
                st.session_state["notice"] = "Đã lưu phân tập cho toàn bộ clip của từng nguồn."
                st.rerun()
        if st.button("Export các nguồn đã chọn", key="export_saved", disabled=not export_sources):
            result = export_selection([Path(p) for p in export_sources], data_dir)
            st.success(f"Đã export {result['exported']} đoạn; phân bố: {result['splits']}")
        st.caption("Export dùng phân tập đã lưu và kết quả duyệt đã lưu. Nguồn chưa phân tập có clip được giữ sẽ chặn export.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        st.error(str(exc))


def reset_editor(directory: Path, rows: list[dict], revision: tuple) -> None:
    st.session_state["review_directory"] = str(directory)
    st.session_state["draft_rows"] = deepcopy(rows)
    st.session_state["editor_rows"] = deepcopy(rows)
    st.session_state["review_revision"] = revision
    st.session_state["editor_version"] = st.session_state.get("editor_version", 0) + 1
    st.session_state["review_confirmed"] = False


def main() -> None:
    st.set_page_config(page_title="Tạo dataset nhạc cụ Việt Nam", page_icon="🎵", layout="wide")
    data_dir = Path(os.environ.get("MUSICGEN_DATA_DIR", str(PROJECT_DIR / "data"))).resolve()
    st.title("Tạo dataset nhạc cụ Việt Nam")
    st.write("Dán link, nghe duyệt rồi xuất bộ dữ liệu sẵn sàng đưa lên Hugging Face.")
    if notice := st.session_state.pop("notice", None):
        st.success(notice)

    st.subheader("1. Thêm video")
    with st.form("new_video"):
        url = st.text_input("Link YouTube", placeholder="https://youtu.be/…")
        instrument = st.selectbox("Nhạc cụ", list(INSTRUMENTS), format_func=INSTRUMENTS.get)
        submitted = st.form_submit_button("Xử lý video", type="primary")
    st.caption("Xử lý toàn bài, mono 32 kHz, đoạn 4 giây gối đầu 2 giây. Chọn nguồn độc tấu phù hợp.")
    if submitted:
        try:
            with st.status("Đang tải và xử lý audio…", expanded=True) as status:
                progress = st.empty()
                log = st.empty()
                lines = []

                def report(line):
                    lines.append(line)
                    if "[1/2]" in line:
                        progress.write("Đang tải audio…")
                    elif "[2/2]" in line:
                        progress.write("Đang chuẩn hóa, cắt đoạn và ước lượng cao độ…")
                    log.code("\n".join(lines[-18:]), language="text")

                directory, reused = process_video(url, instrument, data_dir, report)
                status.update(label="Đã mở kết quả có sẵn" if reused else "Xử lý hoàn tất", state="complete", expanded=False)
            st.session_state["selected_dataset"] = str(directory)
            st.session_state["notice"] = "Đã mở kết quả. Bạn có thể nghe duyệt ở phần bên dưới."
            st.rerun()
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            st.error(str(exc))

    st.subheader("2. Nghe duyệt")
    directories = discover_datasets(data_dir)
    if not directories:
        st.info("Chưa có video đã xử lý. Thêm link ở trên để bắt đầu.")
        return
    names = {str(p): str(p.relative_to(data_dir / "processed")) for p in directories}
    if st.session_state.get("selected_dataset") not in names:
        st.session_state["selected_dataset"] = next(iter(names))
    selected = st.selectbox("Mở nguồn đã xử lý", list(names), format_func=names.get, key="selected_dataset")
    directory = Path(selected)
    try:
        metadata, saved_rows, revision = load_review(directory)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        st.error(f"Không mở được nguồn: {exc}")
        return
    if st.session_state.get("review_directory") != selected:
        reset_editor(directory, saved_rows, revision)
    elif st.session_state.get("review_revision") != revision:
        st.warning("Nguồn đã được cập nhật bên ngoài giao diện. Bấm mở lại để lấy phiên bản mới.")
        if st.button("Mở lại dữ liệu", key="reload_external"):
            reset_editor(directory, saved_rows, revision)
            st.rerun()
        return

    records = {r["id"]: r for r in metadata["records"]}
    clip_id = st.selectbox("Chọn đoạn để nghe", [r["id"] for r in saved_rows], key=f"clip_{selected}")
    try:
        st.audio(str(clip_path(directory, records[clip_id])), format="audio/wav")
    except (OSError, ValueError, KeyError) as exc:
        st.error(str(exc))
    record = records[clip_id]
    st.caption(f"Đoạn {record.get('start_time_s', '?')}–{record.get('end_time_s', '?')} giây trong bản gốc. Cao độ tự động là ước lượng.")
    edited = st.data_editor(
        st.session_state["editor_rows"], key=f"review_editor_{st.session_state['editor_version']}",
        hide_index=True, num_rows="fixed", disabled=["id"], height=320,
        column_config={
            "id": st.column_config.TextColumn("ID đoạn"),
            "decision": st.column_config.SelectboxColumn("Quyết định", options=["pending", "keep", "reject"], required=True),
            "prompt_en": st.column_config.TextColumn("Caption tiếng Anh", width="large"),
            "prompt_vi": st.column_config.TextColumn("Caption tiếng Việt", width="large"),
            "review_note": st.column_config.TextColumn("Ghi chú"),
        },
    )
    if edited != st.session_state["draft_rows"]:
        st.session_state["review_confirmed"] = False
    st.session_state["draft_rows"] = deepcopy(edited)
    st.caption("pending: chưa quyết định · keep: giữ · reject: loại. Chỉnh caption trực tiếp trong bảng.")
    current = next(row for row in edited if row["id"] == clip_id)
    st.write(f"**Caption đoạn đang nghe:** {current['prompt_vi']}")
    if st.button("Chọn giữ tất cả", key="keep_all"):
        for row in st.session_state["draft_rows"]:
            row["decision"] = "keep"
        st.session_state["editor_rows"] = deepcopy(st.session_state["draft_rows"])
        st.session_state["editor_version"] += 1
        st.session_state["review_confirmed"] = False
        st.rerun()
    counts = Counter(row["decision"] for row in edited)
    columns = st.columns(4)
    for column, label, value in zip(columns, ("Tổng đoạn", "Giữ", "Loại", "Chưa quyết định"),
                                    (len(edited), counts["keep"], counts["reject"], counts["pending"])):
        column.metric(label, value)

    st.subheader("3. Xác nhận và export")
    st.caption("Chỉ các đoạn được giữ và có caption đã duyệt mới được xuất. Các đoạn pending hoặc reject được bỏ qua.")
    reviewer = st.text_input("Tên người duyệt", value="leenguyen", key="reviewer")
    confirmed = st.checkbox("Tôi đã kiểm tra audio và caption của các đoạn chọn giữ.", key="review_confirmed")
    ready = []
    for path in directories:
        try:
            other = json.loads((path / "metadata.json").read_text(encoding="utf-8"))
            if any(r.get("review_status") == "approved" and r.get("caption_status") == "reviewed" for r in other.get("records", [])):
                ready.append(str(path))
        except (OSError, ValueError, TypeError, AttributeError):
            continue
    export_sources = st.multiselect(
        "Nguồn đưa vào bản export", list(names), default=list(dict.fromkeys([selected, *ready])),
        format_func=names.get, key=f"export_sources_{selected}",
        help="Mặc định gồm nguồn đang mở và các nguồn đã duyệt để gom cả dữ liệu cũ lẫn mới.",
    )
    save_column, export_column = st.columns(2)
    can_save = confirmed and bool(reviewer.strip())
    save_clicked = save_column.button("Lưu kết quả duyệt", disabled=not can_save, key="save_review")
    export_clicked = export_column.button("Xác nhận duyệt và export", type="primary",
                                          disabled=not can_save or selected not in export_sources, key="review_export")
    if save_clicked or export_clicked:
        saved = False
        try:
            with st.spinner("Đang lưu kết quả duyệt…"):
                result = save_review(directory, edited, reviewer, st.session_state["review_revision"])
                saved = True
                # Reset checkbox ở lần rerun kế tiếp, sau khi widget của lượt này kết thúc.
                st.session_state["review_directory"] = None
                if export_clicked:
                    result = export_selection([Path(p) for p in export_sources], data_dir)
                    st.session_state["last_export"] = result
                    st.session_state["notice"] = f"Đã export {result['exported']} đoạn đã duyệt."
                else:
                    st.session_state["notice"] = "Đã lưu kết quả duyệt. Bạn có thể mở lại nguồn bất cứ lúc nào."
            st.rerun()
        except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
            if saved:
                st.warning("Kết quả duyệt đã lưu; bước export chưa hoàn tất.")
            st.error(str(exc))

    split_panel(directories, data_dir, export_sources)

    exports = sorted((data_dir / "exports").glob("vietnamese-traditional-instruments_*/README.md"),
                     key=lambda p: p.stat().st_mtime_ns, reverse=True)
    if exports:
        with st.expander("Các bản export đã tạo", expanded=True):
            st.write("Dùng thư mục này với script upload Hugging Face khi bạn sẵn sàng.")
            for readme in exports[:10]:
                st.code(str(readme.parent), language="text")
    st.caption("Thay đổi trong bảng chỉ được ghi nhận khi bạn bấm lưu hoặc xác nhận duyệt và export.")


if __name__ == "__main__":
    main()
