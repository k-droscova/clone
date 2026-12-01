from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ROOT / "agents"
CONTRACT = ROOT / "skills/advisor-contract/SKILL.md"
DECISIONS = ROOT / "references/decisions.md"
READ_ONLY_TOOLS = {"Read", "Grep", "Glob"}


def frontmatter(path):
    """Parse the flat keys and simple lists used in this plugin's agent frontmatter."""
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise AssertionError(f"{path.name} has no frontmatter")
    fields, key = {}, None
    for line in match.group(1).splitlines():
        item = re.fullmatch(r"\s+-\s+(.+)", line)
        if item and key:
            fields.setdefault(key, []).append(item.group(1).strip())
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        if value.strip():
            fields[key] = value.strip()
    return fields


def advisors():
    return sorted(path.stem for path in AGENTS.glob("*.md") if path.stem != "decider")


class AgentDefinitionTests(unittest.TestCase):
    def test_every_agent_is_named_after_its_file_and_stays_read_only(self):
        for path in AGENTS.glob("*.md"):
            with self.subTest(agent=path.stem):
                fields = frontmatter(path)
                self.assertEqual(fields["name"], path.stem)
                self.assertTrue(fields.get("description"))
                tools = {tool.strip() for tool in fields["tools"].split(",")}
                self.assertLessEqual(tools, READ_ONLY_TOOLS)

    def test_every_advisor_preloads_the_shared_contract(self):
        self.assertTrue(CONTRACT.exists())
        for name in advisors():
            with self.subTest(agent=name):
                self.assertEqual(frontmatter(AGENTS / f"{name}.md").get("skills"), ["advisor-contract"])

    def test_contract_routes_to_exactly_the_shipped_advisors(self):
        routing = next(line for line in CONTRACT.read_text(encoding="utf-8").splitlines()
                       if line.startswith("- `outside-my-area`"))
        self.assertEqual(sorted(re.findall(r"`(\w+)`", routing.split(":", 1)[1])), advisors())

    def test_decision_protocol_lists_every_advisor_and_only_shipped_agents(self):
        listed = set(re.findall(r"`clone:(\w+)`", DECISIONS.read_text(encoding="utf-8")))
        self.assertEqual(listed - {"decider"}, set(advisors()))
        self.assertLessEqual(listed, {path.stem for path in AGENTS.glob("*.md")})


if __name__ == "__main__":
    unittest.main()
