
class NotFoundError(Exception):
    pass

class AnswerSaveError(Exception):
    pass

class ChatUsageError(Exception):
    pass

class EmptyRequest(Exception):
    pass

class ClearMessagesError(Exception):
    pass

class FileTypeError(Exception):
    pass

class FileSizeError(Exception):
    pass

class UniqueFieldError(Exception):
    pass

class UpdateRequestError(Exception):
    pass

class FilesSaveError(Exception):
    pass

class AuthorizationError(Exception):
    pass
class EmptyResponseError(Exception):
    pass
class RequestBodyError(Exception):
    pass

class InvalidApiKeyError(Exception):
    pass

class LimitError(Exception):
    pass