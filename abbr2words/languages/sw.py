from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("sw")


class SwahiliAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "sw"


def get_expander(enable_context_detection: bool = True) -> SwahiliAbbreviationExpander:
    return SwahiliAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
