from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("et")


class EstonianAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "et"


def get_expander(enable_context_detection: bool = True) -> EstonianAbbreviationExpander:
    return EstonianAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
