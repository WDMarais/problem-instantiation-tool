from enum import Enum


class Kind(Enum):
    INTEGER = "integer"
    FRACTION = "fraction"
    SYMBOL = "symbol"
    VARARG = "vararg"  # f(t) = at + b, find t (arbitrary input variable)


# The acquisition sheets, in ladder order: each names a module here whose
# make_sheet(kinds=..., *, seed=None) builds its SheetData.
SHEETS: tuple[str, ...] = (
    "linear_balance",  # x ± a = 0
    "linear_shift",  # x ± a = b
    "linear_divide",  # ax = b
    "linear_multiply",  # x/a = b
    "linear_xdenom",  # a/x = b
    "linear_shift_divide",  # ax ± b = 0
    "linear_shift_multiply",  # x/a ± b = 0
    "linear_shift_xdenom",  # a/x ± b = 0
    "linear_collect",  # ax + b = cx + d
    "func_eval",  # f(x) = ax + b, find f(c)
    "func_inverse",  # f(x) = ax + b, find x given f(x)
)
