from ._conservative import ConservativeAbbreviationExpander, initialize_language

initialize_language("bg")


class BulgarianAbbreviationExpander(ConservativeAbbreviationExpander):
    UNIT_LANGUAGE = LANGUAGE_KEY = "bg"


def get_expander(enable_context_detection: bool = True) -> BulgarianAbbreviationExpander:
    return BulgarianAbbreviationExpander(enable_context_detection=enable_context_detection)


def reset_expander() -> None:
    pass
