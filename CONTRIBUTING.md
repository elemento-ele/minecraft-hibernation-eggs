# Contributing

Thanks for helping. Simple rules:

1. **Do not edit egg JSON by hand.** Eggs are generated:
   - Java eggs: `tools/generate_eggs.py`
   - Bedrock eggs: `tools/generate_bedrock_eggs.py`
   - Bedrock wrapper: `bedrock/bedrock_hibernation.py` (embedded into Bedrock
     eggs, so after editing it regenerate the Bedrock eggs and commit the
     regenerated JSON too)
2. Regenerate after changes:
   ```bash
   python3 tools/generate_eggs.py
   python3 tools/generate_bedrock_eggs.py
   ```
3. Run the tests before pushing. All of them must pass:
   ```bash
   python3 tools/validate_eggs.py
   python3 tools/test_validate_eggs.py
   python3 tools/test_bedrock_wrapper.py
   python3 tools/test_check_download_links.py
   python3 tools/test_generate_eggs.py
   ```
   `python3 tools/check_download_links.py` checks the live upstream
   download endpoints (`--json` and `--timeout SECONDS` are supported).
   Set `GITHUB_TOKEN` (or `GH_TOKEN`) if the GitHub API checks hit the
   unauthenticated rate limit; the token is sent to api.github.com only.
   CI runs the egg validator and the Bedrock wrapper tests on every push,
   and the link checker weekly.
4. **No fake features, no fake test claims.** If something cannot work, say
   so in the egg description/README. If a test was not run (for example a
   real Bedrock client join, or a full panel install of an egg), the docs
   must say "not verified", not imply it passed. Update the README test
   status table when you run a real test.
5. **Docs:** per-egg guides live in `docs/eggs/`. If you change an egg's
   variables, ports or limits, update its guide and `docs/VARIABLES.md`
   in the same change.
6. **Commit style:** one real change per commit, message says what and why
   in plain words, for example:
   `Validator: SERVER_PORT and port-default sanity checks` or
   `Docs: Paper egg guide (ports, variables, limits, test status)`.
   No empty or formatting-only commits.
7. Test reports are gold: egg name, panel version, install/start/wake/
   hibernate result. Use the issue templates; blank issues are off so
   reports carry the details needed to reproduce.
