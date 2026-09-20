from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("ur")


class UrduAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "ur"


def get_expander(enable_context_detection: bool = True) -> UrduAbbreviationExpander:
    return UrduAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
