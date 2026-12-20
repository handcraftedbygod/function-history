"""Re-export the fixture builder used by the demo command."""

from funchist.demo_fixture import COMMITS, build_fixture_repo

__all__ = ["COMMITS", "build_fixture_repo"]
