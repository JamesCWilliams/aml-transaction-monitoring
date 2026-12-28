"""
Parse "(incidence)-(size)_Patterns.txt" from text to organized records.
"""

# imports
from collections.abc import Iterable
from dataclasses import dataclass, field

# constants
BEGIN_PREFIX = 'BEGIN LAUNDERING ATTEMPT - '
END_PREFIX = 'END LAUNDERING ATTEMPT - '


@dataclass
class AttemptTransaction:
    """
    Container for individual transaction values within an attempt.
    """
    ts: str
    from_bank: str
    from_account: str
    to_bank: str
    to_account: str
    amount_received: str
    receiving_currency: str
    amount_paid: str
    payment_currency: str
    payment_format: str
    is_laundering: str


@dataclass
class Attempt:
    """
    Container for all information associated with an attempt, i.e. metadata and transactions.
    """
    attempt_id: int
    typology: str
    detail: str | None
    transactions: list[AttemptTransaction] = field(default_factory=list)


class InvalidFileError(ValueError):
    """
    Raised if the file to be parsed is ill-formed.
    """


def parse_header(line: str) -> tuple[str, str | None]:
    """
    Get the typology and additional details, if any, from the beginning of a block.
    """
    rest = line.removeprefix(BEGIN_PREFIX)
    if ':' in rest:
        typology, detail = rest.split(':', 1)
        typology = typology.strip()
        detail = detail.strip()
    else:
        typology, detail = rest, None
    return typology, detail


def parse_patterns(lines: Iterable[str]) -> list[Attempt]:
    """
    Process the entire file, bundling each attempt into separate Attempt classes.
    """
    attempts = []
    current = None
    for line_num, line in enumerate(lines, start=1):
        line = line.strip()
        # blank line
        if not line:
            continue
        # block is starting
        elif line.startswith(BEGIN_PREFIX):
            # new block started before old one was closed
            if current is not None:
                raise InvalidFileError(f'line {line_num}: BEGIN inside an open attempt.')
            typology, detail = parse_header(line)
            current = Attempt(attempt_id=len(attempts) + 1, typology=typology, detail=detail)
        # block is ending
        elif line.startswith(END_PREFIX):
            # end triggered with no open block
            if current is None:
                raise InvalidFileError(f'line {line_num}: END with no preceding BEGIN.')
            # end typology doesn't match the open typology
            if line.removeprefix(END_PREFIX) != current.typology:
                raise InvalidFileError(f'line {line_num}: END typology mismatch.')
            attempts.append(current)
            current = None
        # transaction line
        else:
            # transaction with no preceding begin
            if current is None:
                raise InvalidFileError(f'line {line_num}: Transaction with no preceding BEGIN.')
            fields = line.split(',')
            if len(fields) != 11:
                raise InvalidFileError(
                    f'line {line_num}: Transaction has {len(fields)}'
                      ' fields instead of the expected 11.'
                )
            current.transactions.append(AttemptTransaction(*fields))

    if current is not None:
        raise InvalidFileError(f'File ended during attempt {current.attempt_id}')
    return attempts
