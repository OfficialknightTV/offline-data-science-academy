#import "AcademyPythonEngine.h"
#include <Python/Python.h>

@implementation AcademyPythonEngine {
    PyObject *_dispatch;
    BOOL _ready;
}

static BOOL AcademyError(NSError **error, NSString *message) {
    if (error) *error = [NSError errorWithDomain:@"com.mbani.academy.python" code:1
        userInfo:@{NSLocalizedDescriptionKey: message ?: @"The local learning engine could not start."}];
    return NO;
}

static NSString *PythonError(void) {
    PyObject *type = NULL, *value = NULL, *traceback = NULL;
    PyErr_Fetch(&type, &value, &traceback);
    PyErr_NormalizeException(&type, &value, &traceback);
    PyObject *description = value ? PyObject_Str(value) : NULL;
    const char *message = description ? PyUnicode_AsUTF8(description) : NULL;
    NSString *result = message ? [NSString stringWithUTF8String:message] : @"The local learning engine returned an error.";
    Py_XDECREF(description);
    Py_XDECREF(type);
    Py_XDECREF(value);
    Py_XDECREF(traceback);
    PyErr_Clear();
    return result;
}

- (BOOL)prepareWithResourceRoot:(NSString *)resourceRoot dataRoot:(NSString *)dataRoot error:(NSError **)error {
    if (_ready) return YES;
    if (Py_IsInitialized()) return AcademyError(error, @"The learning engine is already owned by another session.");
    NSString *pythonHome = [[NSBundle mainBundle].resourcePath stringByAppendingPathComponent:@"python"];
    PyPreConfig preconfig;
    PyPreConfig_InitIsolatedConfig(&preconfig);
    preconfig.utf8_mode = 1;
    PyStatus status = Py_PreInitialize(&preconfig);
    if (PyStatus_Exception(status)) {
        return AcademyError(error, [NSString stringWithUTF8String:status.err_msg ?: "Python preinitialization failed."]);
    }
    PyConfig config;
    PyConfig_InitIsolatedConfig(&config);
    config.install_signal_handlers = 0;
    config.write_bytecode = 0;
    config.parse_argv = 0;
    config.site_import = 0;
    config.buffered_stdio = 0;
    status = PyConfig_SetBytesString(&config, &config.home, pythonHome.UTF8String);
    if (!PyStatus_Exception(status)) status = Py_InitializeFromConfig(&config);
    NSString *failure = PyStatus_Exception(status) ?
        [NSString stringWithUTF8String:status.err_msg ?: "Python initialization failed."] : nil;
    PyConfig_Clear(&config);
    if (failure) return AcademyError(error, failure);

    // Isolated configuration ignores PYTHONPATH. Add only the fixed bundled
    // resource directory through the C API before importing the adapter.
    PyObject *searchPath = PySys_GetObject("path"); // borrowed reference
    PyObject *appPath = PyUnicode_FromString(resourceRoot.UTF8String);
    if (!searchPath || !appPath || PyList_Insert(searchPath, 0, appPath) < 0) {
        failure = PythonError();
        Py_XDECREF(appPath);
        PyEval_SaveThread();
        return AcademyError(error, failure);
    }
    Py_DECREF(appPath);

    PyObject *module = PyImport_ImportModule("academy_ios");
    PyObject *initializer = module ? PyObject_GetAttrString(module, "initialize") : NULL;
    PyObject *resources = PyUnicode_FromString(resourceRoot.UTF8String);
    PyObject *data = PyUnicode_FromString(dataRoot.UTF8String);
    PyObject *result = initializer && resources && data ?
        PyObject_CallFunctionObjArgs(initializer, resources, data, NULL) : NULL;
    if (result) _dispatch = PyObject_GetAttrString(module, "dispatch_json");
    if (!result || !_dispatch || !PyCallable_Check(_dispatch)) failure = PythonError();
    Py_XDECREF(result);
    Py_XDECREF(resources);
    Py_XDECREF(data);
    Py_XDECREF(initializer);
    Py_XDECREF(module);
    _ready = failure == nil;
    // Future requests acquire the GIL; the UIKit main thread never runs Python.
    PyEval_SaveThread();
    return failure ? AcademyError(error, failure) : YES;
}

- (NSString *)dispatchJSON:(NSString *)request error:(NSError **)error {
    if (!_ready) {
        AcademyError(error, @"The local learning engine is not ready. Reopen the Academy and try again.");
        return nil;
    }
    PyGILState_STATE gil = PyGILState_Ensure();
    // Learner text is a Python argument, never executable bootstrap source.
    PyObject *argument = PyUnicode_FromStringAndSize(request.UTF8String, [request lengthOfBytesUsingEncoding:NSUTF8StringEncoding]);
    PyObject *result = argument ? PyObject_CallFunctionObjArgs(_dispatch, argument, NULL) : NULL;
    const char *json = result && PyUnicode_Check(result) ? PyUnicode_AsUTF8(result) : NULL;
    NSString *response = json ? [NSString stringWithUTF8String:json] : nil;
    NSString *failure = response ? nil : PythonError();
    Py_XDECREF(result);
    Py_XDECREF(argument);
    PyGILState_Release(gil);
    if (failure) AcademyError(error, failure);
    return response;
}

// Runtime lives for the process lifetime. Finalizing while WebKit has requests
// in flight would invalidate their C API references.
@end
