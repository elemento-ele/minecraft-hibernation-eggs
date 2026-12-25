# Contributing

Thanks for helping. Simple rules:

1. **Do not edit egg JSON by hand.** Eggs are generated:
   - Java eggs: `tools/generate_eggs.py`
   - Bedrock eggs: `tools/generate_bedrock_eggs.py`
   - Bedrock wrapper: `bedrock/bedrock_hibernation.py` (embedded into Bedrock eggs)
2. Regenerate after changes:
   ```bash
   python3 tools/generate_eggs.py
   python3 tools/generate_bedrock_eggs.py
   python3 tools/validate_eggs.py
   ```
3. No fake features. If something cannot work, say so in the egg description/README.
4. Test reports are gold: egg name, panel version, install/start/wake/hibernate result.
