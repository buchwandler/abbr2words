from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("ne")


class NepaliAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "ne"


def get_expander(enable_context_detection: bool = True) -> NepaliAbbreviationExpander:
    return NepaliAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
