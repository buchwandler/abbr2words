from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("eu")


class BasqueAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "eu"


def get_expander(enable_context_detection: bool = True) -> BasqueAbbreviationExpander:
    return BasqueAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
