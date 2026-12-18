"""Shared helpers for deterministic turns."""
import actions


def execute(world, issue, apply=actions.apply):
    """Run an accepted build and report whether its fire ended the forest."""
    world.add_issue(issue)
    problems = world.build(issue, apply)
    if problems:
        raise AssertionError(problems)
    return "stood" in issue


def plan(name, *steps):
    return {
        "clearing": name,
        "steps": [{"tool": tool, "thing": thing} for tool, thing in steps],
    }
