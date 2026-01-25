"""
Profile loading and management for PKM.

Profiles define redaction and output settings for different scopes.
They're used by sync.py to determine how to process content for each bundle.

Usage:
    from helpers.profiles import load_profile, get_redact_categories

    profile = load_profile('work')
    categories = get_redact_categories(profile)
    # categories = ['health', 'personal', 'names', 'financial']

Profile files are YAML stored in config/profiles/:
    - default.yaml: BASE/FALLBACK - inherited by all, not used directly
    - work.yaml: Work scope (strictest redaction)
    - home.yaml: Home/family scope (moderate redaction)
    - personal.yaml: Personal scope (minimal redaction - private vault)
    - meta.yaml: PKM system work (no redaction)
"""

import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any

try:
    import yaml
    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

from .config import PKM_ROOT, CONFIG_DIR

# Profile directory
PROFILES_DIR = CONFIG_DIR / "profiles"

# Bundle to profile mapping
# Each bundle maps to a profile with the same name
# Shared falls back to default (no redaction)
BUNDLE_TO_PROFILE = {
    'work': 'work',
    'home': 'home',
    'personal': 'personal',
    'meta': 'meta',
    'shared': 'default',  # Shared uses default (fallback, no redaction)
}


@dataclass
class RedactionConfig:
    """Redaction settings from a profile."""
    categories: List[str] = field(default_factory=list)
    apply_section_redaction: bool = True


@dataclass
class VariantsConfig:
    """Variant generation settings from a profile."""
    generate_transcript: bool = True
    generate_lite: bool = True
    generate_summary: bool = True


@dataclass
class OutputConfig:
    """Output settings from a profile."""
    prefer_lite: bool = True
    include_raw: bool = False


@dataclass
class Profile:
    """Complete profile configuration."""
    name: str
    redaction: RedactionConfig = field(default_factory=RedactionConfig)
    variants: VariantsConfig = field(default_factory=VariantsConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    raw_config: Dict[str, Any] = field(default_factory=dict)


def load_profile(
    profile_name: str,
    logger: Optional[logging.Logger] = None
) -> Profile:
    """
    Load a profile by name.

    Args:
        profile_name: Name of the profile (e.g., 'work', 'general', 'meta')
        logger: Optional logger for reporting

    Returns:
        Profile object with parsed configuration

    Raises:
        FileNotFoundError: If profile doesn't exist
        ValueError: If YAML is malformed
    """
    if logger is None:
        logger = logging.getLogger(__name__)

    if not YAML_AVAILABLE:
        raise ImportError("PyYAML is required for profile loading")

    # Load default profile first
    default_config = _load_profile_file('default', logger)

    # Load specific profile and merge
    if profile_name != 'default':
        specific_config = _load_profile_file(profile_name, logger)
        config = _merge_configs(default_config, specific_config)
    else:
        config = default_config

    return _parse_profile(profile_name, config)


def _load_profile_file(
    profile_name: str,
    logger: logging.Logger
) -> Dict[str, Any]:
    """Load a single profile YAML file."""
    profile_path = PROFILES_DIR / f"{profile_name}.yaml"

    if not profile_path.exists():
        raise FileNotFoundError(f"Profile not found: {profile_path}")

    logger.debug(f"Loading profile: {profile_path}")

    with open(profile_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    return config or {}


def _merge_configs(
    base: Dict[str, Any],
    override: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Deep merge two config dictionaries.

    Override values take precedence. Lists are replaced, not merged.
    """
    result = base.copy()

    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_configs(result[key], value)
        else:
            result[key] = value

    return result


def _parse_profile(name: str, config: Dict[str, Any]) -> Profile:
    """Parse raw config dict into Profile dataclass."""
    # Parse redaction settings
    redaction_raw = config.get('redaction', {})
    redaction = RedactionConfig(
        categories=redaction_raw.get('categories', []),
        apply_section_redaction=redaction_raw.get('apply_section_redaction', True)
    )

    # Parse variants settings
    variants_raw = config.get('variants', {})
    variants = VariantsConfig(
        generate_transcript=variants_raw.get('generate_transcript', True),
        generate_lite=variants_raw.get('generate_lite', True),
        generate_summary=variants_raw.get('generate_summary', True)
    )

    # Parse output settings
    output_raw = config.get('output', {})
    output = OutputConfig(
        prefer_lite=output_raw.get('prefer_lite', True),
        include_raw=output_raw.get('include_raw', False)
    )

    return Profile(
        name=name,
        redaction=redaction,
        variants=variants,
        output=output,
        raw_config=config
    )


def get_redact_categories(profile: Profile) -> List[str]:
    """
    Get the list of categories to redact from a profile.

    Returns list suitable for passing to convo-processor --redact flag.
    """
    return profile.redaction.categories


def get_profile_for_bundle(
    bundle_name: str,
    logger: Optional[logging.Logger] = None
) -> Profile:
    """
    Get the appropriate profile for a bundle.

    Uses BUNDLE_TO_PROFILE mapping to determine which profile applies.
    Falls back to 'default' if bundle not mapped.
    """
    profile_name = BUNDLE_TO_PROFILE.get(bundle_name, 'default')
    return load_profile(profile_name, logger)


def profile_exists(profile_name: str) -> bool:
    """Check if a profile file exists."""
    profile_path = PROFILES_DIR / f"{profile_name}.yaml"
    return profile_path.exists()


def list_profiles() -> List[str]:
    """List all available profile names."""
    if not PROFILES_DIR.exists():
        return []

    profiles = []
    for f in PROFILES_DIR.glob('*.yaml'):
        profiles.append(f.stem)

    return sorted(profiles)
