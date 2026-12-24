"""The error kinds of plain_parser."""


class PlainSyntaxError(Exception):
    """A module or a test plain file does not follow the ***plain language."""


class ModuleDoesNotExistError(Exception):
    """A module file is in none of the search directories."""


class MissingFunctionalitiesError(Exception):
    """A module has no `functional specs` section."""


class ImportedModuleWithFunctionalitiesError(Exception):
    """An imported module has a `functional specs` section."""


class MissingTestPlainFileError(Exception):
    """A functionality has no test plain file, and test plain files are required."""


class UnsupportedBase64Content(Exception):
    """A text holds a long run of base64 characters."""


class UnsupportedResourceType(Exception):
    """A linked file is not UTF-8 text and not a supported image."""


class UnsupportedImage(UnsupportedResourceType):
    """A linked image is too large, has the wrong content, or has an unsupported type."""


class InvalidFridArgument(Exception):
    """A func-id given to a range query is not valid for the tree."""


class InvalidLiquidVariableName(Exception):
    """The value of a Liquid variable holds a prohibited character."""
