"""Makes this folder a Hermes plugin. The page is desktop/plugin.js, its backend is dashboard/plugin_api.py."""
from pathlib import Path


def register(ctx):
    ctx.register_skill('gdpr-chaser', Path(__file__).resolve().parent / 'skills' / 'gdpr-chaser' / 'SKILL.md')
