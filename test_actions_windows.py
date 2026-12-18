# test_actions_windows.py
# Tests the Windows action logic with mocked subprocess/tasklist calls.
# These check the code's behaviour, not whether the real paths or apps are
# correct on any particular machine -- that can only be confirmed on Windows.

from unittest import mock

import actions_windows as aw


def test_every_open_action_has_a_close_partner():
    for name in aw.ACTIONS:
        if name.startswith("open "):
            partner = "close " + name[len("open "):]
            assert partner in aw.ACTIONS, f"missing: {partner}"


def test_actions_that_can_lose_work_require_confirmation():
    risky = ["close notepad", "close metatrader", "close knime", "close power bi", "close chrome"]
    for name in risky:
        assert aw.ACTIONS[name]["confirm"] is True, name


def test_notepad_opens_and_closes():
    with mock.patch("actions_windows.is_running", return_value=False), \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        reply = aw.run_action("open notepad")
    assert fake_popen.call_args.args[0] == ["notepad.exe"]
    assert reply == "Opening Notepad."

    with mock.patch("actions_windows.subprocess.run") as fake_run:
        fake_run.return_value = mock.Mock(returncode=0, stderr="")
        aw.run_action("close notepad")
    assert fake_run.call_args.args[0] == ["taskkill", "/IM", "notepad.exe", "/F"]


def test_notepad_does_not_duplicate_when_already_open():
    with mock.patch("actions_windows.is_running", return_value=True), \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        reply = aw.run_action("open notepad")
    fake_popen.assert_not_called()
    assert reply == "Notepad is already open."


def test_metatrader_uses_the_configured_path():
    with mock.patch.dict("os.environ", {"NOVA_MT5": r"D:\Broker\terminal64.exe"}), \
         mock.patch("actions_windows.is_running", return_value=False), \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        aw.run_action("open metatrader")
    assert fake_popen.call_args.args[0] == [r"D:\Broker\terminal64.exe"]


def test_python_window_closes_by_its_title_not_every_cmd_window():
    with mock.patch("actions_windows.subprocess.run") as fake_run:
        fake_run.return_value = mock.Mock(returncode=0, stderr="")
        aw.run_action("close python")
    command = fake_run.call_args.args[0]
    assert command[0] == "taskkill" and "Nova Python" in " ".join(command)


def test_power_bi_reports_clearly_when_not_found():
    with mock.patch("actions_windows.power_bi_path", return_value=None):
        reply = aw.run_action("open power bi")
    assert "NOVA_POWER_BI" in reply


def test_pgadmin_reports_clearly_when_not_found():
    with mock.patch("actions_windows.pgadmin_path", return_value=None):
        reply = aw.run_action("open pgadmin")
    assert "NOVA_PGADMIN" in reply


def test_chrome_does_not_duplicate_when_the_port_is_already_answering():
    with mock.patch.dict(aw.ACTIONS["open chrome"], {"is_open": lambda: True}), \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        reply = aw.run_action("open chrome")
    fake_popen.assert_not_called()
    assert reply == "Chrome is already open."


def test_chrome_launch_uses_its_own_profile_and_debug_port():
    with mock.patch.dict(aw.ACTIONS["open chrome"], {"is_open": lambda: False}), \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        aw.run_action("open chrome")
    command = fake_popen.call_args.args[0]
    assert "--remote-debugging-port=9222" in command
    assert any(arg.startswith("--user-data-dir=") for arg in command)


def test_open_gmail_switches_to_existing_tab():
    fake_tabs = [{"id": "abc", "type": "page", "url": "https://mail.google.com/mail/u/0"}]
    with mock.patch("actions_windows.find_tabs", return_value=fake_tabs), \
         mock.patch("actions_windows.urllib.request.urlopen") as fake_open, \
         mock.patch("actions_windows.subprocess.Popen") as fake_popen:
        reply = aw.run_action("open gmail")
    fake_popen.assert_not_called()
    assert "/json/activate/abc" in fake_open.call_args.args[0]
    assert reply == aw.ACTIONS["open gmail"]["already_open"]


def test_close_gmail_closes_matching_tabs():
    fake_tabs = [{"id": "abc", "type": "page", "url": "https://mail.google.com"}]
    with mock.patch("actions_windows.find_tabs", return_value=fake_tabs), \
         mock.patch("actions_windows.urllib.request.urlopen") as fake_open:
        reply = aw.run_action("close gmail")
    assert "/json/close/abc" in fake_open.call_args.args[0]
    assert reply == aw.ACTIONS["close gmail"]["reply"]


def test_close_without_debugging_port_explains_why():
    with mock.patch("actions_windows.find_tabs", side_effect=OSError("refused")):
        reply = aw.run_action("close gmail")
    assert "remote control" in reply


def test_taskkill_not_running_gives_a_clear_reply():
    with mock.patch("actions_windows.subprocess.run") as fake_run:
        fake_run.return_value = mock.Mock(returncode=128, stderr="")
        reply = aw.run_action("close notepad")
    assert "doesn't seem to be running" in reply


def test_missing_program_gives_a_clear_reply():
    with mock.patch("actions_windows.subprocess.Popen", side_effect=FileNotFoundError()), \
         mock.patch("actions_windows.is_running", return_value=False):
        reply = aw.run_action("open notepad")
    assert "couldn't find" in reply


def test_unknown_action_is_refused():
    assert aw.run_action("format c drive") == "I don't know how to do that."


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_") and callable(fn)]
    for test in tests:
        test()
    print(f"All {len(tests)} actions_windows tests passed.")
