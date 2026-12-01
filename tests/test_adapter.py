import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import unittest
from adapt_macos_skill import rewrite_for_macos_agent, check_macos_toolchain


class TestMacOSVideoAdapter(unittest.TestCase):
    def test_rewrites_windows_and_claude_paths(self):
        src = "Run winget install Gyan.FFmpeg in PowerShell and check ~/.claude/skills/sfx"
        out = rewrite_for_macos_agent(src, "codex")
        self.assertIn("brew install ffmpeg", out)
        self.assertIn("~/.codex/skills/sfx", out)
        self.assertNotIn("PowerShell", out)

    def test_doctor_returns_structured_dict(self):
        info = check_macos_toolchain()
        self.assertIn("arch", info)
        self.assertIn("tools", info)


if __name__ == "__main__":
    unittest.main()
