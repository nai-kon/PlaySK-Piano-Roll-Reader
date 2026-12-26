from src.config import ConfigMng


def test_load_config(mocker):
    exists_path = "test/dummy_config/config.json"
    mocker.patch("src.config.CONFIG_PATH", new=exists_path)
    mngr = ConfigMng()
    assert mngr.last_midi_port == "loopMIDI Port 1"
    assert mngr.last_tracker == "Duo-Art"
    assert mngr.update_notified_version == "3.9.0"
    assert mngr.window_scale == "125%"
    assert mngr.theme == "Light"
    assert mngr.vacuum_ui == "Chart"

    empty_json_path = "test/dummy_config/empty_config.json"
    mocker.patch("src.config.CONFIG_PATH", new=empty_json_path)
    mngr = ConfigMng()
    assert mngr.last_midi_port == ""
    assert mngr.last_tracker == ""
    assert mngr.update_notified_version == ""
    assert mngr.window_scale == "100%"
    assert mngr.theme == "Dark"
    assert mngr.vacuum_ui == "Gauge"

    not_exists_path = "notexists.json"
    mocker.patch("src.config.CONFIG_PATH", new=not_exists_path)
    mngr = ConfigMng()
    assert mngr.last_midi_port == ""
    assert mngr.last_tracker == ""
    assert mngr.update_notified_version == ""
    assert mngr.window_scale == "100%"
    assert mngr.theme == "Dark"
    assert mngr.vacuum_ui == "Gauge"


def test_save_config(mocker):
    exists_path = "test/dummy_config/config2.json"
    mocker.patch("src.config.CONFIG_PATH", new=exists_path)
    mngr = ConfigMng()
    mngr.last_midi_port = "Japanese日本語"
    mngr.last_tracker = "2"
    mngr.update_notified_version = "3.9.1"
    mngr.window_scale = "150%"
    mngr.theme = "Light"
    mngr.vacuum_ui = "Chart"
    mngr.save_config()

    mngr = ConfigMng()
    assert mngr.last_midi_port == "Japanese日本語"
    assert mngr.last_tracker == "2"
    assert mngr.update_notified_version == "3.9.1"
    assert mngr.window_scale == "150%"
    assert mngr.theme == "Light"
    assert mngr.vacuum_ui == "Chart"

    # initialize with random value for next time
    mngr = ConfigMng()
    mngr.last_midi_port = "hogehoge"
    mngr.last_tracker = "fugafuga"
    mngr.update_notified_version = "4.0.0"
    mngr.window_scale = "125%"
    mngr.theme = "Dark"
    mngr.vacuum_ui = "Gauge"
    mngr.save_config()
