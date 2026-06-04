from wiremark.keybindings import (
    DEFAULT_KEYBINDINGS,
    load_keybinding_overrides,
    reset_keybindings,
    resolved_keybindings,
    save_keybinding_overrides,
)


def test_default_keybindings_include_fit_circuit() -> None:
    assert DEFAULT_KEYBINDINGS["view.fit_circuit"].shortcuts == ("F",)


def test_keybinding_overrides_save_load_and_resolve(tmp_path) -> None:
    path = tmp_path / "keybindings.json"

    save_keybinding_overrides({"view.fit_circuit": "Ctrl+F"}, path)

    overrides = load_keybinding_overrides(path)
    assert overrides == {"view.fit_circuit": "Ctrl+F"}
    assert resolved_keybindings(overrides)["view.fit_circuit"] == ("Ctrl+F",)


def test_reset_keybindings_removes_overrides(tmp_path) -> None:
    path = tmp_path / "keybindings.json"
    save_keybinding_overrides({"view.fit_circuit": "Ctrl+F"}, path)

    reset_keybindings(path)

    assert load_keybinding_overrides(path) == {}
