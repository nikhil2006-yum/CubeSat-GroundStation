from cubesat_ground_station.app import main


def test_main_runs_without_error(monkeypatch, capsys):
    main()
    captured = capsys.readouterr()
    assert "CubeSat Ground Station app is ready." in captured.out
