"""Runtime logging setup for JyotishAI application diagnostics.

NEXT-LAUNCH-02 (privacy): birth details and question text never reach server logs.
Request bodies are never logged; the two remaining channels are closed here:

* Uvicorn's access log writes the request line, query string included.  The
  :class:`AccessLogQueryFilter` drops every query string before the record is formatted
  (the place search moved to a POST body as well; the old GET stays for one release).
* An unhandled exception's message can carry request values (a Pydantic error repeats
  its ``input_value``).  :func:`content_free_traceback` keeps the exception type and the
  code frames only; ``astrologer.main`` logs that instead of the message.
"""

import logging
import traceback
from collections.abc import Mapping

_APPLICATION_LOGGER_NAME = "astrologer"
ACCESS_LOGGER_NAME = "uvicorn.access"
QUERY_REDACTED = "?[query redacted]"


def _without_query(path: str) -> str:
    base, separator, _ = path.partition("?")
    return f"{base}{QUERY_REDACTED}" if separator else base


class AccessLogQueryFilter(logging.Filter):
    """Remove query strings from Uvicorn access-log records (the record is kept).

    Uvicorn logs ``'%s - "%s %s HTTP/%s" %d'`` with the args ``(client, method,
    full_path, http_version, status)``; the path argument is rewritten.  Any other string
    argument containing ``?`` is rewritten too, so a changed format still fails closed.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple):
            record.args = tuple(
                _without_query(arg) if isinstance(arg, str) and "?" in arg else arg for arg in args
            )
        elif isinstance(args, Mapping):
            record.args = {
                key: _without_query(value) if isinstance(value, str) and "?" in value else value
                for key, value in args.items()
            }
        if isinstance(record.msg, str) and "?" in record.msg and not record.args:
            record.msg = _without_query(record.msg)
        return True


def content_free_traceback(error: BaseException) -> str:
    """The exception type and its code frames, never its message or any argument value."""
    frames = "".join(traceback.format_tb(error.__traceback__))
    return f"{type(error).__name__} (message withheld)\n{frames}".rstrip()


def install_access_log_filter() -> None:
    """Attach :class:`AccessLogQueryFilter` to Uvicorn's access logger once."""
    access_logger = logging.getLogger(ACCESS_LOGGER_NAME)
    if not any(isinstance(item, AccessLogQueryFilter) for item in access_logger.filters):
        access_logger.addFilter(AccessLogQueryFilter())


def configure_application_logging() -> None:
    """Make safe JyotishAI INFO diagnostics visible with Uvicorn's default config.

    Uvicorn configures its own loggers but leaves the root logger at WARNING and
    without a handler.  Application loggers therefore inherit WARNING unless we
    explicitly opt the application namespace into INFO and provide a root sink.
    Parent logger levels do not filter propagated records; the root handler uses
    NOTSET so it accepts the application's INFO records.
    """
    logging.getLogger(_APPLICATION_LOGGER_NAME).setLevel(logging.INFO)
    install_access_log_filter()
    root_logger = logging.getLogger()
    if root_logger.handlers:
        return

    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    root_logger.addHandler(handler)
