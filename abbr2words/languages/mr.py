from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("mr")


class MarathiAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "mr"


def get_expander(enable_context_detection: bool = True) -> MarathiAbbreviationExpander:
    return MarathiAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
