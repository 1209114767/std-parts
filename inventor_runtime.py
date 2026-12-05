"""Start a separate Inventor COM session without generated-wrapper caches."""

import time
import atexit

import pythoncom
from win32com.client import dynamic


def _quit_owned_session(app):
    try:
        app.SilentOperation = True
        app.Quit()
    except Exception:
        pass


class AllDynamic(dynamic.CDispatch):
    def _wrap_dispatch_(self, ob, userName=None, returnCLSID=None):
        return dynamic.DumbDispatch(ob, userName, createClass=AllDynamic)

    def __getattr__(self, name):
        if name in {"Item", "ItemById", "HasSaveCopyAsOptions"}:
            # These are parameterized properties in Inventor's API. Some
            # pywin32 dynamic wrappers incorrectly invoke them as methods.
            def item(*args):
                value = self._oleobj_.Invoke(
                    self._oleobj_.GetIDsOfNames(name), 0,
                    pythoncom.DISPATCH_PROPERTYGET, True, *args,
                )
                return self._get_good_object_(value)
            return item
        return super().__getattr__(name)


def start_inventor(timeout=120):
    pythoncom.CoInitialize()
    raw = pythoncom.CoCreateInstance(
        "Inventor.Application", None, pythoncom.CLSCTX_LOCAL_SERVER,
        pythoncom.IID_IDispatch,
    )
    app = dynamic.DumbDispatch(raw, createClass=AllDynamic)
    atexit.register(_quit_owned_session, app)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if app.Ready:
                app.Visible = False
                app.SilentOperation = True
                return app
        except Exception:
            pass
        time.sleep(1)
    raise TimeoutError("Inventor did not become ready within the startup timeout")
