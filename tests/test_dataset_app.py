"""Kiểm tra thao tác Streamlit: duyệt có xác nhận, mở lại và export tại máy."""

import json
import os
from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import test_dataset_workflow as fixtures

APP = Path(__file__).resolve().parents[1] / "src/dataset_app.py"


class DatasetAppTest(TestCase):
    def open_fixture(self):
        case = fixtures.DatasetWorkflowTest()
        case.setUp()
        self.addCleanup(case.doCleanups)
        env = patch.dict(os.environ, {"MUSICGEN_DATA_DIR": str(case.data_dir)})
        env.start()
        self.addCleanup(env.stop)
        app = AppTest.from_file(str(APP), default_timeout=20).run()
        self.assertFalse(app.exception)
        return case, app

    def test_empty_state_has_no_automatic_processing(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {"MUSICGEN_DATA_DIR": temp}), patch("dataset_workflow.process_video") as process:
            app = AppTest.from_file(str(APP), default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertIn("Chưa có video", app.info[0].value)
            process.assert_not_called()

    def test_keep_all_requires_confirmation_then_exports(self):
        case, app = self.open_fixture()
        before = (case.directory / "metadata.json").read_bytes()
        self.assertTrue(app.button(key="review_export").disabled)
        app.button(key="keep_all").click().run()
        self.assertFalse(app.exception)
        self.assertEqual({row["decision"] for row in app.session_state["draft_rows"]}, {"keep"})
        self.assertEqual(before, (case.directory / "metadata.json").read_bytes())
        self.assertTrue(app.button(key="review_export").disabled)
        app.checkbox(key="review_confirmed").check().run()
        self.assertFalse(app.button(key="review_export").disabled)
        app.button(key="review_export").click().run()
        self.assertFalse(app.exception)
        metadata = json.loads((case.directory / "metadata.json").read_text())
        self.assertEqual(metadata["training_ready_segments"], 3)
        self.assertEqual(len(list((case.data_dir / "exports").glob("*/train/metadata.jsonl"))), 1)
        # Phiên mới nạp lại quyết định đã lưu từ file, không chỉ từ session cũ.
        reopened = AppTest.from_file(str(APP), default_timeout=20).run()
        self.assertFalse(reopened.exception)
        self.assertEqual({row["decision"] for row in reopened.session_state["draft_rows"]}, {"keep"})

    def test_video_form_opens_processed_result(self):
        case, app = self.open_fixture()
        url = "https://youtu.be/7kaU8h_d73U"
        next(widget for widget in app.text_input if widget.label == "Link YouTube").set_value(url)
        with patch("dataset_workflow.process_video", return_value=(case.directory, True)) as process:
            next(button for button in app.button if button.label == "Xử lý video").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["selected_dataset"], str(case.directory))
        self.assertEqual(process.call_args.args[:3], (url, "sao_truc", case.data_dir))

    def test_split_preview_requires_confirmation_and_persists(self):
        case, app = self.open_fixture()
        from dataset_splits import snapshot, apply_assignments
        groups, versions, _ = snapshot([case.directory])
        source = groups[0]["source"]
        apply_assignments([case.directory], {source: "unassigned"}, versions)
        app = AppTest.from_file(str(APP), default_timeout=20).run()
        before = (case.directory / "metadata.json").read_bytes()
        app.button(key="propose_splits").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(before, (case.directory / "metadata.json").read_bytes())
        app.button(key="apply_splits").click().run()
        self.assertFalse(app.exception)
        self.assertEqual({r["split"] for r in json.loads((case.directory / "metadata.json").read_text())["records"]}, {"train"})
        reopened = AppTest.from_file(str(APP), default_timeout=20).run()
        self.assertFalse(reopened.exception)
        self.assertNotIn("split_preview", reopened.session_state)

    def test_caption_edit_survives_audio_selection_rerun(self):
        case, app = self.open_fixture()
        # AppTest chưa hỗ trợ thao tác data_editor. Gửi trạng thái JSON như browser
        # thay vì sửa SessionState (AppTest bỏ widget chưa hỗ trợ ở lần rerun sau).
        from streamlit.proto.WidgetStates_pb2 import WidgetState
        edits = {"edited_rows": {"0": {"prompt_vi": "Caption tôi đang chỉnh"}}, "added_rows": [], "deleted_rows": []}

        def rerun_with_table():
            widgets = app._tree.get_widget_states()
            widgets.widgets.append(WidgetState(id=app.dataframe[0].proto.id, string_value=json.dumps(edits)))
            app._run(widgets, timeout=20)

        rerun_with_table()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["draft_rows"][0]["prompt_vi"], "Caption tôi đang chỉnh")
        audio_picker = next(widget for widget in app.selectbox if widget.label == "Chọn đoạn để nghe")
        audio_picker.select("sao_truc_video_1")
        rerun_with_table()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["draft_rows"][0]["prompt_vi"], "Caption tôi đang chỉnh")
        app.checkbox(key="review_confirmed").check()
        rerun_with_table()
        app.button(key="save_review").click()
        rerun_with_table()
        self.assertFalse(app.exception)
        metadata = json.loads((case.directory / "metadata.json").read_text())
        self.assertEqual(metadata["records"][0]["prompt_vi"], "Caption tôi đang chỉnh")
