# TODO

## Short-term

- [ ] Migrate existing hosts: `hostname` values are currently used as SSH target; the new `ip` field is required. Existing rows will need IPs filled in via the edit form.
- [ ] Add confirmation notification after successful SSH session exits
- [ ] Add keybinding reference screen (`?`)
- [ ] Implement `updated_at` display in host list

## Longer-term

- [ ] Configurable SSH default options (global settings screen)
- [ ] Multi-select and batch operations
- [ ] Search / filter by tag (structured tag browser)
- [ ] Export / import host list (JSON, YAML)
- [ ] SSH key generator (built-in or via subprocess)
- [ ] Tests (pytest + Textual testing harness)
