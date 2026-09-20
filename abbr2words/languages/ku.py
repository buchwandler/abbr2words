from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("ku")


class KurdishAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "ku"


def get_expander(enable_context_detection: bool = True) -> KurdishAbbreviationExpander:
    return KurdishAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
