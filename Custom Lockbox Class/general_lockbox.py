"""
PyRPL imports every .py file in pyrpl_user_dir/lockbox at startup. This small
loader imports GeneralLockbox from the general_lockbox_impl folder next to it.
If anything goes wrong, the error is logged and PyRPL starts normally
(GeneralLockbox is then just not available in the lockbox model list).
"""
import logging

try:
    from general_lockbox_impl import GeneralLockbox, register_input_kind  # noqa: F401
except Exception:
    logging.getLogger("pyrpl").exception(
        "GeneralLockbox could not be loaded; PyRPL continues without it.")
