from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("ml")


class MalayalamAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "ml"


def get_expander(enable_context_detection: bool = True) -> MalayalamAbbreviationExpander:
    return MalayalamAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
