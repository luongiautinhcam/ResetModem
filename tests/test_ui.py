import tempfile
import tkinter as tk
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

from modem_reset.config import ConfigStore
from modem_reset.constants import APP_USER_MODEL_ID, STATUS_GETTING_IP, STATUS_NORMAL
from modem_reset.models import LogEntry, ResetRequestResult
from modem_reset.ui.main_window import MainWindow
from main import configure_windows_app_identity


class MainWindowTests(unittest.TestCase):
    def test_main_window_constructs_and_switches_language(self) -> None:
        controller = Mock()
        controller.public_ip = STATUS_GETTING_IP
        controller.drain_events.return_value = []
        controller.logs_snapshot.return_value = ()
        controller.request_reset.return_value = ResetRequestResult.STARTED

        with tempfile.TemporaryDirectory() as directory:
            root = tk.Tk()
            try:
                app = MainWindow(
                    root,
                    config_store=ConfigStore(Path(directory) / "config.ini"),
                    controller=controller,
                )
                root.update_idletasks()

                self.assertEqual("Modem Reset Tool v1.0.6", root.title())
                self.assertEqual("Mật khẩu modem:", app.password_label.cget("text"))
                self.assertEqual("Reset Modem", app.restart_button.cget("text"))
                self.assertGreaterEqual(root.winfo_width(), 400)
                self.assertGreaterEqual(root.winfo_height(), 300)

                app.language_var.set("en")
                app._change_language()
                root.update_idletasks()

                self.assertEqual("Modem password:", app.password_label.cget("text"))
                self.assertEqual("Activity history", app.log_frame.cget("text"))

                root.geometry("1x1")
                root.update()
                minimum = root.minsize()
                self.assertEqual(minimum, (root.winfo_width(), root.winfo_height()))
                for widget in (
                    app.restart_button, app.password_entry, app.save_password_check,
                    app.auto_reset_interval_entry, app.auto_reset_enabled_check, app.tree,
                ):
                    self.assertGreaterEqual(widget.winfo_width(), widget.winfo_reqwidth())
                    self.assertGreaterEqual(widget.winfo_height(), widget.winfo_reqheight())
                    self.assertLessEqual(
                        widget.winfo_rootx() + widget.winfo_width(),
                        root.winfo_rootx() + root.winfo_width(),
                    )

                app.password_var.set("test-only")
                app.restart_button.invoke()
                controller.request_reset.assert_called_once_with("test-only")

                now = datetime(2026, 12, 2, 10, 45)
                rows = tuple(LogEntry(i, now, "192.0.2.10", STATUS_NORMAL) for i in range(3))
                app._render_logs(rows[:2])
                app.tree.selection_set("0")
                app.tree.focus("0")
                app._render_logs((rows[2], rows[0]))
                self.assertEqual(("2", "0"), app.tree.get_children())
                self.assertEqual(("0",), app.tree.selection())
                self.assertEqual("0", app.tree.focus())
                controller.logs_snapshot.return_value = (rows[2], rows[0])
                app.language_var.set("vi")
                app._change_language()
                self.assertEqual(app.text("status_normal"), app.tree.set("0", "status"))
            finally:
                controller.close()
                root.destroy()

    @patch("main.sys.platform", "win32")
    @patch("main.ctypes.windll", create=True)
    def test_windows_app_identity_is_set_before_window_creation(self, windll: Mock) -> None:
        configure_windows_app_identity()

        windll.shell32.SetCurrentProcessExplicitAppUserModelID.assert_called_once_with(
            APP_USER_MODEL_ID
        )


if __name__ == "__main__":
    unittest.main()
