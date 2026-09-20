from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("ka")


class GeorgianAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "ka"


def get_expander(enable_context_detection: bool = True) -> GeorgianAbbreviationExpander:
    return GeorgianAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
