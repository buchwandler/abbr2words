from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("sq")


class AlbanianAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "sq"


def get_expander(enable_context_detection: bool = True) -> AlbanianAbbreviationExpander:
    return AlbanianAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
