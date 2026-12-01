## Summary

<!-- What does this PR change and why? One paragraph. -->

## Requirement

<!-- e.g. RET-04, AC-04, Phase 0 §25.3 step 6 -->

## Verification

```text
<!-- exact command(s) run and their result -->
make verify-fast -> passed
pytest tests/unit/test_x.py -> N passed
```

## Checklist

- [ ] Branch is `agent/<phase>-<slug>`
- [ ] Conventional Commits; no `wip`/`fix`/`update`
- [ ] `make verify-fast` green
- [ ] Tests added/updated for the behavior
- [ ] Docs updated in the same PR
- [ ] No secrets, no `.env`, no files > 5 MB
- [ ] Pushed; remote SHA equals local (`PUSH_OK`)