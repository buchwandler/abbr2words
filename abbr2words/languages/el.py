from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("el")


class GreekAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "el"


def get_expander(enable_context_detection: bool = True) -> GreekAbbreviationExpander:
    return GreekAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
