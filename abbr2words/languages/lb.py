from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("lb")


class LuxembourgishAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "lb"


def get_expander(enable_context_detection: bool = True) -> LuxembourgishAbbreviationExpander:
    return LuxembourgishAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
